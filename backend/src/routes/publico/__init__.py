"""API pública de solo lectura para la tienda web (fase F1 del plan de la tienda nacional). Sin login."""
from flask import Blueprint

publico_bp = Blueprint("publico", __name__, url_prefix="/publico")

from . import controllers  # noqa: E402,F401
