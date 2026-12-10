from flask import g, jsonify, request
from marshmallow import ValidationError

from . import equipo_bp
from .schemas import (
    EmpresaSchema,
    EquipoSchema,
    FijarRolInput,
    RenombrarEmpresaInput,
    SesionSchema,
    limpiar_nombre,
)
from .servicio import EquipoError, EquipoServicio


def _servicio() -> EquipoServicio:
    return EquipoServicio()


def _membresia():
    # La pone el login de app.py en cada petición del panel (nunca falta en estas rutas, que piden sesión).
    return g.membresia


def _correo():
    return (getattr(g, "usuario", None) or {}).get("email")


def _error(exc: EquipoError):
    return jsonify(error=exc.mensaje), exc.estado


@equipo_bp.get("/sesion")
def sesion():
    return jsonify(SesionSchema().dump(_servicio().sesion(_membresia(), _correo()))), 200


@equipo_bp.get("/empresa")
def ver_empresa():
    try:
        return jsonify(EmpresaSchema().dump(_servicio().empresa(_membresia().empresa_id))), 200
    except EquipoError as exc:
        return _error(exc)


@equipo_bp.put("/empresa")
def renombrar_empresa():
    try:
        datos = RenombrarEmpresaInput().load(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify(error="Datos inválidos.", detalle=exc.messages), 422
    try:
        empresa = _servicio().renombrar(_membresia().empresa_id, limpiar_nombre(datos["nombre"]), _correo())
    except EquipoError as exc:
        return _error(exc)
    return jsonify(EmpresaSchema().dump(empresa)), 200


@equipo_bp.get("/equipo")
def ver_equipo():
    membresia = _membresia()
    return jsonify(EquipoSchema().dump(_servicio().equipo(membresia.empresa_id, membresia.usuario_id))), 200


@equipo_bp.put("/equipo/<usuario_id>")
def fijar_rol(usuario_id: str):
    try:
        datos = FijarRolInput().load(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify(error="Datos inválidos.", detalle=exc.messages), 422
    membresia = _membresia()
    try:
        equipo = _servicio().fijar_rol(membresia.empresa_id, usuario_id, datos["rol"], _correo(), membresia.usuario_id)
    except EquipoError as exc:
        return _error(exc)
    return jsonify(EquipoSchema().dump(equipo)), 200


@equipo_bp.delete("/equipo/<usuario_id>")
def quitar_acceso(usuario_id: str):
    membresia = _membresia()
    try:
        equipo = _servicio().quitar(membresia.empresa_id, usuario_id, membresia.usuario_id)
    except EquipoError as exc:
        return _error(exc)
    return jsonify(EquipoSchema().dump(equipo)), 200
