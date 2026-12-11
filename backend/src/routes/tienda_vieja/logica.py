"""Traer productos de la tienda vieja (fase F2, migración 046): qué se puede traer y cómo queda.

Decisión D-01 de Freddy (punto 2): se traen solo los que él elija, NO los de marca ni las réplicas, y entran apagados.
Este archivo decide, solo con el nombre del producto:
- «bloqueado»: lleva el nombre de una marca de terceros en ropa, calzado o tecnología, o se anuncia como réplica
  («1.1», «AAA»…). No se puede traer: venderlo con ese nombre y esas fotos es un riesgo legal (CLAUDE.md: «Nada de
  productos, fotos ni letras de marcas de terceros»).
- «revisar»: es un producto de marca que se revende original (suplementos y accesorios). Se puede traer solo si el
  dueño confirma que es original y que las fotos son suyas o del proveedor.
- sin aviso: se puede traer.
"""
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Tuple

NIVEL_BLOQUEADO = "bloqueado"
NIVEL_REVISAR = "revisar"

# (palabra o frase, nombre que se le muestra al dueño). Se compara sin tildes, en minúsculas y por palabras enteras.
_MARCAS_BLOQUEADAS: Tuple[Tuple[str, str], ...] = (
    ("iphone", "Apple"), ("ipad", "Apple"), ("airpods", "Apple"), ("apple", "Apple"), ("macbook", "Apple"),
    ("nike", "Nike"), ("jordan", "Nike (Jordan)"), ("adidas", "Adidas"), ("new balance", "New Balance"),
    ("gymshark", "Gymshark"), ("optimum nutrition", "Optimum Nutrition"), ("gold standard", "Optimum Nutrition"),
    ("ferrari", "Ferrari"), ("porsche", "Porsche"), ("porshe", "Porsche"), ("mclaren", "McLaren"),
    ("2pac", "una persona famosa (2Pac)"),
)
_SENALES_DE_REPLICA: Tuple[str, ...] = ("1.1", "aaa", "replica", "replicas", "clon")
_MARCAS_A_REVISAR: Tuple[Tuple[str, str], ...] = (
    ("everlast", "Everlast"), ("biotech", "BioTechUSA"), ("biotechusa", "BioTechUSA"), ("cbum", "CBUM"),
    ("itholate", "CBUM"), ("dragonpharma", "Dragon Pharma"), ("dragon pharma", "Dragon Pharma"), ("venom", "Dragon Pharma"),
    ("nutrex", "Nutrex"), ("iso 100", "Dymatize"), ("psychotic", "Insane Labz"), ("phorm", "Phorm"),
    ("mrs taste", "Mrs. Taste"), ("mrstaste", "Mrs. Taste"), ("king whey", "Ronnie Coleman"), ("levro", "Levrone"),
    ("black viper", "Black Viper"), ("best whey", "Best Whey"), ("dark bar", "Dark Bar"), ("protein crisp", "Protein Crisp"),
    ("iso hd", "BPI Sports"),
)


def _normalizar(texto: str) -> str:
    """«Mrs.Taste  BBQ» -> «mrs taste bbq»; «Réplica» -> «replica». Los puntos entre números se respetan («1.1»)."""
    sin_tildes = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii").lower()
    sin_tildes = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", sin_tildes)
    return " " + re.sub(r"[^a-z0-9.]+", " ", sin_tildes).strip() + " "


def _contiene(nombre_normalizado: str, frase: str) -> bool:
    return f" {frase} " in nombre_normalizado


def revisar_marca(nombre: str) -> Tuple[Optional[str], Optional[str]]:
    """(nivel, motivo para el dueño). (None, None) si se puede traer sin aviso."""
    texto = _normalizar(nombre)
    for senal in _SENALES_DE_REPLICA:
        if _contiene(texto, senal):
            return NIVEL_BLOQUEADO, f"Se anuncia como réplica («{senal}»). Las réplicas no se venden en la tienda."
    for frase, marca in _MARCAS_BLOQUEADAS:
        if _contiene(texto, frase):
            return NIVEL_BLOQUEADO, f"Lleva el nombre de {marca}. Los productos de marca de terceros no pasan a la tienda nueva."
    for frase, marca in _MARCAS_A_REVISAR:
        if _contiene(texto, frase):
            return NIVEL_REVISAR, f"Es de la marca {marca}. Tráelo solo si es original y las fotos son tuyas o del proveedor."
    return None, None


def _dinero(valor: Any) -> Optional[Decimal]:
    try:
        numero = Decimal(str(valor)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return numero if numero > 0 else None


def precio_de(variantes: List[Dict[str, Any]]) -> Optional[Decimal]:
    """El precio más bajo de sus variantes (el que se anunciaba «desde»). None si ninguna tiene precio."""
    precios = [p for p in (_dinero(v.get("precio")) for v in variantes) if p is not None]
    return min(precios) if precios else None


def texto_de_variantes(variantes: List[Dict[str, Any]], maximo: int = 500) -> Optional[str]:
    """«S, M, L, XL» (y el precio de las que cuestan distinto: «S, M, XL ($20.00)»)."""
    base = precio_de(variantes)
    partes = []
    for variante in variantes:
        nombre = re.sub(r"\s+", " ", str(variante.get("nombre") or "")).strip()
        if not nombre:
            continue
        precio = _dinero(variante.get("precio"))
        if precio is not None and base is not None and precio != base:
            nombre = f"{nombre} (${precio:.2f})"
        if nombre not in partes:
            partes.append(nombre)
    if len(partes) <= 1:
        return None
    texto = ", ".join(partes)
    return texto if len(texto) <= maximo else texto[: maximo - 1].rstrip(", ") + "…"


def descripcion_de(nombre: str, descripcion: Optional[str]) -> str:
    """La descripción vieja, sin espacios de más. Si no tenía, el nombre (el dueño la mejora después en la ficha)."""
    texto = re.sub(r"[ \t]+", " ", (descripcion or "")).strip()
    return texto or nombre.strip()


def categoria_sugerida(categorias_viejas: List[str], categorias_del_panel: List[Dict[str, Any]]) -> Optional[int]:
    """La categoría del panel con el mismo nombre que alguna de la tienda vieja (sin tildes ni mayúsculas). La más
    específica primero: «Ropa» antes que «Hombre»/«Mujer», que en la tienda vieja eran filtros y no tipos de producto."""
    por_nombre = {_normalizar(c["nombre"]): c["id"] for c in categorias_del_panel if c.get("activo", True)}
    generales = {" hombre ", " mujer "}
    ordenadas = sorted(categorias_viejas, key=lambda n: _normalizar(n) in generales)
    for nombre in ordenadas:
        encontrada = por_nombre.get(_normalizar(nombre))
        if encontrada is not None:
            return encontrada
    return None
