"""
¿Se puede saludar al cliente por el nombre de su perfil de WhatsApp? (entrada 0.0.208)

Meta manda, junto con cada mensaje, el nombre que la persona puso en su perfil. Mucha gente pone ahí un punto, emojis, un
apodo, el nombre de su negocio o un número: saludar con «Buenas tardes, 🔥El Pana🔥» o «Buenas tardes, .» queda mal. Esta
función descarta lo que CLARAMENTE no es un nombre y limpia lo demás; lo que queda en duda (un apodo con letras normales) lo
decide la IA con la regla de sus instrucciones: usarlo solo si parece el nombre de una persona.

Función pura (sin base ni red), la usan Victoria y el asistente de inmuebles.
"""
import re
import unicodedata
from typing import Optional

# Más largo que esto ya no es un nombre de pila: es una frase, un eslogan o el nombre de un negocio.
LARGO_MAXIMO = 30


def _es_letra(caracter: str) -> bool:
    return unicodedata.category(caracter).startswith("L")


def nombre_para_saludar(nombre: Optional[str]) -> Optional[str]:
    """El nombre limpio (sin emojis ni símbolos alrededor) o None si no sirve para saludar."""
    if not nombre:
        return None
    # Se quedan solo letras, espacios, apóstrofos y guiones (María José, O'Neil, Ana-Lucía); lo demás (emojis, puntos,
    # signos) se vuelve espacio.
    limpio = "".join(c if _es_letra(c) or c in " '-" else " " for c in str(nombre))
    limpio = re.sub(r"\s+", " ", limpio).strip(" '-")
    if any(c.isdigit() for c in str(nombre)):
        return None  # «Juan2024», «0991234567», «Tienda 24/7»: no es un nombre de persona
    if sum(1 for c in limpio if _es_letra(c)) < 2 or len(limpio) > LARGO_MAXIMO:
        return None
    # TODO EN MAYÚSCULAS («JUAN PEREZ») se pasa a la forma normal para no «gritarle» su nombre.
    if limpio.isupper():
        limpio = limpio.title()
    return limpio
