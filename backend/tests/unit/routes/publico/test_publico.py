"""
API pública de la tienda web (fase F1): `GET /publico/*` sin login, contra la base de pruebas.

Lo más importante que vigilan estas pruebas: que NADA interno salga a la web (costos, notas internas, temas que no se
responden, reglas de regateo, bodega, proveedor, SKU), que solo se vea lo que el dueño publicó, y que el precio sea el
mismo que calcula Victoria.
"""
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
import responses

from src.app import create_app
from src.config.database import get_connection
from src.routes.publico.servicio import (
    DemasiadasConsultas,
    MemoriaPublica,
    PublicoServicio,
    agotado,
    memoria_publica,
)
from tests.conftest import AUTH_HEADER, mock_login_ok

PREFIJO = "TESTWEB-"
CAT = "TESTWEB Categoría"


def _limpiar():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("delete from oferta_items where producto_sku like %s", (PREFIJO + "%",))
            cur.execute("delete from ofertas where nombre like %s", ("TESTWEB%",))
            cur.execute("delete from producto_escalas where producto_sku like %s", (PREFIJO + "%",))
            cur.execute("delete from imagenes_producto where producto_sku like %s", (PREFIJO + "%",))
            cur.execute("delete from producto_entregas where producto_sku like %s", (PREFIJO + "%",))
            cur.execute("delete from productos_bot_historial where sku like %s", (PREFIJO + "%",))
            cur.execute("delete from productos_bot where sku like %s", (PREFIJO + "%",))
            cur.execute("delete from categorias_producto where nombre like %s", ("TESTWEB%",))


@pytest.fixture(autouse=True)
def limpio():
    _limpiar()
    memoria_publica.reiniciar()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("select transferencia_tipo, transferencia_valor from ajustes_negocio where id = 1")
            antes = cur.fetchone()
            cur.execute("update ajustes_negocio set transferencia_tipo = null, transferencia_valor = null where id = 1")
    yield
    _limpiar()
    memoria_publica.reiniciar()
    if antes is not None:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "update ajustes_negocio set transferencia_tipo = %s, transferencia_valor = %s where id = 1", antes
                )


def _client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def _categoria(nombre=CAT, slug="testweb-cat", web_visible=True, orden=None) -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "insert into categorias_producto (nombre, slug, web_visible, orden) values (%s, %s, %s, %s) returning id",
                (nombre, slug, web_visible, orden),
            )
            return cur.fetchone()[0]


