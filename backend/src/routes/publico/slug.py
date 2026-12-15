"""
Direcciones de la tienda web (fase F1, migración 043) y la referencia que viaja de la web a WhatsApp.

- Un «slug» es la parte de la dirección que nombra a un producto o a una categoría: `set-3-en-1` en
  `azoshopec.com/p/set-3-en-1`. Solo minúsculas, números y guiones (la base lo exige con una restricción).
- La «referencia web» es el texto que el botón de la ficha deja escrito en el mensaje de WhatsApp:
  «Hola, me interesa el Set 3 en 1 (ref web: set-3-en-1)». Con ella Victoria sabe qué producto vio el cliente y la
  conversación queda con origen «web». El formato vive SOLO aquí: la API pública entrega el mensaje ya armado
  (`mensaje_whatsapp`) y el bot lo lee con `extraer_referencia_web`, así nunca se desalinean.
"""
import re
import unicodedata
from typing import Optional

MAX_SLUG = 80
# Al generar un slug desde un nombre se deja espacio para un sufijo «-123» si ya existe.
MAX_SLUG_GENERADO = 70

_PATRON_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_NO_ALFANUMERICO = re.compile(r"[^a-z0-9]+")
# «(ref web: set-3-en-1)». Tolera mayúsculas y espacios de más (el cliente puede tocar el mensaje antes de enviarlo).
_PATRON_REFERENCIA = re.compile(r"\(\s*ref\s+web\s*:\s*([a-z0-9]+(?:-[a-z0-9]+)*)\s*\)", re.IGNORECASE)


def es_slug_valido(valor: Optional[str]) -> bool:
    return bool(valor) and len(valor) <= MAX_SLUG and bool(_PATRON_SLUG.match(valor))


def slug_de(texto: Optional[str], respaldo: str = "producto") -> str:
    """«Set 3 en 1: bowl, colador y rallador» -> «set-3-en-1-bowl-colador-y-rallador». Quita tildes y la ñ pasa a «n»,
    igual que la migración 043 con las categorías que ya existían. Si no queda nada útil, devuelve `respaldo`."""
    sin_tildes = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    slug = _NO_ALFANUMERICO.sub("-", sin_tildes.lower()).strip("-")
    if len(slug) > MAX_SLUG_GENERADO:
        # Se corta en el último guion antes del límite para no dejar una palabra a medias.
        corte = slug[:MAX_SLUG_GENERADO]
        slug = corte.rsplit("-", 1)[0] if "-" in corte else corte
    return slug.strip("-") or respaldo


def mensaje_whatsapp(nombre: str, slug: str) -> str:
    """El mensaje que el botón de la web deja escrito en WhatsApp."""
    return f"Hola, me interesa {nombre} (ref web: {slug})"


def extraer_referencia_web(texto: Optional[str]) -> Optional[str]:
    """El slug de la referencia web de un mensaje, en minúsculas, o None si el mensaje no trae una válida."""
    if not texto:
        return None
    encontrada = _PATRON_REFERENCIA.search(texto)
    if encontrada is None:
        return None
    slug = encontrada.group(1).lower()
    return slug if es_slug_valido(slug) else None
