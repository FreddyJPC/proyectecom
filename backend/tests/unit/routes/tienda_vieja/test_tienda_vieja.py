"""Fase F2 (migración 046): traer productos de la tienda vieja al panel. Contra la base de pruebas (nunca la de producción)."""
import uuid

import pytest
import responses

from src.app import create_app
from src.config.database import get_connection
from src.routes.tienda_vieja.logica import (
    NIVEL_BLOQUEADO,
    NIVEL_REVISAR,
    categoria_sugerida,
    descripcion_de,
    precio_de,
    revisar_marca,
    texto_de_variantes,
)
from src.routes.tienda_vieja.repository import TiendaViejaRepository
from tests.conftest import AUTH_HEADER, como_rol, mock_login_ok

PREFIJO = "TEST-TV "


def _sql(consulta, parametros=()):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(consulta, parametros)
            return cur.fetchall() if cur.description else None


def _limpiar():
    _sql("delete from tienda_vieja_productos where nombre like %s", (PREFIJO + "%",))
    _sql("delete from productos_bot where nombre like %s", (PREFIJO + "%",))
    _sql("delete from categorias_producto where nombre like %s", (PREFIJO + "%",))


@pytest.fixture(autouse=True)
def limpio():
    _limpiar()
    yield
    _limpiar()


def _cliente():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def _cargar(nombre, variantes=None, categorias=("Ropa",), fotos=("https://vieja.example.test/a.jpg",), descripcion="Algodón"):
    TiendaViejaRepository.cargar([
        {
            "id_viejo": str(uuid.uuid4()), "nombre": PREFIJO + nombre, "descripcion": descripcion, "categorias": list(categorias),
            "variantes": variantes if variantes is not None else [{"nombre": "S", "precio": 18}, {"nombre": "M", "precio": 18}],
            "fotos": list(fotos),
        }
    ])
    return _sql("select id from tienda_vieja_productos where nombre = %s", (PREFIJO + nombre,))[0][0]


class TestMarcas:
    @pytest.mark.parametrize("nombre", [
        "iPhone 13 128gb (OpenBox)", "Airpods Pro 2", "MacBook Air M4 13 Pulgadas", "Apple Watch SE (2gen)",
        "Camiseta Nike Dri-Fit", "Adidas Samba OG", 'Air Jordan 1 Retro High OG "Dark Mocha"', "New Balance 550 (White Green)",
        "Calentador GymShark", "Creatina Optimum Nutrition", "Proteina 5Lb Gold Standard", "Camiseta Blanca Ferrari F40 (Unisex)",
        "Hoddie Porshe Negro (Unisex)", "Camiseta Negra/Blanca Mclaren F1 (Unisex)", "Camiseta Blanca Classic 2pac (Unisex)",
    ])
    def test_marcas_de_terceros_no_pasan(self, nombre):
        assert revisar_marca(nombre)[0] == NIVEL_BLOQUEADO

    @pytest.mark.parametrize("nombre", ["Airpods Pro Certificados (1.1)", "Audifonos Bluetooth Airpods (Triple AAA)", "Reloj réplica"])
    def test_las_replicas_no_pasan_y_lo_dicen(self, nombre):
        nivel, motivo = revisar_marca(nombre)
        assert nivel == NIVEL_BLOQUEADO and "réplica" in motivo

    @pytest.mark.parametrize("nombre", [
        "Mrs.Taste BBQ", "Mrs. Taste Ketchup 350Gr", "ISO 100 2 Lb", "Pre-entreno Psychotic Gold 35 Servicios",
        "Cinturon Everlast", "Creatina Dragonpharma", "King Whey 5 Lb", "BioTechUsa Protein Cream 400 Gr",
    ])
    def test_suplementos_de_marca_piden_confirmar(self, nombre):
        assert revisar_marca(nombre)[0] == NIVEL_REVISAR

    @pytest.mark.parametrize("nombre", [
        "Camiseta Negra Mona Lisa (Unisex)", "Baggy Jeans", "Shakers", "Omega 3", "Hoodie Gris Tennis (Unisex)",
        "Camiseta Bloom Verde/Negra (Estudio Palm)", "Creatina 1 kg", "Set 3 en 1",
    ])
    def test_lo_demas_pasa_sin_aviso(self, nombre):
        assert revisar_marca(nombre) == (None, None)


