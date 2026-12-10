"""
«Seguir mi pedido» (fase F3): el enlace privado azoshopec.com/seguimiento/<código>.

Lo que se protege:
- que el enlace NUNCA muestre la dirección, el teléfono, la cédula, los costos ni el detalle libre de las novedades;
- que el estado se diga con nuestros textos según el número de estado de Rocketfy, y que la venta vaya por el envío MENOS
  avanzado (no «entregado» hasta que llegó todo);
- que un código inventado, mal escrito o vencido responda lo mismo (404) y que la respuesta no se guarde en cachés compartidas;
- que el panel solo ofrezca el enlace cuando la tienda tiene su dirección (`TIENDA_WEB_URL`).
"""
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from src.app import create_app
from src.config.database import get_connection
from src.integrations.tienda_web import enlace_de_seguimiento
from src.routes.pedidos.repository import PedidoRepository
from src.routes.publico import seguimiento as s
from src.routes.publico.servicio import MemoriaPublica, PedidoNoEncontrado, PublicoServicio, memoria_seguimiento
from src.routes.webhooks.repository import WebhookRepository
from src.routes.whatsapp.repository import ConversacionRepository, LeadRepository
from tests.helpers_db import borrar_conversaciones_de_prueba

AHORA = datetime(2026, 12, 10, 17, 0, tzinfo=timezone.utc)


def _t(horas: float) -> datetime:
    return AHORA - timedelta(hours=horas)


def _ev(status_id, horas, guia=None, url=None, transportadora=None):
    return {"status_id": status_id, "event_date": _t(horas), "recibido_en": _t(horas), "tracking_code": guia,
            "tracking_url": url, "shipping_company": transportadora}


def _venta(**extra):
    base = {"estado": "despachada", "metodo_pago": "contraentrega", "cliente_nombre": "ana maría PÉREZ", "canton": "Quito",
            "provincia": "Pichincha", "total": Decimal("25.00"), "cerrada_en": _t(72), "proveedor_cierre": "rocketfy",
            "entregada_en": None, "cancelada_en": None, "gestionada_en": None, "cobrada_en": None}
    base.update(extra)
    return base


LINEAS = [{"producto_sku": "SET-3", "producto_nombre": "Set 3 en 1", "variante": "Rojo", "cantidad": 2}]


# ---------------------------------------------------------------------------
# Lógica pura
# ---------------------------------------------------------------------------
class TestUnEnvio:
    def test_en_camino_con_guia_transportadora_y_fechas(self):
        envio = s.armar_envio(
            {"id_rocketfy": 1, "status_id_rocketfy": 6},
            [_ev(2, 60), _ev(5, 40, "186328225", "https://servientrega.com.ec/rastreo/186328225", "Servientrega"), _ev(6, 10)],
        )
        assert envio["etapa"] == s.EN_CAMINO and envio["aviso"] is None and envio["titulo"] == "En camino"
        assert envio["guia"] == "186328225" and envio["transportadora"] == "Servientrega"
        assert envio["url_rastreo"] == "https://servientrega.com.ec/rastreo/186328225"
        assert envio["fechas"][s.PREPARANDO] == _t(60) and envio["fechas"][s.EN_CAMINO] == _t(40)

    def test_novedad_es_un_aviso_y_no_retrocede_la_etapa(self):
        envio = s.armar_envio({"id_rocketfy": 1, "status_id_rocketfy": 7}, [_ev(5, 40), _ev(6, 20), _ev(7, 5)])
        assert envio["etapa"] == s.EN_CAMINO and envio["aviso"] == s.NOVEDAD
        assert envio["titulo"] == "Hubo una novedad con la entrega"

    def test_los_estados_pueden_ir_y_volver_y_al_final_entregado(self):
        envio = s.armar_envio({"id_rocketfy": 1, "status_id_rocketfy": 8}, [_ev(7, 30), _ev(6, 20), _ev(7, 10), _ev(8, 1)])
        assert envio["etapa"] == s.ENTREGADO and envio["aviso"] is None

    def test_en_agencia(self):
        envio = s.armar_envio({"id_rocketfy": 1, "status_id_rocketfy": 23}, [_ev(5, 40), _ev(23, 2)])
        assert envio["etapa"] == s.EN_AGENCIA and envio["titulo"] == "Listo para retirar en la agencia"

    def test_duplicado_no_es_un_envio(self):
        assert s.armar_envio({"id_rocketfy": 1, "status_id_rocketfy": 15}, []) is None

    def test_enlace_de_rastreo_que_no_es_https_no_sale(self):
        envio = s.armar_envio({"id_rocketfy": 1, "status_id_rocketfy": 5}, [_ev(5, 1, "1", "javascript:alert(1)")])
        assert envio["guia"] == "1" and envio["url_rastreo"] is None

    def test_sin_avisos_usa_el_estado_guardado(self):
        envio = s.armar_envio({"id_rocketfy": 1, "status_id_rocketfy": 4}, [])
        assert envio["etapa"] == s.PREPARANDO and envio["guia"] is None


