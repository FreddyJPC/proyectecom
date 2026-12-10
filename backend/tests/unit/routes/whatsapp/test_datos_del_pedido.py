"""
Lo aprendido en la primera prueba con anuncios (docs/ANALISIS_PRUEBA_SET3EN1_2026-11-21.md) y decidido por Freddy el 2026-11-29
(entrada 0.0.179):

- Modo de entrega «Solo agencia» (parámetro `entrega.modo`): cuando se sabe la ciudad, Victoria pregunta a qué agencia de
  Servientrega se envía; si el cliente insiste en su casa, pasa al asesor (tipo pide_domicilio).
- Un solo mensaje FIJO con todos los datos del pedido (`pedir_datos_pedido`), escrito por el dueño en Parámetros.
- Datos nuevos: cédula (obligatoria), celular de contacto (obligatorio, «mismo» = el de WhatsApp) y correo (opcional).
- «Ciudad» en vez de «cantón».
"""
import json
from pathlib import Path

import pytest
import responses

from src.catalogs.ecuador_locations import get_catalog
from src.config.parametros import parametros
from src.routes.whatsapp.confirmacion import datos_que_faltan
from src.routes.whatsapp.conversation_service import VictoriaConversationService
from src.routes.whatsapp.datos_cliente import revisar_cedula, revisar_celular, revisar_correo
from tests.unit.routes.whatsapp.test_entrega_agencia import LeadsConEntrega, _herramientas, _usar
from tests.unit.routes.whatsapp.test_tools import BASE_URL, LEAD_COMPLETO_CONTRAENTREGA

PROMPT = (Path(__file__).parents[4] / "src/routes/whatsapp/victoria_system_prompt.txt").read_text(encoding="utf-8")


@pytest.fixture
def modo(monkeypatch):
    """Fija el modo de entrega (y cualquier otro parámetro) para la prueba: `modo["entrega.modo"] = "solo_domicilio"`."""
    valores = {"entrega.modo": "solo_agencia"}
    real = parametros.valor
    monkeypatch.setattr(parametros, "valor", lambda clave: valores[clave] if clave in valores else real(clave))
    return valores


def _con_catalogo_real(leads):
    """Herramientas con el catálogo de ciudades de Rocketfy de verdad (el de las otras pruebas es un simulado)."""
    h = _herramientas(leads)
    h._catalogo_fijo = get_catalog()
    return h


class TestRevisarLosDatos:
    def test_cedula_valida_con_espacios_o_como_ruc(self):
        assert revisar_cedula(" 171003406-5 ") == ("1710034065", "")
        assert revisar_cedula("1710034065001") == ("1710034065", "")

    @pytest.mark.parametrize("mala", ["171003406", "1710034066", "9910034065", "abc"])
    def test_cedula_que_no_cuadra_no_se_guarda(self, mala):
        cedula, problema = revisar_cedula(mala)
        assert cedula is None and problema

    @pytest.mark.parametrize("escrito", ["+593 99 111 2233", "593991112233", "0991112233", "991112233", "099-111-2233"])
    def test_celular_en_cualquier_formato_queda_como_lo_escribe_un_ecuatoriano(self, escrito):
        assert revisar_celular(escrito) == ("0991112233", "")

    def test_celular_invalido(self):
        assert revisar_celular("12345")[0] is None and revisar_celular("0221234567")[0] is None

    def test_correo(self):
        assert revisar_correo(" Ana@Correo.COM ") == ("ana@correo.com", "")
        correo, problema = revisar_correo("ana@correo")
        assert correo is None and "opcional" in problema


class TestGuardarDatos:
    def test_la_ciudad_se_guarda_con_su_provincia(self, modo):
        leads = LeadsConEntrega({1: {"producto_sku": "DEMO-1"}})
        _usar(_con_catalogo_real(leads), "guardar_datos_cliente", ciudad="guayaquil")
        assert leads.leads[1]["canton"] == "Guayaquil" and leads.leads[1]["provincia"] == "Guayas"

    def test_cedula_celular_y_correo(self, modo):
        leads = LeadsConEntrega({1: {"telefono": "593987654321"}})
        respuesta = _usar(
            _herramientas(leads), "guardar_datos_cliente", cedula="1710034065", telefono_contacto="mismo", correo="Ana@Correo.com"
        )
        assert leads.leads[1]["cedula"] == "1710034065" and leads.leads[1]["telefono_contacto"] == "0987654321"
        assert leads.leads[1]["correo"] == "ana@correo.com" and respuesta == "Datos guardados correctamente."

    def test_una_cedula_mala_no_se_guarda_y_se_vuelve_a_pedir(self, modo):
        leads = LeadsConEntrega({1: {}})
        respuesta = _usar(_herramientas(leads), "guardar_datos_cliente", nombre_cliente="Ana", cedula="1710034066")
        assert "cedula" not in leads.leads[1] and leads.leads[1]["nombre_cliente"] == "Ana"
        assert "no es válido" in respuesta