class TestTraduccion:
    def test_precio_es_el_mas_bajo_con_precio(self):
        assert str(precio_de([{"precio": "25.00"}, {"precio": 20}, {"precio": None}, {"precio": 0}])) == "20.00"
        assert precio_de([{"precio": None}]) is None

    def test_variantes_en_texto_con_el_precio_de_las_que_cuestan_distinto(self):
        assert texto_de_variantes([{"nombre": "S", "precio": 18}, {"nombre": "M", "precio": 18}]) == "S, M"
        assert texto_de_variantes([{"nombre": "Pequeño", "precio": 20}, {"nombre": "Grande", "precio": 25}]) == "Pequeño, Grande ($25.00)"
        assert texto_de_variantes([{"nombre": "Única", "precio": 18}]) is None
        assert len(texto_de_variantes([{"nombre": f"Talla {i}", "precio": 1} for i in range(200)], 300)) <= 300

    def test_descripcion_vacia_usa_el_nombre(self):
        assert descripcion_de("Shakers", "   ") == "Shakers"
        assert descripcion_de("Shakers", "  Para  batidos ") == "Para batidos"

    def test_categoria_por_nombre_y_la_especifica_primero(self):
        panel = [{"id": 1, "nombre": "Cocina", "activo": True}, {"id": 2, "nombre": "ropa", "activo": True},
                 {"id": 3, "nombre": "Hombre", "activo": True}, {"id": 4, "nombre": "Tecnologia", "activo": False}]
        assert categoria_sugerida(["Hombre", "Mujer", "Ropa"], panel) == 2
        assert categoria_sugerida(["Hombre"], panel) == 3
        assert categoria_sugerida(["Tecnología"], panel) is None