class TestLaVenta:
    def test_lista_blanca_de_campos(self):
        datos = s.armar_seguimiento(
            _venta(direccion="Av. Amazonas 123", telefono="0999999999", cedula="1712345678"), LINEAS,
            [{"id_rocketfy": 1, "status_id_rocketfy": 6}], {1: [_ev(6, 3, "G1")]},
        )
        assert set(datos) == {
            "etapa", "aviso", "titulo", "detalle", "pasos", "nombre", "fecha_compra", "canton", "provincia", "productos",
            "total", "metodo_pago", "pagar_al_recibir", "envios",
        }
        texto = json.dumps(datos, default=str)
        for prohibido in ("Amazonas", "0999999999", "1712345678", "PÉREZ", "Pérez"):
            assert prohibido not in texto
        assert datos["nombre"] == "Ana"
        assert datos["productos"] == [{"nombre": "Set 3 en 1", "variante": "Rojo", "cantidad": 2}]
        assert datos["pagar_al_recibir"] == "25.00" and datos["total"] == "25.00"

    def test_pasos_hasta_donde_llego(self):
        datos = s.armar_seguimiento(_venta(), LINEAS, [{"id_rocketfy": 1, "status_id_rocketfy": 5}], {1: [_ev(2, 50), _ev(5, 20)]})
        assert [(p["clave"], p["hecho"]) for p in datos["pasos"]] == [
            ("recibido", True), ("preparando", True), ("en_camino", True), ("entregado", False),
        ]
        assert datos["pasos"][0]["fecha"] == _t(72).isoformat() and datos["pasos"][3]["fecha"] is None
        assert datos["titulo"] == "Tu pedido va en camino"

    def test_dos_paquetes_va_por_el_menos_avanzado(self):
        datos = s.armar_seguimiento(
            _venta(), LINEAS,
            [{"id_rocketfy": 1, "status_id_rocketfy": 8}, {"id_rocketfy": 2, "status_id_rocketfy": 5}],
            {1: [_ev(8, 2, "G1")], 2: [_ev(5, 5, "G2")]},
        )
        assert datos["etapa"] == s.EN_CAMINO
        assert [(e["numero"], e["etapa"], e["guia"]) for e in datos["envios"]] == [(1, "entregado", "G1"), (2, "en_camino", "G2")]
        assert datos["pagar_al_recibir"] == "25.00"

    def test_el_gracias_lleva_el_nombre_del_negocio(self):
        """Fase F4: el nombre ya no está escrito en el código."""
        args = (_venta(entregada_en=_t(1)), LINEAS, [{"id_rocketfy": 1, "status_id_rocketfy": 8}], {1: [_ev(8, 1)]})
        assert s.armar_seguimiento(*args, nombre_negocio="Casa Linda")["detalle"] == "¡Gracias por comprar en Casa Linda!"
        assert s.armar_seguimiento(*args)["detalle"] == "¡Gracias por comprar en nuestra tienda!"

    def test_entregada_cuando_llegaron_todos(self):
        datos = s.armar_seguimiento(
            _venta(entregada_en=_t(1)), LINEAS, [{"id_rocketfy": 1, "status_id_rocketfy": 8}], {1: [_ev(8, 1)]}
        )
        assert datos["etapa"] == s.ENTREGADO and datos["pagar_al_recibir"] is None
        assert datos["pasos"][-1] == {"clave": "entregado", "titulo": "Entregado", "hecho": True, "fecha": _t(1).isoformat()}

    def test_paso_de_agencia_solo_si_paso_por_agencia(self):
        con = s.armar_seguimiento(_venta(), LINEAS, [{"id_rocketfy": 1, "status_id_rocketfy": 23}], {1: [_ev(23, 1)]})
        sin = s.armar_seguimiento(_venta(), LINEAS, [{"id_rocketfy": 1, "status_id_rocketfy": 6}], {1: [_ev(6, 1)]})
        assert "en_agencia" in [p["clave"] for p in con["pasos"]] and con["titulo"] == "Tu pedido llegó a la agencia"
        assert "en_agencia" not in [p["clave"] for p in sin["pasos"]]

    def test_cancelada(self):
        datos = s.armar_seguimiento(_venta(estado="cancelada"), LINEAS, [], {})
        assert datos["aviso"] == s.CANCELADO and datos["titulo"] == "Pedido cancelado" and datos["pagar_al_recibir"] is None

    def test_todos_los_pedidos_rechazados_es_cancelado(self):
        datos = s.armar_seguimiento(_venta(), LINEAS, [{"id_rocketfy": 1, "status_id_rocketfy": 3}], {1: [_ev(3, 1)]})
        assert datos["aviso"] == s.CANCELADO

    def test_devuelto(self):
        datos = s.armar_seguimiento(_venta(), LINEAS, [{"id_rocketfy": 1, "status_id_rocketfy": 9}], {1: [_ev(6, 30), _ev(9, 1)]})
        assert datos["aviso"] == s.DEVUELTO and datos["pagar_al_recibir"] is None

    def test_sin_pedido_todavia_es_recibido(self):
        datos = s.armar_seguimiento(_venta(), LINEAS, [], {})
        assert datos["etapa"] == s.RECIBIDO and datos["envios"] == []

    def test_producto_propio_se_coordina_por_whatsapp(self):
        venta = _venta(proveedor_cierre="manual", estado="gestionada", gestionada_en=_t(5))
        datos = s.armar_seguimiento(venta, LINEAS, [{"id_rocketfy": 1, "status_id_rocketfy": 8}], {})
        assert datos["etapa"] == s.PREPARANDO and datos["envios"] == []
        assert [p["clave"] for p in datos["pasos"]] == ["recibido", "preparando", "entregado"]
        assert datos["pasos"][1]["titulo"] == "Coordinando la entrega"
        cobrada = s.armar_seguimiento({**venta, "cobrada_en": _t(1)}, LINEAS, [], {})
        assert cobrada["etapa"] == s.ENTREGADO

    def test_la_linea_interna_del_pedido_adicional_no_se_muestra(self):
        lineas = LINEAS + [{"producto_sku": "ROCKETFY-990001", "producto_nombre": "Pedido adicional de Rocketfy #990001", "cantidad": 1}]
        datos = s.armar_seguimiento(_venta(), lineas, [], {})
        assert datos["productos"][-1] == {"nombre": "Otros productos de tu compra", "variante": None, "cantidad": None}
        assert "990001" not in json.dumps(datos)

    @pytest.mark.parametrize(
        "venta, vence",
        [
            ({"cerrada_en": AHORA - timedelta(days=10)}, False),
            ({"cerrada_en": AHORA - timedelta(days=200)}, True),
            ({"cerrada_en": AHORA - timedelta(days=80), "entregada_en": AHORA - timedelta(days=61)}, True),
            ({"cerrada_en": AHORA - timedelta(days=80), "cancelada_en": AHORA - timedelta(days=10)}, False),
        ],
    )
    def test_vencimiento(self, venta, vence):
        assert s.vencido(venta, AHORA) is vence

    def test_nombre_de_pila(self):
        assert s.nombre_de_pila("  JOSÉ luis ") == "José" and s.nombre_de_pila(None) is None and s.nombre_de_pila("") is None


