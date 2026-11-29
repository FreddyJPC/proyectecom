"""
Revisión de los datos del pedido que el cliente escribe a mano (lógica pura, entrada 0.0.179): cédula, celular de contacto y
correo. Se piden en un solo mensaje fijo y la gente los escribe con espacios, guiones o el +593 delante.

Por qué se revisan: la cédula sirve para retirar en la agencia de Servientrega y el celular es el que llama la transportadora;
un dígito de más o de menos hace que el paquete no se entregue. Si algo no cuadra no se guarda y Victoria lo vuelve a pedir (con
amabilidad); nunca se «corrige» inventando dígitos.
"""
import re
from typing import Optional, Tuple

_SOLO_DIGITOS = re.compile(r"\D")
_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def _cedula_valida(numero: str) -> bool:
    """Cédula ecuatoriana de 10 dígitos: provincia 01–24 (o 30, cédulas de extranjeros residentes) y dígito verificador
    (módulo 10, el algoritmo público del Registro Civil)."""
    provincia = int(numero[:2])
    if not (1 <= provincia <= 24 or provincia == 30) or int(numero[2]) >= 6:
        return False
    suma = 0
    for i, digito in enumerate(numero[:9]):
        valor = int(digito) * (2 if i % 2 == 0 else 1)
        suma += valor - 9 if valor > 9 else valor
    return (10 - suma % 10) % 10 == int(numero[9])


def revisar_cedula(texto: Optional[str]) -> Tuple[Optional[str], str]:
    """(cédula limpia, problema). Acepta 10 dígitos (cédula) o 13 (RUC de persona: la cédula + 001)."""
    numero = _SOLO_DIGITOS.sub("", texto or "")
    if len(numero) == 13 and numero.endswith("001"):
        numero = numero[:10]
    if len(numero) != 10:
        return None, "La cédula debe tener 10 dígitos: pídesela de nuevo con amabilidad."
    if not _cedula_valida(numero):
        return None, "Ese número de cédula no es válido (puede tener un dígito cambiado): pídele que lo revise y te lo escriba otra vez."
    return numero, ""


def revisar_celular(texto: Optional[str]) -> Tuple[Optional[str], str]:
    """(celular como lo escribe un ecuatoriano, 09XXXXXXXX; problema). Acepta +593, 593 o 0 delante, espacios y guiones."""
    numero = _SOLO_DIGITOS.sub("", texto or "")
    if numero.startswith("593") and len(numero) == 12:
        numero = "0" + numero[3:]
    elif numero.startswith("9") and len(numero) == 9:
        numero = "0" + numero
    if len(numero) == 10 and numero.startswith("09"):
        return numero, ""
    return None, "Ese celular no parece válido (en Ecuador son 10 dígitos y empiezan con 09): pídeselo de nuevo."


def revisar_correo(texto: Optional[str]) -> Tuple[Optional[str], str]:
    """(correo en minúsculas, problema). El correo es OPCIONAL: si no lo tiene, no se insiste."""
    correo = (texto or "").strip().lower()
    if _CORREO.match(correo) and len(correo) <= 120:
        return correo, ""
    return None, "Ese correo no parece válido: pídele que lo revise. Si no tiene correo, no insistas (es opcional)."
