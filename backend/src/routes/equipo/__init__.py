"""
El negocio y su equipo (fase F4, multiempresa paso 1; migración 045):

  GET  /sesion                 quién soy, en qué negocio y con qué rol (cualquier cuenta con acceso).
  GET  /empresa                el nombre del negocio (cualquier cuenta con acceso).
  PUT  /empresa                cambiarlo (solo el dueño).
  GET  /equipo                 quién entra al panel y las cuentas creadas que todavía no tienen acceso (solo el dueño).
  PUT  /equipo/<usuario_id>    dar acceso o cambiar el rol (solo el dueño).
  DELETE /equipo/<usuario_id>  quitar el acceso; la cuenta sigue en Supabase (solo el dueño).

Quién puede qué lo decide `src/config/acceso.py`, en el login de cada petición (app.py).
"""
from flask import Blueprint

equipo_bp = Blueprint("equipo", __name__)

from . import controllers  # noqa: E402,F401