class TestEnlaceDelPanel:
    def test_sin_la_variable_no_hay_enlace(self, monkeypatch):
        monkeypatch.delenv("TIENDA_WEB_URL", raising=False)
        assert enlace_de_seguimiento("a" * 24) is None

    def test_con_la_variable(self, monkeypatch):
        monkeypatch.setenv("TIENDA_WEB_URL", "https://azoshopec.com/")
        assert enlace_de_seguimiento("ab12" * 6) == "https://azoshopec.com/seguimiento/" + "ab12" * 6
        assert enlace_de_seguimiento(None) is None and enlace_de_seguimiento("../x") is None

    def test_solo_https(self, monkeypatch):
        monkeypatch.setenv("TIENDA_WEB_URL", "http://azoshopec.com")
        assert enlace_de_seguimiento("a" * 24) is None


class TestServicio:
    def test_codigo_con_forma_invalida_no_llega_a_la_base(self):
        class RepoQueExplota:
            def venta_por_codigo(self, codigo):
                raise AssertionError("no debía consultar")

        servicio = PublicoServicio(repo=RepoQueExplota(), memoria_de_seguimiento=MemoriaPublica())
        for codigo in ("", "corto", "../../etc", "a" * 41, "con espacio aaaaaaaaaaaa"):
            with pytest.raises(PedidoNoEncontrado):
                servicio.seguimiento(codigo)

    def test_vencido_responde_igual_que_inexistente(self):
        class Repo:
            def venta_por_codigo(self, codigo):
                return {"venta": _venta(cerrada_en=AHORA - timedelta(days=400)), "lineas": [], "pedidos": [], "eventos": {}}

        servicio = PublicoServicio(repo=Repo(), memoria_de_seguimiento=MemoriaPublica(), reloj=lambda: AHORA)
        with pytest.raises(PedidoNoEncontrado):
            servicio.seguimiento("a" * 24)


