"""«Tienda web» en la ficha del producto (fase F1, migración 043): `PUT /productos-bot/<sku>/web`."""
import pytest
import responses

from src.app import create_app
from src.config.database import get_connection
from tests.conftest import AUTH_HEADER, mock_login_ok

PREFIJO = "TESTFICHAWEB-"


def _limpiar():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("delete from imagenes_producto where producto_sku like %s", (PREFIJO + "%",))
            cur.execute("delete from productos_bot_historial where sku like %s", (PREFIJO + "%",))
            cur.execute("delete from productos_bot where sku like %s", (PREFIJO + "%",))


@pytest.fixture(autouse=True)
def limpio():
    _limpiar()
    yield
    _limpiar()


def _producto(sufijo: str, nombre: str = "Set 3 en 1: bowl y colador", estado: str = "activo", con_foto: bool = True) -> str:
    sku = PREFIJO + sufijo
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "insert into productos_bot (sku, nombre, descripcion, precio, tiempo_entrega, estado, activo) "
                "values (%s, %s, 'd', 29.99, '2 días', %s, %s)",
                (sku, nombre, estado, estado == "activo"),
            )
            if con_foto:
                cur.execute(
                    "insert into imagenes_producto (producto_sku, url, storage_path, orden) values (%s, %s, %s, 0)",
                    (sku, f"https://cdn.ejemplo.test/{sufijo}.jpg", f"p-{sufijo.lower()}/foto.jpg"),
                )
    return sku


def _put(sku: str, cuerpo: dict):
    mock_login_ok()
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client().put(f"/productos-bot/{sku}/web", json=cuerpo, headers=AUTH_HEADER)


@responses.activate
def test_encender_arma_la_direccion_desde_el_nombre():
    sku = _producto("A")
    respuesta = _put(sku, {"publicado": True})
    assert respuesta.status_code == 200
    ficha = respuesta.get_json()
    assert ficha["webPublicado"] is True
    assert ficha["webSlug"] == "set-3-en-1-bowl-y-colador"
    assert ficha["webDestacado"] is False and ficha["webOrden"] is None
    # Queda en el historial con su propia acción (no como «editado»: no pide repetir la compra de prueba).
    assert ficha["historial"][0]["accion"] == "web"


@responses.activate
def test_dos_productos_con_el_mismo_nombre_no_chocan():
    _put(_producto("A"), {"publicado": True})
    ficha = _put(_producto("B"), {"publicado": True}).get_json()
    assert ficha["webSlug"] == "set-3-en-1-bowl-y-colador-2"


@responses.activate
def test_direccion_elegida_destacado_y_orden():
    ficha = _put(_producto("A"), {"publicado": True, "slug": "Set-3-En-1", "destacado": True, "orden": 2}).get_json()
    assert (ficha["webSlug"], ficha["webDestacado"], ficha["webOrden"]) == ("set-3-en-1", True, 2)


@responses.activate
def test_direccion_invalida_o_repetida_es_422():
    _put(_producto("A"), {"publicado": True, "slug": "set-3-en-1"})
    otro = _producto("B")
    assert _put(otro, {"publicado": True, "slug": "con espacios"}).status_code == 422
    repetida = _put(otro, {"publicado": True, "slug": "set-3-en-1"})
    assert repetida.status_code == 422
    assert "ya la usa otro producto" in repetida.get_json()["detalle"]["producto"][0]


@responses.activate
def test_sin_foto_no_se_puede_mostrar_en_la_web():
    respuesta = _put(_producto("A", con_foto=False), {"publicado": True})
    assert respuesta.status_code == 422
    assert "foto" in respuesta.get_json()["detalle"]["producto"][0]


@responses.activate
def test_apagar_conserva_la_direccion():
    sku = _producto("A")
    _put(sku, {"publicado": True})
    ficha = _put(sku, {"publicado": False}).get_json()
    assert ficha["webPublicado"] is False
    assert ficha["webSlug"] == "set-3-en-1-bowl-y-colador"


@responses.activate
def test_aviso_si_esta_marcado_pero_pausado():
    sku = _producto("A", estado="pausado")
    ficha = _put(sku, {"publicado": True}).get_json()
    assert any("no se ve mientras esté «pausado»" in a for a in ficha["verificacion"]["avisos"])


@responses.activate
def test_archivado_no_se_edita():
    assert _put(_producto("A", estado="archivado"), {"publicado": True}).status_code == 409


@responses.activate
def test_sin_cambios_no_escribe_historial():
    sku = _producto("A")
    _put(sku, {"publicado": False})
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("select count(*) from productos_bot_historial where sku = %s", (sku,))
            assert cur.fetchone()[0] == 0


@responses.activate
def test_la_lista_dice_si_esta_en_la_web():
    sku = _producto("A")
    _put(sku, {"publicado": True})
    mock_login_ok()
    app = create_app()
    lista = app.test_client().get("/productos-bot", headers=AUTH_HEADER).get_json()
    assert next(p for p in lista if p["sku"] == sku)["webPublicado"] is True
