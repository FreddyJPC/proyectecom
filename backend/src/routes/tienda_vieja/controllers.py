"""Fase F2 (migración 046): «Traer de la tienda vieja». Solo el dueño (el asesor y la vista de solo lectura no traen productos:
las rutas nuevas quedan para el dueño hasta que `src/config/acceso.py` diga otra cosa)."""
from flask import g, jsonify, request

from src.routes.productos_bot.controllers import _ERRORES_CONOCIDOS, _responder_error

from . import tienda_vieja_bp
from .servicio import TiendaViejaError, TiendaViejaServicio


def _usuario():
    return (getattr(g, "usuario", None) or {}).get("email")


def _ejecutar(accion):
    try:
        return accion()
    except TiendaViejaError as exc:
        return jsonify(error=str(exc)), exc.status
    except _ERRORES_CONOCIDOS as exc:
        return _responder_error(exc)


@tienda_vieja_bp.get("")
def listar_tienda_vieja():
    return jsonify(TiendaViejaServicio().listar()), 200


@tienda_vieja_bp.post("/<int:fila_id>/importar")
def importar_de_tienda_vieja(fila_id: int):
    datos = request.get_json(force=True, silent=True) or {}
    confirmo = datos.get("confirmoOriginal") is True
    return _ejecutar(lambda: (jsonify(TiendaViejaServicio().importar(fila_id, confirmo, _usuario())), 201))


@tienda_vieja_bp.post("/<int:fila_id>/descartar")
def descartar_de_tienda_vieja(fila_id: int):
    return _ejecutar(lambda: (jsonify(TiendaViejaServicio().descartar(fila_id, _usuario())), 200))


@tienda_vieja_bp.post("/<int:fila_id>/recuperar")
def recuperar_de_tienda_vieja(fila_id: int):
    return _ejecutar(lambda: (jsonify(TiendaViejaServicio().recuperar(fila_id, _usuario())), 200))