# ---------------------------------------------------------------------------
# De punta a punta contra la base de pruebas
# ---------------------------------------------------------------------------
TELEFONO = "593900044044"
ID_ROCKETFY = 990000440441


def _sql(consulta, *parametros):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(consulta, parametros)
            return cur.fetchall() if cur.description else None


def _limpiar():
    _sql("delete from webhook_events where id_rocketfy = %s", ID_ROCKETFY)
    _sql("delete from pedidos where id_rocketfy = %s", ID_ROCKETFY)
    borrar_conversaciones_de_prueba(TELEFONO)


@pytest.fixture
def venta_en_base():
    _limpiar()
    memoria_seguimiento.reiniciar()
    conversacion = ConversacionRepository.crear(id_externo=TELEFONO)
    lead = LeadRepository.obtener_o_crear(conversacion["id"], conversacion["contacto_id"], telefono=TELEFONO)
    PedidoRepository.insertar_externo(1700000044001, ID_ROCKETFY, "confirmado", 2, {"total": "25.00"})
    LeadRepository.actualizar_despacho(lead["id"], id_pedido_local=1700000044001, id_pedido_rocketfy=ID_ROCKETFY)
    proveedor = _sql("select id from proveedores where cierre = 'rocketfy' order by id limit 1")[0][0]
    venta_id, codigo = _sql(
        """
        insert into ventas (lead_id, conversacion_id, contacto_id, proveedor_id, estado, metodo_pago, cliente_nombre, telefono,
                            direccion, canton, provincia, subtotal, total, costo_productos, costo_envio_negocio,
                            id_pedido_local, id_pedido_rocketfy)
        values (%s, %s, %s, %s, 'despachada', 'contraentrega', 'Ana Prueba Torres', %s, 'Av. Amazonas N24-55', 'Quito',
                'Pichincha', 25.00, 25.00, 9.00, 5.00, 1700000044001, %s) returning id, codigo_seguimiento
        """,
        lead["id"], conversacion["id"], conversacion["contacto_id"], proveedor, TELEFONO, ID_ROCKETFY,
    )[0]
    _sql(
        "insert into ventas_lineas (venta_id, producto_sku, producto_nombre, cantidad, precio_unitario, costo_unitario) "
        "values (%s, 'TESTSEG-1', 'Set 3 en 1', 1, 25.00, 9.00)",
        venta_id,
    )
    fecha = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
    payload = {"order_id": ID_ROCKETFY, "status_id": 6, "status_name": "En ruta", "event_date": fecha,
               "details": "Cliente Ana, Av. Amazonas N24-55, llamar al 0999", "tracking_code": "186328225",
               "tracking_url": "https://servientrega.com.ec/rastreo/186328225", "shipping_company": "Servientrega"}
    WebhookRepository.guardar_evento(ID_ROCKETFY, 6, fecha, None, payload)
    WebhookRepository.actualizar_estado_pedido(ID_ROCKETFY, 6)
    yield {"venta_id": venta_id, "codigo": codigo, "lead_id": lead["id"]}
    _limpiar()
    memoria_seguimiento.reiniciar()