class TestRutas:
    @responses.activate
    def test_listar_traer_y_no_dos_veces(self):
        mock_login_ok()
        _sql("insert into categorias_producto (nombre) values (%s)", (PREFIJO + "Ropa",))
        fila = _cargar("Baggy Jeans", categorias=(PREFIJO + "Ropa", "Hombre"))
        cliente = _cliente()

        lista = cliente.get("/tienda-vieja", headers=AUTH_HEADER).get_json()
        mia = next(p for p in lista if p["id"] == fila)
        assert mia["estado"] == "pendiente" and mia["marca"] is None and mia["precio"] == "18.00" and mia["variantes"] == "S, M"

        r = cliente.post(f"/tienda-vieja/{fila}/importar", headers=AUTH_HEADER, json={})
        assert r.status_code == 201, r.get_json()
        cuerpo = r.get_json()
        assert cuerpo["sku"].startswith("PROP-") and cuerpo["fotos"] == ["https://vieja.example.test/a.jpg"]
        assert cuerpo["fila"]["estado"] == "importado" and cuerpo["fila"]["productoSku"] == cuerpo["sku"]

        producto = _sql(
            """select p.estado, p.activo, p.precio::text, p.variantes, p.stock_ultimo, p.controla_stock, p.web_publicado,
                      c.nombre, p.metodos_pago_aceptados
                 from productos_bot p left join categorias_producto c on c.id = p.categoria_id where p.sku = %s""",
            (cuerpo["sku"],),
        )[0]
        # Entra apagado: borrador, sin stock (el de la tienda vieja era de relleno) y fuera de la web.
        assert producto == ("borrador", False, "18.00", "S, M", 0, True, False, PREFIJO + "Ropa", "contraentrega, transferencia")

        otra = cliente.post(f"/tienda-vieja/{fila}/importar", headers=AUTH_HEADER, json={})
        assert otra.status_code == 409
        assert _sql("select count(*) from productos_bot where nombre = %s", (PREFIJO + "Baggy Jeans",))[0][0] == 1

    @responses.activate
    def test_una_marca_no_se_trae(self):
        mock_login_ok()
        fila = _cargar("Camiseta Nike Dri-Fit")
        r = _cliente().post(f"/tienda-vieja/{fila}/importar", headers=AUTH_HEADER, json={"confirmoOriginal": True})
        assert r.status_code == 422 and "Nike" in r.get_json()["error"]
        assert _sql("select estado from tienda_vieja_productos where id = %s", (fila,))[0][0] == "pendiente"

    @responses.activate
    def test_un_suplemento_de_marca_pide_confirmar(self):
        mock_login_ok()
        fila = _cargar("Mrs.Taste BBQ")
        cliente = _cliente()
        assert cliente.post(f"/tienda-vieja/{fila}/importar", headers=AUTH_HEADER, json={}).status_code == 422
        assert cliente.post(f"/tienda-vieja/{fila}/importar", headers=AUTH_HEADER, json={"confirmoOriginal": True}).status_code == 201

    @responses.activate
    def test_sin_precio_no_se_trae_y_queda_pendiente(self):
        mock_login_ok()
        fila = _cargar("Sin precio", variantes=[{"nombre": "Única", "precio": None}])
        r = _cliente().post(f"/tienda-vieja/{fila}/importar", headers=AUTH_HEADER, json={})
        assert r.status_code == 422
        assert _sql("select estado from tienda_vieja_productos where id = %s", (fila,))[0][0] == "pendiente"

    @responses.activate
    def test_descartar_y_recuperar(self):
        mock_login_ok()
        fila = _cargar("Shakers")
        cliente = _cliente()
        assert cliente.post(f"/tienda-vieja/{fila}/descartar", headers=AUTH_HEADER).get_json()["estado"] == "descartado"
        assert cliente.post(f"/tienda-vieja/{fila}/importar", headers=AUTH_HEADER, json={}).status_code == 409
        assert cliente.post(f"/tienda-vieja/{fila}/descartar", headers=AUTH_HEADER).status_code == 409
        assert cliente.post(f"/tienda-vieja/{fila}/recuperar", headers=AUTH_HEADER).get_json()["estado"] == "pendiente"
        assert cliente.post("/tienda-vieja/999999999/descartar", headers=AUTH_HEADER).status_code == 404

    @responses.activate
    def test_si_se_borra_el_producto_la_fila_sigue_traida_sin_enlace(self):
        mock_login_ok()
        fila = _cargar("Omega 3")
        sku = _cliente().post(f"/tienda-vieja/{fila}/importar", headers=AUTH_HEADER, json={}).get_json()["sku"]
        _sql("delete from productos_bot where sku = %s", (sku,))
        assert _sql("select estado, producto_sku from tienda_vieja_productos where id = %s", (fila,))[0] == ("importado", None)

    def test_cargar_dos_veces_no_duplica(self):
        producto = {"id_viejo": str(uuid.uuid4()), "nombre": PREFIJO + "Uno", "variantes": [], "fotos": []}
        assert TiendaViejaRepository.cargar([producto]) == 1
        assert TiendaViejaRepository.cargar([producto]) == 0

    @pytest.mark.parametrize("rol", ["asesor", "lectura"])
    @responses.activate
    def test_solo_el_dueno_trae_productos(self, monkeypatch, rol):
        mock_login_ok()
        como_rol(monkeypatch, rol)
        fila = _cargar("Rodilleras Deportivas")
        cliente = _cliente()
        assert cliente.post(f"/tienda-vieja/{fila}/importar", headers=AUTH_HEADER, json={}).status_code == 403
        assert cliente.post(f"/tienda-vieja/{fila}/descartar", headers=AUTH_HEADER).status_code == 403
