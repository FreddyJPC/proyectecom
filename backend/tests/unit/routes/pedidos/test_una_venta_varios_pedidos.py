"""
Contra la base de pruebas (migración 041, entrada 0.0.181): una venta con VARIOS pedidos de Rocketfy (caso de Ivan: el set 3 en
1 y las tablas de picar eran de proveedores distintos y Rocketfy los separó en dos pedidos con dos guías).

Lo que se protege:
- los dos pedidos quedan unidos a la MISMA venta y su total se suma (lo cobrado cuadra con lo que Rocketfy recauda);
- la venta pasa a «entregada» solo cuando TODOS sus pedidos lo están;
- el aviso «ya está en la agencia» se reserva una sola vez por pedido aunque Rocketfy repita el aviso;
- el recorrido del paquete (los avisos del webhook) se lee completo, con la guía.
"""
from decimal import Decimal

import pytest
import responses

from src.config.database import get_connection
from src.routes.pedidos.repository import PedidoRepository
from src.routes.ventas.repository import VentasRepository
from src.routes.webhooks.repository import WebhookRepository
from src.routes.whatsapp.repository import ConversacionRepository, LeadRepository
from tests.helpers_db import borrar_conversaciones_de_prueba

TELEFONO = "593900041041"
SET, TABLAS = 990000414382, 990000414392


def _sql(consulta, *parametros):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(consulta, parametros)
            return cur.fetchall() if cur.description else None


def _limpiar():
    _sql("delete from webhook_events where id_rocketfy = any(%s)", [SET, TABLAS])
    _sql("delete from pedidos where id_rocketfy = any(%s)", [SET, TABLAS])
    borrar_conversaciones_de_prueba(TELEFONO)


@pytest.fixture(autouse=True)
def limpio():
    _limpiar()
    yield
    _limpiar()


def _venta_con_primer_pedido():
    conversacion = ConversacionRepository.crear(id_externo=TELEFONO)
    lead = LeadRepository.obtener_o_crear(conversacion["id"], conversacion["contacto_id"], telefono=TELEFONO)
    LeadRepository.actualizar_datos_cliente(lead["id"], "Ana Prueba Torres", "Av. Amazonas", "Quito", "Pichincha")
    PedidoRepository.insertar_externo(1700000041001, SET, "confirmado", 2, {"total": "25.00"})
    LeadRepository.actualizar_despacho(lead["id"], id_pedido_local=1700000041001, id_pedido_rocketfy=SET)
    proveedor = _sql("select id from proveedores order by id limit 1")[0][0]
    venta = _sql(
        """
        insert into ventas (lead_id, conversacion_id, contacto_id, proveedor_id, estado, subtotal, total, costo_productos,
                            costo_envio_negocio, id_pedido_local, id_pedido_rocketfy)
        values (%s, %s, %s, %s, 'despachada', 25.00, 25.00, 9.00, 5.00, 1700000041001, %s) returning id
        """,
        lead["id"], conversacion["id"], conversacion["contacto_id"], proveedor, SET,
    )[0][0]
    return lead["id"], conversacion, venta


def _aviso(id_rocketfy, status_id, fecha, **extra):
    import json

    payload = {"order_id": id_rocketfy, "status_id": status_id, "status_name": f"Estado {status_id}", "event_date": fecha,
               "details": f"detalle {status_id}", "tracking_code": "186328225", "tracking_url": "https://rastreo/186328225"}
    payload.update(extra)
    WebhookRepository.guardar_evento(id_rocketfy, status_id, fecha, None, payload)
    WebhookRepository.actualizar_estado_pedido(id_rocketfy, status_id)