class TestSoloAgencia:
    def test_al_saber_la_ciudad_pregunta_a_que_agencia_se_envia(self, modo):
        leads = LeadsConEntrega({1: {"producto_sku": "DEMO-1"}})
        respuesta = _usar(_con_catalogo_real(leads), "guardar_datos_cliente", ciudad="Guayaquil")
        assert "a qué agencia de Servientrega" in respuesta and "No le preguntes por su domicilio" in respuesta
        assert parametros.valor("entrega.texto_preguntar_agencia") in respuesta

    def test_agencia_primero_pregunta_la_agencia_y_acepta_la_casa(self, modo):
        # Entrada 0.0.187: el modo de fábrica. Pregunta la agencia, pero si el cliente prefiere su casa se acepta.
        modo["entrega.modo"] = "agencia_primero"
        leads = LeadsConEntrega({1: {"producto_sku": "DEMO-1"}})
        respuesta = _usar(_con_catalogo_real(leads), "guardar_datos_cliente", ciudad="Guayaquil")
        assert "a qué agencia de Servientrega" in respuesta and "No le preguntes por su domicilio" not in respuesta
        assert "no hay problema" in respuesta and "tipo domicilio" in respuesta

    def test_agencia_primero_no_pide_la_direccion_mientras_no_elija(self, modo):
        modo["entrega.modo"] = "agencia_primero"
        assert "la dirección" not in datos_que_faltan({"canton": "Quito"}, None, "agencia_primero")
        texto = VictoriaConversationService._formatear_contexto_lead({"canton": "Quito"}, {"envio_incluido": True})
        assert "Ofrece primero el retiro en una agencia" in texto and "Dirección" not in texto
        assert "no hay problema" in texto

    def test_el_modo_de_fabrica_es_agencia_primero(self):
        from src.config.parametros.catalogo import CATALOGO

        assert next(p for p in CATALOGO if p.clave == "entrega.modo").defecto == "agencia_primero"

    def test_en_solo_domicilio_no_se_habla_de_agencias(self, modo):
        modo["entrega.modo"] = "solo_domicilio"
        leads = LeadsConEntrega({1: {"producto_sku": "DEMO-1"}})
        assert "agencia" not in _usar(_con_catalogo_real(leads), "guardar_datos_cliente", ciudad="Guayaquil")

    def test_el_resumen_pide_la_agencia_si_falta(self, modo):
        leads = LeadsConEntrega({1: dict(LEAD_COMPLETO_CONTRAENTREGA, direccion=None)})
        respuesta = _usar(_herramientas(leads), "mostrar_resumen_para_confirmar")
        assert "la agencia de Servientrega donde lo retira" in respuesta

    def test_el_contexto_le_dice_como_se_entrega_y_no_pide_la_direccion(self, modo):
        texto = VictoriaConversationService._formatear_contexto_lead({"nombre_cliente": "Ana", "canton": "QUITO"}, {"sku": "X"})
        assert "SOLO a una agencia de Servientrega" in texto and "Ciudad: QUITO" in texto
        faltan = texto.split("Todavía falta:")[1]
        assert "Dirección" not in faltan and "Cédula" in faltan and "Celular de contacto" in faltan


