from flask import Blueprint

tienda_vieja_bp = Blueprint("tienda_vieja", __name__, url_prefix="/tienda-vieja")

from . import controllers  # noqa: E402,F401