class TestUnaVentaVariosPedidos:
    def test_despachar_une_el_pedido_principal_a_su_venta(self):
        lead_id, _, _ = _venta_con_primer_pedido()
        assert [p["id_rocketfy"] for p in PedidoRepository.de_la_venta(lead_id)] == [SET]

    def test_el_segundo_pedido_suma_su_total_y_el_costo_queda_sin_dato(self):
        lead_id, _, venta_id = _venta_con_primer_pedido()
        PedidoRepository.insertar_externo(1700000041002, TABLAS, "confirmado", 2, {"total": "37.50"}, lead_id)
        assert VentasRepository.agregar_pedido_adicional(lead_id, TABLAS, Decimal("37.50"))

        total, subtotal, costo = _sql("select total, subtotal, costo_productos from ventas where id = %s", venta_id)[0]
        assert total == Decimal("62.50") and subtotal == Decimal("62.50") and costo is None
        linea = _sql("select producto_nombre, precio_unitario from ventas_lineas where venta_id = %s", venta_id)
        assert linea == [(f"Pedido adicional de Rocketfy #{TABLAS}", Decimal("37.50"))]
        assert [p["id_rocketfy"] for p in PedidoRepository.de_la_venta(lead_id)] == [SET, TABLAS]

    def test_sin_venta_no_se_suma_nada(self):
        assert not VentasRepository.agregar_pedido_adicional(999999999, TABLAS, Decimal("1.00"))

    def test_la_venta_queda_entregada_solo_cuando_todos_sus_pedidos_lo_estan(self):
        lead_id, _, venta_id = _venta_con_primer_pedido()
        PedidoRepository.insertar_externo(1700000041002, TABLAS, "confirmado", 23, {"total": "37.50"}, lead_id)

        _aviso(SET, 8, "2026-11-27T17:00:00Z")
        assert not VentasRepository.marcar_entregada_si_corresponde(SET)  # las tablas siguen en la agencia
        assert _sql("select entregada_en from ventas where id = %s", venta_id)[0][0] is None

        _aviso(TABLAS, 8, "2026-11-27T18:00:00Z")
        assert VentasRepository.marcar_entregada_si_corresponde(TABLAS)
        assert _sql("select entregada_en from ventas where id = %s", venta_id)[0][0] is not None
        assert not VentasRepository.marcar_entregada_si_corresponde(TABLAS)  # una sola vez

    def test_un_pedido_rechazado_no_impide_que_la_venta_quede_entregada(self):
        lead_id, _, venta_id = _venta_con_primer_pedido()
        PedidoRepository.insertar_externo(1700000041002, TABLAS, "confirmado", 3, {"total": "37.50"}, lead_id)
        _aviso(SET, 8, "2026-11-27T17:00:00Z")
        assert VentasRepository.marcar_entregada_si_corresponde(SET)


class TestAvisoEnAgenciaUnaSolaVez:
    def test_la_reserva_es_de_un_solo_uso_y_trae_al_cliente(self):
        lead_id, conversacion, _ = _venta_con_primer_pedido()
        primera = WebhookRepository.reservar_aviso_agencia(SET)
        assert primera["lead_id"] == lead_id and primera["conversacion_id"] == conversacion["id"]
        assert primera["id_externo"] == TELEFONO and primera["nombre_cliente"] == "Ana Prueba Torres"
        assert primera["canton"] == "Quito" and primera["no_contactar"] is False
        assert WebhookRepository.reservar_aviso_agencia(SET) is None  # Rocketfy repite el aviso: no hay segundo mensaje

        WebhookRepository.marcar_aviso_agencia(primera["id_local"], "enviado", "guía 186328225")
        datos = PedidoRepository.datos_del_aviso(primera["id_local"])
        assert datos["aviso_agencia_estado"] == "enviado" and datos["aviso_agencia_detalle"] == "guía 186328225"

    def test_un_pedido_que_no_es_nuestro_no_se_reserva(self):
        assert WebhookRepository.reservar_aviso_agencia(TABLAS) is None

    def test_el_aviso_queda_escrito_en_el_chat(self):
        _, conversacion, _ = _venta_con_primer_pedido()
        WebhookRepository.anotar_aviso_en_conversacion(conversacion["id"], "Hola Ana, tu pedido…", "wamid.x")
        assert _sql("select rol, contenido from mensajes where conversacion_id = %s", conversacion["id"]) == [
            ("bot", "Hola Ana, tu pedido…")
        ]