class TestPedirDatosEnUnSoloMensaje:
    def test_manda_el_mensaje_fijo_una_sola_vez(self, modo):
        leads = LeadsConEntrega({1: {"producto_sku": "DEMO-1"}})
        h = _herramientas(leads)
        primera = _usar(h, "pedir_datos_pedido")
        assert parametros.valor("entrega.texto_pedir_datos_agencia") in primera and "TAL CUAL" in primera
        assert "✅ Cédula:" in primera and "Agencia de Servientrega" in primera
        segunda = _usar(h, "pedir_datos_pedido")
        assert "no lo repitas" in segunda and "la cédula" in segunda

    def test_a_domicilio_usa_su_propio_mensaje(self, modo):
        modo["entrega.modo"] = "solo_domicilio"
        leads = LeadsConEntrega({1: {"producto_sku": "DEMO-1"}})
        texto = _usar(_herramientas(leads), "pedir_datos_pedido")
        # Entrada 0.0.187: el texto de Freddy, con la dirección y la referencia de la casa por separado.
        assert "✅ Dirección exacta de su casa:" in texto and "✅ Referencia de su casa:" in texto

    def test_el_mensaje_es_un_parametro_que_edita_el_dueno(self, modo):
        modo["entrega.texto_pedir_datos_agencia"] = "Mis datos, por favor: nombre y cédula."
        leads = LeadsConEntrega({1: {"producto_sku": "DEMO-1"}})
        assert _usar(_herramientas(leads), "pedir_datos_pedido").endswith("Mis datos, por favor: nombre y cédula.")

    def test_sin_producto_registrado_no_se_piden_datos(self, modo):
        leads = LeadsConEntrega({1: {}})
        assert "registrar_producto" in _usar(_herramientas(leads), "pedir_datos_pedido")
        assert "datos_solicitados_en" not in leads.leads[1]

    def test_al_registrar_el_producto_se_le_sugiere_pedir_los_datos(self, modo):
        leads = LeadsConEntrega({1: {}})
        respuesta = _usar(_herramientas(leads), "registrar_producto", producto_sku="DEMO-1", producto_nombre="Producto Demo")
        assert "pedir_datos_pedido" in respuesta


class TestPedidoARocketfy:
    @responses.activate
    def test_lleva_el_celular_de_contacto_el_correo_y_la_cedula(self, modo):
        responses.add(responses.POST, f"{BASE_URL}/orders/create", json={"ok": 1, "code": 200, "message": "ok", "id": 7101, "products_stock": []}, status=200)
        responses.add(responses.POST, f"{BASE_URL}/orders/confirm", json={"ok": 1, "code": 200, "message": "ok"}, status=200)
        modo["entrega.modo"] = "solo_domicilio"
        lead = dict(LEAD_COMPLETO_CONTRAENTREGA, telefono_contacto="0991112233", correo="ana@correo.com")
        _usar(_herramientas(LeadsConEntrega({1: lead})), "cerrar_venta")
        enviado = json.loads(responses.calls[0].request.body)
        assert enviado["phone"] == "991112233" and enviado["email"] == "ana@correo.com"
        assert "Cédula del cliente: 1710034065." in enviado["carrier_observations"]


class TestInstrucciones:
    def test_el_precio_por_transferencia_se_dice_al_presentar_el_producto(self):
        assert "El precio por transferencia\n  dilo desde que presentas el producto" in PROMPT
        assert "no lo digas al presentar" not in PROMPT

    def test_se_pide_la_ciudad_y_nunca_se_habla_de_canton_al_cliente(self):
        assert "nunca le hables de «cantón»" in PROMPT and "ciudad (cantón)" not in PROMPT

    def test_responde_sola_las_preguntas_de_confianza_y_los_otros_productos(self):
        assert "## Sobre {nombre_negocio} (respuestas que ya sabes)" in PROMPT
        assert "enviamos a todo el país por Servientrega" in PROMPT and "tipo\n  otros_productos" in PROMPT
        assert "No uses\n  pasar_a_asesor por eso." in PROMPT

    def test_con_la_ubicacion_pregunta_la_ciudad_una_sola_vez(self):
        assert "pregúntasela UNA sola vez" in PROMPT and "nunca insistas" in PROMPT


class TestNuncaNegarUnProducto:
    """Conversación de Ivan (entrada 0.0.180): pidió tablas de picar, que no estaban publicadas; el dueño las vendió buscándolas en
    Rocketfy. Victoria nunca debe decir «no lo tenemos»: pasa al asesor (tipo otros_productos)."""

    def test_un_producto_que_no_esta_publicado_no_se_niega(self):
        leads = LeadsConEntrega({1: {}})
        respuesta = _usar(_herramientas(leads), "ver_ficha_producto", producto_sku="Tabla de picar de acero")
        assert "NUNCA le digas que no lo tenemos" in respuesta and "otros_productos" in respuesta

    def test_al_registrar_un_producto_que_no_existe_tampoco(self):
        leads = LeadsConEntrega({1: {}})
        respuesta = _usar(_herramientas(leads), "registrar_producto", producto_sku="TABLA-X", producto_nombre="Tabla de picar")
        assert "NUNCA le digas que no lo tenemos" in respuesta and "producto_sku" not in leads.leads[1]

    def test_las_instrucciones_lo_dicen_y_el_precio_del_anuncio_se_aclara_una_vez(self):
        assert "nunca le digas que no lo tenemos ni que no hay catálogo" in PROMPT
        assert "aclárale\n  UNA vez" in PROMPT and "tipo\n  fuera_de_reglas" in PROMPT
