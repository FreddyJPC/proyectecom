"""Direcciones de la web (slugs) y la referencia «(ref web: …)» que viaja de la web a WhatsApp."""
import pytest

from src.routes.publico.slug import (
    MAX_SLUG_GENERADO,
    es_slug_valido,
    extraer_referencia_web,
    mensaje_whatsapp,
    slug_de,
)


class TestSlug:
    @pytest.mark.parametrize(
        "texto, esperado",
        [
            ("Set 3 en 1: bowl, colador y rallador", "set-3-en-1-bowl-colador-y-rallador"),
            ("Tecnología", "tecnologia"),
            ("Niños & Bebés", "ninos-bebes"),
            ("  --Ropa   Moda--  ", "ropa-moda"),
            ("ÁÉÍÓÚ Ü Ñ", "aeiou-u-n"),
        ],
    )
    def test_desde_un_nombre(self, texto, esperado):
        assert slug_de(texto) == esperado

    def test_sin_nada_util_usa_el_respaldo(self):
        assert slug_de("¡¡¡!!!") == "producto"
        assert slug_de(None, respaldo="categoria") == "categoria"

    def test_largo_se_corta_sin_dejar_palabras_a_medias(self):
        slug = slug_de("palabra " * 30)
        assert len(slug) <= MAX_SLUG_GENERADO
        assert es_slug_valido(slug)
        assert slug.endswith("palabra")

    @pytest.mark.parametrize("valor", ["set-3-en-1", "a", "x1"])
    def test_validos(self, valor):
        assert es_slug_valido(valor)

    @pytest.mark.parametrize("valor", ["", None, "Set", "con espacio", "-inicio", "fin-", "doble--guion", "ñandu", "a" * 81])
    def test_invalidos(self, valor):
        assert not es_slug_valido(valor)


class TestReferenciaWeb:
    def test_el_mensaje_de_la_web_se_lee_de_vuelta(self):
        assert extraer_referencia_web(mensaje_whatsapp("el Set 3 en 1", "set-3-en-1")) == "set-3-en-1"

    @pytest.mark.parametrize(
        "texto",
        [
            "Hola, me interesa el Set (ref web: set-3-en-1)",
            "hola (REF WEB:SET-3-EN-1) cuánto cuesta?",
            "(ref  web :  set-3-en-1 )",
        ],
    )
    def test_tolera_mayusculas_y_espacios(self, texto):
        assert extraer_referencia_web(texto) == "set-3-en-1"

    @pytest.mark.parametrize("texto", [None, "", "Hola, quiero el set", "ref web: set-3-en-1", "(ref web: )", "(ref web: set_3)"])
    def test_sin_referencia(self, texto):
        assert extraer_referencia_web(texto) is None