def _client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


class TestDePuntaAPunta:
    def test_cada_venta_tiene_un_codigo_unico_al_azar(self, venta_en_base):
        codigo = venta_en_base["codigo"]
        assert len(codigo) == 24 and codigo.isalnum() and codigo == codigo.lower()
        assert _sql("select count(*) from ventas where codigo_seguimiento = %s", codigo)[0][0] == 1

    def test_sin_login_y_sin_datos_privados(self, venta_en_base):
        r = _client().get(f"/publico/seguimiento/{venta_en_base['codigo']}")
        assert r.status_code == 200
        assert r.headers["Cache-Control"] == "private, no-store" and r.headers["X-Robots-Tag"] == "noindex"
        datos = r.get_json()
        assert datos["etapa"] == "en_camino" and datos["nombre"] == "Ana" and datos["canton"] == "Quito"
        assert datos["envios"][0]["guia"] == "186328225" and datos["envios"][0]["transportadora"] == "Servientrega"
        assert datos["envios"][0]["urlRastreo"].startswith("https://servientrega")
        assert datos["pagarAlRecibir"] == "25.00" and datos["metodoPago"] == "contraentrega"
        assert datos["productos"] == [{"nombre": "Set 3 en 1", "variante": None, "cantidad": 1}]
        texto = r.get_data(as_text=True)
        for prohibido in ("Amazonas", TELEFONO, "0999", "Torres", "Prueba", "9.00", "TESTSEG", "1700000044001", str(ID_ROCKETFY)):
            assert prohibido not in texto

    def test_mayusculas_en_el_codigo_tambien_sirven(self, venta_en_base):
        assert _client().get(f"/publico/seguimiento/{venta_en_base['codigo'].upper()}").status_code == 200

    def test_codigo_inexistente_o_mal_escrito_es_404(self, venta_en_base):
        cliente = _client()
        for codigo in ("0" * 24, "nada", "a" * 60):
            r = cliente.get(f"/publico/seguimiento/{codigo}")
            assert r.status_code == 404 and r.headers["Cache-Control"] == "no-store"
            assert r.get_json() == {"error": "No encontramos ese pedido o el enlace ya venció."}

    def test_venta_vieja_entregada_vence(self, venta_en_base):
        _sql(
            "update ventas set cerrada_en = now() - interval '100 days', entregada_en = now() - interval '61 days' where id = %s",
            venta_en_base["venta_id"],
        )
        assert _client().get(f"/publico/seguimiento/{venta_en_base['codigo']}").status_code == 404

    def test_el_detalle_del_pedido_en_el_panel_trae_el_enlace(self, venta_en_base, monkeypatch):
        from src.routes.pedidos.services import PedidoService

        servicio = PedidoService.__new__(PedidoService)
        servicio._repo = PedidoRepository()
        monkeypatch.delenv("TIENDA_WEB_URL", raising=False)
        assert servicio.obtener_detalle(1700000044001).enlace_seguimiento is None
        monkeypatch.setenv("TIENDA_WEB_URL", "https://azoshopec.com")
        assert servicio.obtener_detalle(1700000044001).enlace_seguimiento == (
            f"https://azoshopec.com/seguimiento/{venta_en_base['codigo']}"
        )
