from flask import jsonify, request
from marshmallow import EXCLUDE, Schema, ValidationError, fields, validate

from src.routes.publico.slug import es_slug_valido

from . import categorias_bp
from .repository import CategoriaRepository, CategoriaYaExisteError


class CategoriaSchema(Schema):
    id = fields.Int()
    nombre = fields.Str()
    activo = fields.Bool()
    productos = fields.Int()
    # Fase F1 de la tienda web (migración 043).
    slug = fields.Str(allow_none=True)
    web_visible = fields.Bool(data_key="webVisible")
    orden = fields.Int(allow_none=True)


class CrearCategoriaInput(Schema):
    class Meta:
        unknown = EXCLUDE

    nombre = fields.Str(required=True, validate=validate.Length(min=1, max=60))


class EditarCategoriaInput(Schema):
    class Meta:
        unknown = EXCLUDE

    nombre = fields.Str(validate=validate.Length(min=1, max=60))
    activo = fields.Bool()
    slug = fields.Str(validate=validate.Length(min=1, max=80))
    web_visible = fields.Bool(data_key="webVisible")
    orden = fields.Int(allow_none=True, validate=validate.Range(min=0, max=9999))


_salida = CategoriaSchema()


@categorias_bp.get("")
def listar_categorias():
    incluir = request.args.get("incluirInactivas", "false").lower() == "true"
    return jsonify(_salida.dump(CategoriaRepository.listar(incluir), many=True)), 200


@categorias_bp.post("")
def crear_categoria():
    try:
        datos = CrearCategoriaInput().load(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify(error="Datos inválidos.", detalle=exc.messages), 422
    nombre = datos["nombre"].strip()
    if not nombre:
        return jsonify(error="Datos inválidos.", detalle={"nombre": ["El nombre no puede estar vacío."]}), 422
    try:
        categoria = CategoriaRepository.crear(nombre)
    except CategoriaYaExisteError as exc:
        return jsonify(error=str(exc)), 409
    return jsonify(_salida.dump({**categoria, "productos": 0})), 201


@categorias_bp.patch("/<int:categoria_id>")
def editar_categoria(categoria_id: int):
    try:
        datos = EditarCategoriaInput().load(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify(error="Datos inválidos.", detalle=exc.messages), 422
    nombre = datos["nombre"].strip() if "nombre" in datos else None
    if nombre == "":
        return jsonify(error="Datos inválidos.", detalle={"nombre": ["El nombre no puede estar vacío."]}), 422
    slug = datos["slug"].strip().lower() if "slug" in datos else None
    if slug is not None and not es_slug_valido(slug):
        return jsonify(
            error="Datos inválidos.",
            detalle={"slug": ["Solo letras minúsculas sin tildes, números y guiones (por ejemplo: cocina)."]},
        ), 422
    extra = {"orden": datos["orden"]} if "orden" in datos else {}
    try:
        categoria = CategoriaRepository.actualizar(
            categoria_id, nombre, datos.get("activo"), slug=slug, web_visible=datos.get("web_visible"), **extra
        )
    except CategoriaYaExisteError as exc:
        return jsonify(error=str(exc)), 409
    if categoria is None:
        return jsonify(error=f"No existe la categoría {categoria_id}."), 404
    completa = next((c for c in CategoriaRepository.listar(incluir_inactivas=True) if c["id"] == categoria_id), categoria)
    return jsonify(_salida.dump({"productos": 0, **completa})), 200