class TestRecorridoDelPaquete:
    def test_el_historial_trae_todos_los_avisos_del_mas_nuevo_al_mas_viejo(self):
        _venta_con_primer_pedido()
        _aviso(SET, 2, "2026-11-23T14:17:10Z", tracking_code=None, tracking_url=None)
        _aviso(SET, 5, "2026-11-24T22:24:04Z")
        _aviso(SET, 23, "2026-11-25T21:25:16Z")
        historial = PedidoRepository.historial(SET)
        assert [h["status_id"] for h in historial] == [23, 5, 2]
        assert historial[0]["payload"]["tracking_code"] == "186328225"


class TestLogisticaRealYEstimada:
    """Entrada 0.0.183: la venta cuenta un despacho por cada pedido; lo que Rocketfy cobró de verdad, si el dueño lo anota, manda."""

    def test_dos_pedidos_dos_despachos_y_los_reales_mandan(self):
        lead_id, _, venta_id = _venta_con_primer_pedido()  # costo_envio_negocio de la foto: 5,00
        PedidoRepository.insertar_externo(1700000041002, TABLAS, "confirmado", 2, {"total": "37.50"}, lead_id)

        assert VentasRepository.recalcular_logistica(lead_id, Decimal("10.63"))
        assert _sql("select costo_envio_negocio from ventas where id = %s", venta_id)[0][0] == Decimal("21.26")

        PedidoRepository.guardar_logistica_real(1700000041001, Decimal("10.69"))
        PedidoRepository.guardar_logistica_real(1700000041002, Decimal("9.64"))
        VentasRepository.recalcular_logistica(lead_id, Decimal("10.63"))
        assert _sql("select costo_envio_negocio from ventas where id = %s", venta_id)[0][0] == Decimal("20.33")

    def test_un_solo_pedido_sin_dato_real_respeta_la_foto(self):
        lead_id, _, venta_id = _venta_con_primer_pedido()
        assert not VentasRepository.recalcular_logistica(lead_id, Decimal("10.63"))
        assert _sql("select costo_envio_negocio from ventas where id = %s", venta_id)[0][0] == Decimal("5.00")

    def test_un_solo_pedido_con_dato_real_lo_usa(self):
        lead_id, _, venta_id = _venta_con_primer_pedido()
        PedidoRepository.guardar_logistica_real(1700000041001, Decimal("9.25"))
        VentasRepository.recalcular_logistica(lead_id, Decimal("10.63"))
        assert _sql("select costo_envio_negocio from ventas where id = %s", venta_id)[0][0] == Decimal("9.25")

    @responses.activate
    def test_endpoint_guarda_valida_y_muestra(self):
        from src.app import create_app
        from tests.conftest import AUTH_HEADER, mock_login_ok

        _, _, venta_id = _venta_con_primer_pedido()
        app = create_app()
        app.config["TESTING"] = True
        mock_login_ok()
        cliente = app.test_client()
        malo = cliente.put("/pedidos/1700000041001/logistica-real", json={"costoLogisticoReal": "-1"}, headers=AUTH_HEADER)
        assert malo.status_code == 422
        ok = cliente.put("/pedidos/1700000041001/logistica-real", json={"costoLogisticoReal": "10.69"}, headers=AUTH_HEADER)
        assert ok.status_code == 200 and ok.get_json()["costoLogisticoReal"] == "10.69"
        assert ok.get_json()["costoLogisticoEstimado"] is not None
        assert _sql("select costo_envio_negocio from ventas where id = %s", venta_id)[0][0] == Decimal("10.69")
        borrar = cliente.put("/pedidos/1700000041001/logistica-real", json={"costoLogisticoReal": None}, headers=AUTH_HEADER)
        assert borrar.status_code == 200 and borrar.get_json()["costoLogisticoReal"] is None
        assert cliente.put("/pedidos/1/logistica-real", json={"costoLogisticoReal": "1"}, headers=AUTH_HEADER).status_code == 404