def _producto(
    sufijo: str,
    precio="29.99",
    slug=None,
    publicado=True,
    estado="activo",
    categoria_id=None,
    stock=10,
    proveedor_id=1,
    controla_stock=True,
    destacado=False,
    orden=None,
    envio_incluido=True,
    transferencia=(None, None),
    max_unidades=3,
    descripcion="Un producto de prueba",
) -> str:
    sku = PREFIJO + sufijo
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                insert into productos_bot (
                    sku, nombre, descripcion, precio, tiempo_entrega, estado, activo, categoria_id, stock_ultimo,
                    proveedor_id, controla_stock, costo_rocketfy, costo_propio, notas_internas, temas_no_responder,
                    regateo_tipo, regateo_valor, bodega, web_publicado, web_slug, web_destacado, web_orden,
                    envio_incluido, transferencia_tipo, transferencia_valor, max_unidades_por_pedido, variantes,
                    preguntas_frecuentes, publicado_en
                ) values (%s, %s, %s, %s, '2 a 4 días', %s, %s, %s, %s, %s, %s, 11.11, 12.12, 'NOTA SECRETA DEL DUEÑO',
                          'TEMA PROHIBIDO', 'porcentaje', 9.00, 'BODEGA-INTERNA', %s, %s, %s, %s, %s, %s, %s, %s,
                          'Rojo, azul', 'P: ¿Es de acero? R: Sí.', now())
                """,
                (
                    sku, f"TESTWEB {sufijo}", descripcion, precio, estado, estado == "activo", categoria_id, stock,
                    proveedor_id, controla_stock, publicado, slug or ("testweb-" + sufijo.lower()), destacado, orden,
                    envio_incluido, transferencia[0], transferencia[1], max_unidades,
                ),
            )
    return sku


def _imagen(sku: str, archivo: str, orden: int, url=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "insert into imagenes_producto (producto_sku, url, storage_path, orden) values (%s, %s, %s, %s)",
                (sku, url or f"https://cdn.ejemplo.test/fotos/{archivo}", f"p-{sku.lower()}/{archivo}", orden),
            )


def _escala(sku: str, cantidad: int, total: str):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "insert into producto_escalas (producto_sku, cantidad, precio_total) values (%s, %s, %s)", (sku, cantidad, total)
            )


def _oferta(nombre: str, skus, visibilidad="publica", hasta=None, cupo=None, precio="50.00", estado="activa") -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "insert into ofertas (nombre, precio, visibilidad, hasta, cupo, estado, transferencia_tipo, transferencia_valor) "
                "values (%s, %s, %s, %s, %s, %s, 'monto', 5.00) returning id",
                (nombre, precio, visibilidad, hasta, cupo, estado),
            )
            oferta_id = cur.fetchone()[0]
            for orden, sku in enumerate(skus):
                cur.execute(
                    "insert into oferta_items (oferta_id, producto_sku, cantidad, orden) values (%s, %s, 1, %s)",
                    (oferta_id, sku, orden),
                )
            return oferta_id


# ---------------------------------------------------------------------------
# Lógica pura
# ---------------------------------------------------------------------------
class TestAgotado:
    @pytest.mark.parametrize(
        "fila, esperado",
        [
            ({"estado": "agotado", "stock_ultimo": 5}, True),
            ({"estado": "activo", "stock_ultimo": None}, False),
            ({"estado": "activo", "stock_ultimo": 0}, True),  # Rocketfy sin stock
            ({"estado": "activo", "stock_ultimo": 3}, False),
            ({"estado": "activo", "stock_ultimo": 0, "proveedor_cierre": "manual", "controla_stock": True}, True),
            ({"estado": "activo", "stock_ultimo": 0, "proveedor_cierre": "manual", "controla_stock": False}, False),
        ],
    )
    def test_casos(self, fila, esperado):
        assert agotado(fila) is esperado


class TestPrecios:
    def _precios(self, fila, escalas=(), negocio=(None, None)):
        base = {"precio": Decimal("29.99"), "max_unidades_por_pedido": 3, "transferencia_tipo": None, "transferencia_valor": None}
        return PublicoServicio._precios_de({**base, **fila}, list(escalas), negocio)

    def test_sin_reglas_solo_el_precio(self):
        assert self._precios({}) == {"precio": "29.99", "precio_transferencia": None, "por_cantidad": []}

    def test_regla_del_producto(self):
        assert self._precios({"transferencia_tipo": "precio", "transferencia_valor": Decimal("25")})["precio_transferencia"] == "25.00"

    def test_si_el_producto_no_tiene_regla_usa_la_del_negocio(self):
        assert self._precios({}, negocio=("porcentaje", Decimal("10")))["precio_transferencia"] == "26.99"

    def test_la_transferencia_que_no_rebaja_no_se_muestra(self):
        assert self._precios({"transferencia_tipo": "precio", "transferencia_valor": Decimal("40")})["precio_transferencia"] is None

    def test_precio_por_cantidad_hasta_el_maximo_por_pedido(self):
        escalas = [{"cantidad": 2, "precio_total": Decimal("55")}, {"cantidad": 4, "precio_total": Decimal("100")}]
        assert self._precios({}, escalas)["por_cantidad"] == [{"cantidad": 2, "precio_total": "55.00"}]


class TestMemoria:
    def test_recuerda_y_olvida_al_invalidar(self):
        memoria = MemoriaPublica(segundos=60, tope_por_minuto=10)
        llamadas = []
        assert memoria.obtener("a", lambda: llamadas.append(1) or "uno") == "uno"
        assert memoria.obtener("a", lambda: llamadas.append(1) or "dos") == "uno"
        memoria.invalidar()
        assert memoria.obtener("a", lambda: llamadas.append(1) or "tres") == "tres"
        assert len(llamadas) == 2

    def test_tope_de_consultas_nuevas(self):
        memoria = MemoriaPublica(segundos=60, tope_por_minuto=2)
        memoria.obtener("a", lambda: 1)
        memoria.obtener("b", lambda: 2)
        assert memoria.obtener("a", lambda: 9) == 1  # lo recordado no cuenta para el tope
        with pytest.raises(DemasiadasConsultas):
            memoria.obtener("c", lambda: 3)


# ---------------------------------------------------------------------------
# HTTP contra la base de pruebas
# ---------------------------------------------------------------------------
class TestAcceso:
    def test_get_no_pide_login(self):
        assert _client().get("/publico/catalogo").status_code == 200

    def test_otros_metodos_siguen_pidiendo_login(self):
        cliente = _client()
        assert cliente.post("/publico/catalogo").status_code == 401
        assert cliente.delete("/publico/productos/x").status_code == 401

    def test_el_login_sigue_igual_para_el_resto(self):
        assert _client().get("/productos-bot").status_code == 401

    def test_solo_rutas_de_lectura_bajo_publico(self):
        app = create_app()
        reglas = [r for r in app.url_map.iter_rules() if r.rule.startswith("/publico")]
        assert reglas, "debe haber rutas públicas"
        for regla in reglas:
            assert regla.endpoint.startswith("publico.")
            assert regla.methods - {"GET", "HEAD", "OPTIONS"} == set()

    def test_respuesta_con_cache(self):
        assert "max-age=60" in _client().get("/publico/catalogo").headers["Cache-Control"]


class TestNadaInternoSaleALaWeb:
    def test_ficha_catalogo_y_ofertas_sin_datos_internos(self):
        cat = _categoria()
        sku = _producto("A", categoria_id=cat, envio_incluido=False)
        otro = _producto("B", categoria_id=cat)
        _imagen(sku, "foto.jpg", 0)
        _oferta("TESTWEB Combo", [sku, otro])
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "insert into producto_entregas (producto_sku, nombre, tipo, costo_cliente, costo_negocio, direccion_retiro, "
                    "resto_del_pais) values (%s, 'Envío nacional', 'envio', 4.00, 3.33, 'CALLE SECRETA 123', true)",
                    (sku,),
                )
        cliente = _client()
        textos = [
            cliente.get("/publico/productos/testweb-a").get_data(as_text=True),
            cliente.get("/publico/catalogo").get_data(as_text=True),
            cliente.get("/publico/ofertas").get_data(as_text=True),
            cliente.get("/publico/categorias").get_data(as_text=True),
            cliente.get("/publico/mapa").get_data(as_text=True),
        ]
        for texto in textos:
            for prohibido in (
                "11.11", "12.12", "3.33", "NOTA SECRETA", "TEMA PROHIBIDO", "BODEGA-INTERNA", "CALLE SECRETA",
                "costo", "Costo", "regateo", "notas", "temas", "bodega", "proveedor", "sku", PREFIJO,
            ):
                assert prohibido not in texto, f"«{prohibido}» se filtró a la web: {texto[:300]}"

    def test_la_ficha_solo_trae_campos_conocidos(self):
        _producto("A")
        ficha = _client().get("/publico/productos/testweb-a").get_json()
        assert set(ficha) == {
            "slug", "nombre", "precio", "precioTransferencia", "porCantidad", "imagenUrl", "categoria", "agotado",
            "destacado", "envioIncluido", "descripcion", "variantes", "preguntasFrecuentes", "tiempoEntrega",
            "metodosPago", "imagenes", "envioGratisDesdeUnidades", "envioGratisDesdeMonto", "entregas",
            "mensajeWhatsapp", "actualizadoEn",
        }


class TestQueSeVe:
    def test_solo_lo_publicado_y_activo_o_agotado(self):
        _producto("VISIBLE")
        _producto("APAGADO", publicado=False)
        _producto("BORRADOR", estado="borrador")
        _producto("PAUSADO", estado="pausado")
        _producto("ARCHIVADO", estado="archivado")
        _producto("AGOTADO", estado="agotado")
        datos = _client().get("/publico/catalogo").get_json()
        slugs = {p["slug"]: p for p in datos["productos"] if p["slug"].startswith("testweb-")}
        assert set(slugs) == {"testweb-visible", "testweb-agotado"}
        assert slugs["testweb-agotado"]["agotado"] is True
        assert slugs["testweb-visible"]["agotado"] is False

    def test_ficha_de_un_producto_no_publicado_es_404(self):
        _producto("APAGADO", publicado=False)
        _producto("PAUSADO", estado="pausado")
        cliente = _client()
        assert cliente.get("/publico/productos/testweb-apagado").status_code == 404
        assert cliente.get("/publico/productos/testweb-pausado").status_code == 404
        assert cliente.get("/publico/productos/NO VALIDO").status_code == 404

    def test_ficha_completa(self):
        cat = _categoria()
        sku = _producto("A", categoria_id=cat, transferencia=("precio", "25.00"), envio_incluido=False)
        _imagen(sku, "video.mp4", 0)
        _imagen(sku, "foto1.jpg", 1)
        _imagen(sku, "foto2.jpg", 2)
        _escala(sku, 2, "55.00")
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "insert into producto_entregas (producto_sku, nombre, tipo, costo_cliente, resto_del_pais, tiempo_entrega) "
                    "values (%s, 'Envío nacional', 'envio', 4.00, true, '3 días')",
                    (sku,),
                )
        ficha = _client().get("/publico/productos/testweb-a").get_json()
        assert ficha["precio"] == "29.99"
        assert ficha["precioTransferencia"] == "25.00"
        assert ficha["porCantidad"] == [{"cantidad": 2, "precioTotal": "55.00"}]
        assert ficha["categoria"] == {"slug": "testweb-cat", "nombre": CAT}
        # La foto principal es la primera FOTO (no el video); la galería va completa y en orden.
        assert ficha["imagenUrl"].endswith("/foto1.jpg")
        assert [i["tipo"] for i in ficha["imagenes"]] == ["video", "imagen", "imagen"]
        assert ficha["entregas"] == [
            {"nombre": "Envío nacional", "tipo": "envio", "precio": "4.00", "tiempoEntrega": "3 días",
             "provincias": [], "cantones": [], "restoDelPais": True}
        ]
        assert ficha["mensajeWhatsapp"] == "Hola, me interesa TESTWEB A (ref web: testweb-a)"
        assert ficha["metodosPago"] == ["contraentrega", "transferencia"]

    def test_categoria_oculta_no_se_muestra_ni_en_el_producto(self):
        cat = _categoria(web_visible=False)
        _producto("A", categoria_id=cat)
        cliente = _client()
        assert "testweb-cat" not in [c["slug"] for c in cliente.get("/publico/categorias").get_json()]
        assert cliente.get("/publico/productos/testweb-a").get_json()["categoria"] is None

    def test_categorias_con_productos_a_la_vista(self):
        con = _categoria()
        _categoria(nombre="TESTWEB Vacía", slug="testweb-vacia")
        _producto("A", categoria_id=con)
        categorias = {c["slug"]: c for c in _client().get("/publico/categorias").get_json()}
        assert categorias["testweb-cat"]["productos"] == 1
        assert "testweb-vacia" not in categorias


class TestCatalogo:
    def test_orden_por_precio_en_todo_el_catalogo_no_solo_en_la_pagina(self):
        cat = _categoria()
        for sufijo, precio in (("A", "30.00"), ("B", "10.00"), ("C", "20.00")):
            _producto(sufijo, precio=precio, categoria_id=cat)
        cliente = _client()
        precios = [
            cliente.get(f"/publico/catalogo?categoria=testweb-cat&orden=precio_asc&porPagina=1&pagina={n}").get_json()["productos"][0]["precio"]
            for n in (1, 2, 3)
        ]
        assert precios == ["10.00", "20.00", "30.00"]
        assert cliente.get("/publico/catalogo?categoria=testweb-cat&porPagina=1").get_json()["total"] == 3

    def test_destacados_primero(self):
        cat = _categoria()
        _producto("NORMAL", categoria_id=cat)
        _producto("DESTACADO", categoria_id=cat, destacado=True)
        datos = _client().get("/publico/catalogo?categoria=testweb-cat").get_json()
        assert [p["slug"] for p in datos["productos"]][0] == "testweb-destacado"
        assert datos["productos"][0]["destacado"] is True

    def test_busqueda_por_texto_sin_comodines(self):
        cat = _categoria()
        _producto("A", categoria_id=cat, descripcion="Colador de acero")
        _producto("B", categoria_id=cat, descripcion="Audífonos")
        cliente = _client()
        assert [p["slug"] for p in cliente.get("/publico/catalogo?categoria=testweb-cat&q=ACERO").get_json()["productos"]] == ["testweb-a"]
        assert cliente.get("/publico/catalogo?categoria=testweb-cat&q=%25").get_json()["total"] == 0

    @pytest.mark.parametrize("consulta", ["lampara", "LAMPARA", "lámpara", "Lampara%20pina", "pina%20%20lampara"])
    def test_busqueda_sin_tildes_y_por_palabras(self, consulta):
        """En el celular casi nadie escribe tildes: «lampara» encuentra «Lámpara» y «pina» encuentra «Piña». Cada palabra
        se busca por separado y en cualquier orden."""
        cat = _categoria()
        _producto("A", categoria_id=cat, descripcion="Lámpara con forma de Piña")
        _producto("B", categoria_id=cat, descripcion="Botella térmica")
        datos = _client().get(f"/publico/catalogo?categoria=testweb-cat&q={consulta}").get_json()
        assert [p["slug"] for p in datos["productos"]] == ["testweb-a"]

    def test_todas_las_palabras_deben_aparecer(self):
        cat = _categoria()
        _producto("A", categoria_id=cat, descripcion="Lámpara de mesa")
        assert _client().get("/publico/catalogo?categoria=testweb-cat&q=lampara%20botella").get_json()["total"] == 0

    @pytest.mark.parametrize(
        "consulta", ["orden=barato", "pagina=0", "porPagina=500", "pagina=uno", "categoria=No%20Valida"]
    )
    def test_consultas_invalidas(self, consulta):
        assert _client().get(f"/publico/catalogo?{consulta}").status_code == 422


class TestOfertas:
    def test_solo_publicas_vigentes_y_con_todo_publicado(self):
        a = _producto("A")
        b = _producto("B")
        oculto = _producto("C", publicado=False)
        ayer = datetime.now(timezone.utc) - timedelta(days=1)
        _oferta("TESTWEB Buena", [a, b])
        _oferta("TESTWEB Solo anuncio", [a], visibilidad="anuncio")
        _oferta("TESTWEB Vencida", [a], hasta=ayer)
        _oferta("TESTWEB Con producto oculto", [a, oculto])
        _oferta("TESTWEB Pausada", [a], estado="pausada")
        ofertas = [o for o in _client().get("/publico/ofertas").get_json() if o["nombre"].startswith("TESTWEB")]
        assert [o["nombre"] for o in ofertas] == ["TESTWEB Buena"]
        assert ofertas[0]["precio"] == "50.00"
        assert ofertas[0]["precioTransferencia"] == "45.00"
        assert [p["slug"] for p in ofertas[0]["productos"]] == ["testweb-a", "testweb-b"]

    def test_oferta_con_un_producto_agotado_no_se_muestra(self):
        a = _producto("A")
        agotado_ = _producto("B", stock=0)
        _oferta("TESTWEB Con agotado", [a, agotado_])
        assert not [o for o in _client().get("/publico/ofertas").get_json() if o["nombre"].startswith("TESTWEB")]


class TestMemoriaYAvisos:
    def test_recuerda_hasta_que_el_panel_cambia_algo(self, monkeypatch):
        import src.app as modulo_app

        avisos = []
        monkeypatch.setattr(modulo_app, "avisar_cambio_en_catalogo", lambda: avisos.append(1) or True)
        cat = _categoria()
        _producto("A", precio="29.99", categoria_id=cat)
        cliente = _client()
        assert cliente.get("/publico/productos/testweb-a").get_json()["precio"] == "29.99"
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("update productos_bot set precio = 19.99 where sku = %s", (PREFIJO + "A",))
        # Cambio por fuera del panel: se sigue viendo lo recordado (máximo CACHE_SEGUNDOS).
        assert cliente.get("/publico/productos/testweb-a").get_json()["precio"] == "29.99"
        with responses.RequestsMock() as mocks:
            mock_login_ok_en(mocks)
            respuesta = cliente.patch(f"/categorias-producto/{cat}", json={"activo": True}, headers=AUTH_HEADER)
        assert respuesta.status_code == 200
        assert avisos == [1]
        assert cliente.get("/publico/productos/testweb-a").get_json()["precio"] == "19.99"

    def test_una_peticion_rechazada_no_avisa(self, monkeypatch):
        import src.app as modulo_app

        avisos = []
        monkeypatch.setattr(modulo_app, "avisar_cambio_en_catalogo", lambda: avisos.append(1) or True)
        assert _client().patch("/categorias-producto/1", json={}).status_code == 401
        assert avisos == []

    def test_demasiadas_consultas_responde_429(self, monkeypatch):
        monkeypatch.setattr(memoria_publica, "_tope", 0)
        respuesta = _client().get("/publico/categorias")
        assert respuesta.status_code == 429
        assert respuesta.headers["Retry-After"] == "30"
        assert respuesta.headers["Cache-Control"] == "no-store"


def mock_login_ok_en(mocks) -> None:
    """Como `mock_login_ok`, pero dentro de un `RequestsMock` propio (el test no usa @responses.activate)."""
    from tests.conftest import SUPABASE_URL

    mocks.add(
        responses.GET,
        f"{SUPABASE_URL}/auth/v1/user",
        json={"id": "00000000-0000-0000-0000-000000000000", "email": "dueno@example.test"},
        status=200,
    )
