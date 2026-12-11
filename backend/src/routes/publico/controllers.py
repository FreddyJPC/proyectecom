"""
Rutas de la API pública: `GET /publico/*`, SIN login (las lee la tienda web). Solo lectura: no hay ninguna ruta que
escriba. La excepción al login está en `src/app.py` (`_RUTA_PUBLICA`).

`/seguimiento/<código>` (F3) es la única con datos de un cliente: responde `private, no-store` (ninguna caché compartida la
guarda) y `noindex` (ningún buscador la indexa).
"""
from flask import jsonify, request

from . import publico_bp
from .schemas import catalogo_schema, categorias_schema, ficha_schema, mapa_schema, ofertas_schema, seguimiento_schema
from .servicio import (
    CACHE_SEGUNDOS,
    POR_PAGINA_DEFECTO,
    ConsultaInvalida,
    DemasiadasConsultas,
    PedidoNoEncontrado,
    ProductoNoPublicado,
    PublicoServicio,
)


def _servicio() -> PublicoServicio:
    return PublicoServicio()


def _responder(cuerpo, status: int = 200):
    respuesta = jsonify(cuerpo)
    respuesta.status_code = status
    if status == 200:
        # Los navegadores y la caché de la tienda pueden reutilizar la respuesta un rato.
        respuesta.headers["Cache-Control"] = f"public, max-age={CACHE_SEGUNDOS}, stale-while-revalidate={CACHE_SEGUNDOS * 5}"
    else:
        respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


def _entero(nombre: str, defecto: int) -> int:
    valor = request.args.get(nombre)
    if valor is None or valor == "":
        return defecto
    try:
        return int(valor)
    except ValueError as exc:
        raise ConsultaInvalida(f"«{nombre}» debe ser un número entero.") from exc


@publico_bp.errorhandler(ConsultaInvalida)
def _consulta_invalida(exc):
    return _responder({"error": str(exc)}, 422)


@publico_bp.errorhandler(DemasiadasConsultas)
def _demasiadas(exc):
    respuesta = _responder({"error": "Hay muchas consultas en este momento. Intenta de nuevo en un minuto."}, 429)
    respuesta.headers["Retry-After"] = "30"
    return respuesta


@publico_bp.errorhandler(ProductoNoPublicado)
def _no_publicado(exc):
    return _responder({"error": "Producto no encontrado."}, 404)


@publico_bp.errorhandler(PedidoNoEncontrado)
def _pedido_no_encontrado(exc):
    respuesta = _responder({"error": "No encontramos ese pedido o el enlace ya venció."}, 404)
    respuesta.headers["X-Robots-Tag"] = "noindex"
    return respuesta


@publico_bp.get("/catalogo")
def catalogo():
    datos = _servicio().catalogo(
        categoria=(request.args.get("categoria") or "").strip().lower() or None,
        texto=request.args.get("q"),
        orden=(request.args.get("orden") or "").strip() or None,
        pagina=_entero("pagina", 1),
        por_pagina=_entero("porPagina", POR_PAGINA_DEFECTO),
    )
    return _responder(catalogo_schema.dump(datos))


@publico_bp.get("/productos/<slug>")
def producto(slug: str):
    return _responder(ficha_schema.dump(_servicio().producto(slug.strip().lower())))


@publico_bp.get("/categorias")
def categorias():
    return _responder(categorias_schema.dump(_servicio().categorias()))


@publico_bp.get("/ofertas")
def ofertas():
    return _responder(ofertas_schema.dump(_servicio().ofertas()))


@publico_bp.get("/mapa")
def mapa_del_sitio():
    return _responder(mapa_schema.dump(_servicio().mapa_del_sitio()))


@publico_bp.get("/viejo/<id_viejo>")
def producto_viejo(id_viejo: str):
    """F2c: la tienda pregunta a qué ficha nueva lleva un enlace de la tienda vieja."""
    return _responder(_servicio().producto_viejo(id_viejo))


@publico_bp.get("/seguimiento/<codigo>")
def seguimiento(codigo: str):
    respuesta = _responder(seguimiento_schema.dump(_servicio().seguimiento(codigo)))
    respuesta.headers["Cache-Control"] = "private, no-store"
    respuesta.headers["X-Robots-Tag"] = "noindex"
    return respuesta
