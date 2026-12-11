"""
Enlaces de la tienda vieja (fase F2c): `GET /publico/viejo/<id>` dice a qué ficha nueva lleva `/tienda/<id>` o
`/product/<id>`. Solo responde la dirección pública, y solo si el producto se trajo y hoy se ve en la web.
"""
import uuid

import pytest

from src.config.database import get_connection
from tests.unit.routes.publico.test_publico import _client, _producto, limpio  # noqa: F401 (limpio es la fixture)


@pytest.fixture(autouse=True)
def sin_filas_viejas():
    creados = []
    yield creados
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("delete from tienda_vieja_productos where id_viejo = any(%s::uuid[])", (creados,))


def _viejo(creados, sku=None, estado="importado") -> str:
    id_viejo = str(uuid.uuid4())
    creados.append(id_viejo)
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "insert into tienda_vieja_productos (id_viejo, nombre, variantes, estado, producto_sku) "
                "values (%s, 'TESTWEB viejo', '[]'::jsonb, %s, %s)",
                (id_viejo, estado, sku),
            )
    return id_viejo


class TestEnlacesViejos:
    def test_lleva_a_la_ficha_nueva_si_se_trajo_y_esta_publicado(self, sin_filas_viejas):
        sku = _producto("TRAIDO")
        id_viejo = _viejo(sin_filas_viejas, sku)
        respuesta = _client().get(f"/publico/viejo/{id_viejo}")
        assert respuesta.status_code == 200
        assert respuesta.get_json() == {"slug": "testweb-traido"}
        assert "public" in respuesta.headers["Cache-Control"]

    def test_acepta_mayusculas(self, sin_filas_viejas):
        id_viejo = _viejo(sin_filas_viejas, _producto("MAYUS"))
        assert _client().get(f"/publico/viejo/{id_viejo.upper()}").get_json() == {"slug": "testweb-mayus"}

    @pytest.mark.parametrize(
        "ajuste",
        [
            {"publicado": False},
            {"estado": "borrador"},
            {"estado": "pausado"},
        ],
    )
    def test_no_lleva_a_un_producto_que_no_se_ve(self, sin_filas_viejas, ajuste):
        id_viejo = _viejo(sin_filas_viejas, _producto("OCULTO", **ajuste))
        assert _client().get(f"/publico/viejo/{id_viejo}").status_code == 404

    def test_agotado_si_se_ve(self, sin_filas_viejas):
        id_viejo = _viejo(sin_filas_viejas, _producto("AGOTADO", estado="agotado"))
        assert _client().get(f"/publico/viejo/{id_viejo}").get_json() == {"slug": "testweb-agotado"}

    @pytest.mark.parametrize("estado", ["pendiente", "descartado"])
    def test_sin_traer_es_404(self, sin_filas_viejas, estado):
        id_viejo = _viejo(sin_filas_viejas, None, estado=estado)
        assert _client().get(f"/publico/viejo/{id_viejo}").status_code == 404

    def test_producto_borrado_es_404(self, sin_filas_viejas):
        sku = _producto("BORRADO")
        id_viejo = _viejo(sin_filas_viejas, sku)
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("delete from productos_bot where sku = %s", (sku,))
        assert _client().get(f"/publico/viejo/{id_viejo}").status_code == 404

    @pytest.mark.parametrize("id_viejo", [str(uuid.uuid4()), "no-es-un-id", "1' or '1'='1", "0" * 40])
    def test_desconocido_o_invalido_es_404(self, id_viejo):
        respuesta = _client().get(f"/publico/viejo/{id_viejo}")
        assert respuesta.status_code == 404
        assert respuesta.headers["Cache-Control"] == "no-store"

    def test_no_pide_login_y_no_dice_nada_mas(self, sin_filas_viejas):
        id_viejo = _viejo(sin_filas_viejas, _producto("SOLO"))
        datos = _client().get(f"/publico/viejo/{id_viejo}").get_json()
        assert set(datos) == {"slug"}
