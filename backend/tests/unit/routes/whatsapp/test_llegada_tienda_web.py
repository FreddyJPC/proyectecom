"""
Fase F1 de la tienda web: el cliente toca «Pedir por WhatsApp» en azoshopec.com y su mensaje llega con «(ref web: <slug>)».

- Al llegar el mensaje, la conversación nace (o pasa de «directo» a) «tienda_web». Una que vino por un anuncio no cambia.
- En el turno de Victoria, el lead recuerda el producto que el cliente estaba viendo (`web_producto_sku`) y ella recibe su
  ficha, salvo que el cliente ya haya elegido otro producto. Llegar después por un anuncio lo borra (manda lo más reciente).
"""
from decimal import Decimal

import pytest

from src.config.database import get_connection
from src.integrations.llm.contratos import RespuestaLLM
from src.routes.anuncios.referral import normalizar_referral
from src.routes.anuncios.repository import AnuncioRepository
from src.routes.whatsapp.conversation_service import VictoriaConversationService
from src.routes.whatsapp.repository import ConversacionRepository, LeadRepository, ProductoBotRepository
from tests.helpers_db import borrar_conversaciones_de_prueba
from tests.unit.routes.whatsapp.test_conversation_service import (
    CatalogoFalso,
    EjecutorHerramientasFalso,
    FakeConversacionRepository as ConversacionesDelTurno,
    FakeMensajeRepository,
    LLMProviderFalso,
    _producto,
)
from tests.unit.routes.whatsapp.test_services import FakeConversacionRepository, _dto, _service

MENSAJE_WEB = "Hola, me interesa Set 3 en 1 (ref web: set-3-en-1)"


# ---------------------------------------------------------------------------------------------- al llegar el mensaje


class ConversacionesConWeb(FakeConversacionRepository):
    def __init__(self, existentes=None):
        super().__init__(existentes)
        self.llegadas_web = []

    def marcar_llegada_web(self, conversacion_id):
        self.llegadas_web.append(conversacion_id)


class TestOrigenAlLlegar:
    def test_conversacion_nueva_con_ref_web_nace_tienda_web(self):
        conv_repo = ConversacionesConWeb()
        _service(conv_repo=conv_repo).procesar_mensaje_entrante(_dto(contenido=MENSAJE_WEB))
        assert conv_repo.tabla["593987654321"]["origen"] == "tienda_web"

    def test_conversacion_nueva_sin_ref_web_sigue_directo(self):
        conv_repo = ConversacionesConWeb()
        _service(conv_repo=conv_repo).procesar_mensaje_entrante(_dto(contenido="Hola, me interesa el set (ref web: )"))
        assert conv_repo.tabla["593987654321"]["origen"] == "directo"

    def test_con_anuncio_manda_el_anuncio_aunque_traiga_ref_web(self):
        conv_repo = ConversacionesConWeb()
        _service(conv_repo=conv_repo).procesar_mensaje_entrante(
            _dto(contenido=MENSAJE_WEB, referral={"source_id": "23847382910", "ctwa_clid": "abc"})
        )
        assert conv_repo.tabla["593987654321"]["origen"] == "anuncio"

    def test_cliente_directo_que_vuelve_desde_la_web_se_marca(self):
        conv_repo = ConversacionesConWeb({"593987654321": {"id": 7, "origen": "directo", "estado": "activa"}})
        _service(conv_repo=conv_repo).procesar_mensaje_entrante(_dto(contenido=MENSAJE_WEB))
        assert conv_repo.llegadas_web == [7]

    def test_cliente_de_anuncio_que_vuelve_desde_la_web_no_cambia(self):
        conv_repo = ConversacionesConWeb({"593987654321": {"id": 7, "origen": "anuncio", "estado": "activa"}})
        _service(conv_repo=conv_repo).procesar_mensaje_entrante(_dto(contenido=MENSAJE_WEB))
        assert conv_repo.llegadas_web == []

    def test_mensaje_normal_no_toca_el_origen(self):
        conv_repo = ConversacionesConWeb({"593987654321": {"id": 7, "origen": "directo", "estado": "activa"}})
        _service(conv_repo=conv_repo).procesar_mensaje_entrante(_dto(contenido="Hola"))
        assert conv_repo.llegadas_web == []


# ---------------------------------------------------------------------------------------------- el turno de Victoria


class CatalogoConWeb(CatalogoFalso):
    def __init__(self, productos, slugs=None):
        super().__init__(productos)
        self._por_slug = {slug: self._por_sku[sku] for slug, sku in (slugs or {}).items()}
        self.busquedas = []

    def obtener_por_slug_web(self, slug):
        self.busquedas.append(slug)
        return self._por_slug.get(slug)


class LeadsConWeb:
    def __init__(self, lead):
        self._lead = lead
        self.llegadas_web = []

    def obtener_o_crear(self, conversacion_id, contacto_id, telefono, dias_atribucion=30):
        return self._lead

    def resumen_del_contacto(self, contacto_id, lead_actual_id):
        return {"previos": [], "compras": 0}

    def registrar_llegada_web(self, lead_id, sku):
        self.llegadas_web.append((lead_id, sku))


def _turno(catalogo, lead, mensajes, id_anuncio=None):
    llm = LLMProviderFalso([RespuestaLLM(texto="Hola", llamadas_herramientas=[], razon_de_parada="fin")])
    leads = LeadsConWeb(lead)
    servicio = VictoriaConversationService(
        llm_client=llm,
        lead_repo=leads,
        conversacion_repo=ConversacionesDelTurno(
            {1: {"id": 1, "contacto_id": 1, "telefono": "593987654321", "id_anuncio": id_anuncio}}
        ),
        mensaje_repo=FakeMensajeRepository(historial=mensajes),
        producto_repo=catalogo,
        ejecutor_herramientas=EjecutorHerramientasFalso(),
        max_turnos_herramientas=5,
        max_mensajes_historial=40,
    )
    servicio.procesar_turno(conversacion_id=1)
    return llm.llamadas[0]["system"], leads


def _cliente(texto):
    return {"rol": "cliente", "contenido": texto}


class TestVictoriaSabeQueVioEnLaWeb:
    def test_ref_web_registra_el_producto_en_el_lead_y_muestra_su_ficha(self):
        catalogo = CatalogoConWeb([_producto("SET-1", "Set 3 en 1", descripcion="Ficha del set.")], {"set-3-en-1": "SET-1"})

        system, leads = _turno(catalogo, {"id": 5, "origen": "directo"}, [_cliente(MENSAJE_WEB)])

        assert leads.llegadas_web == [(5, "SET-1")]
        assert "Ficha del set." in system
        assert "mientras veía «Set 3 en 1»" in system
        assert "no lo menciones" in system

    def test_la_ref_mas_reciente_es_la_que_vale(self):
        catalogo = CatalogoConWeb(
            [_producto("A", "Producto A"), _producto("B", "Producto B")], {"producto-a": "A", "producto-b": "B"}
        )
        _, leads = _turno(
            catalogo,
            {"id": 5, "origen": "directo"},
            [_cliente("Hola, me interesa Producto A (ref web: producto-a)"), _cliente("Mejor este (ref web: producto-b)")],
        )
        assert leads.llegadas_web == [(5, "B")]

    def test_sin_ref_web_no_busca_ni_agrega_nada(self):
        catalogo = CatalogoConWeb([_producto("SET-1", "Set 3 en 1")], {"set-3-en-1": "SET-1"})

        system, leads = _turno(catalogo, {"id": 5}, [_cliente("Hola, ¿qué venden?")])

        assert catalogo.busquedas == [] and leads.llegadas_web == []
        assert "tienda web" not in system

    def test_ref_web_en_un_aviso_del_sistema_no_cuenta(self):
        catalogo = CatalogoConWeb([_producto("SET-1", "Set 3 en 1")], {"set-3-en-1": "SET-1"})
        _, leads = _turno(catalogo, {"id": 5}, [{"rol": "sistema", "contenido": MENSAJE_WEB}])
        assert catalogo.busquedas == [] and leads.llegadas_web == []

    def test_ya_registrado_no_vuelve_a_escribir(self):
        catalogo = CatalogoConWeb([_producto("SET-1", "Set 3 en 1")], {"set-3-en-1": "SET-1"})
        _, leads = _turno(catalogo, {"id": 5, "origen": "tienda_web", "web_producto_sku": "SET-1"}, [_cliente(MENSAJE_WEB)])
        assert leads.llegadas_web == []

    def test_direccion_desconocida_no_registra_y_avisa(self):
        catalogo = CatalogoConWeb([_producto("SET-1", "Set 3 en 1")], {})

        system, leads = _turno(catalogo, {"id": 5}, [_cliente(MENSAJE_WEB)])

        assert leads.llegadas_web == []
        assert "ya no está disponible" in system
        assert "no lo menciones" in system

    def test_producto_de_la_web_pausado_no_muestra_ficha(self):
        catalogo = CatalogoConWeb(
            [_producto("SET-1", "Set 3 en 1", activo=False, descripcion="Ficha del pausado.")], {"set-3-en-1": "SET-1"}
        )
        system, _ = _turno(catalogo, {"id": 5}, [_cliente(MENSAJE_WEB)])
        assert "Ficha del pausado." not in system
        assert "ya no está disponible" in system

    def test_el_producto_que_eligio_el_cliente_manda_sobre_el_de_la_web(self):
        catalogo = CatalogoConWeb(
            [_producto("SET-1", "Set 3 en 1", descripcion="Ficha del set."), _producto("OTRO", "Otro", descripcion="Ficha del otro.")],
            {"set-3-en-1": "SET-1"},
        )
        system, _ = _turno(catalogo, {"id": 5, "producto_sku": "OTRO", "web_producto_sku": "SET-1"}, [_cliente("¿Y en azul?")])
        assert "Ficha del otro." in system and "Ficha del set." not in system
        assert "llegó desde la tienda web" in system

    def test_el_de_la_web_manda_sobre_el_del_anuncio(self):
        # Llegar por un anuncio borra el de la web: si el lead todavía lo tiene, la web fue lo último.
        catalogo = CatalogoConWeb(
            [_producto("SET-1", "Set 3 en 1", descripcion="Ficha del set."), _producto("AD", "Del anuncio", descripcion="Ficha del anuncio.")],
            {"set-3-en-1": "SET-1"},
        )
        catalogo.vincular("AD-1", "AD")
        system, _ = _turno(catalogo, {"id": 5, "web_producto_sku": "SET-1"}, [_cliente("Hola")], id_anuncio="AD-1")
        assert "Ficha del set." in system and "Ficha del anuncio." not in system

    def test_si_falla_el_registro_victoria_responde_igual(self):
        class LeadsQueFallan(LeadsConWeb):
            def registrar_llegada_web(self, lead_id, sku):
                raise RuntimeError("base caída")

        catalogo = CatalogoConWeb([_producto("SET-1", "Set 3 en 1")], {"set-3-en-1": "SET-1"})
        llm = LLMProviderFalso([RespuestaLLM(texto="Hola", llamadas_herramientas=[], razon_de_parada="fin")])
        servicio = VictoriaConversationService(
            llm_client=llm,
            lead_repo=LeadsQueFallan({"id": 5}),
            conversacion_repo=ConversacionesDelTurno({1: {"id": 1, "contacto_id": 1, "telefono": "5939", "id_anuncio": None}}),
            mensaje_repo=FakeMensajeRepository(historial=[_cliente(MENSAJE_WEB)]),
            producto_repo=catalogo,
            ejecutor_herramientas=EjecutorHerramientasFalso(),
            max_turnos_herramientas=5,
            max_mensajes_historial=40,
        )
        assert servicio.procesar_turno(conversacion_id=1) == "Hola"


# ---------------------------------------------------------------------------------------------- contra la base de pruebas

T_WEB, T_ANUNCIO = "593900043001", "593900043002"
SKU_WEB = "TEST-F1-TIENDA-WEB"


def _limpiar():
    borrar_conversaciones_de_prueba(T_WEB, T_ANUNCIO)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("delete from productos_bot where sku = %s", (SKU_WEB,))


@pytest.fixture
def base_limpia():
    _limpiar()
    yield
    _limpiar()


def _origen_y_web(lead_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("select origen, web_producto_sku from leads where id = %s", (lead_id,))
        return cur.fetchone()


def _origen_conversacion(conversacion_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("select origen from conversaciones where id = %s", (conversacion_id,))
        return cur.fetchone()[0]


@pytest.mark.usefixtures("base_limpia")
class TestRepositorios:
    def test_producto_por_direccion_web(self):
        ProductoBotRepository.crear(
            sku=SKU_WEB, nombre="Set de prueba F1", descripcion="Solo para pytest.", precio=Decimal("9.99"),
            tiempo_entrega="2 a 4 días hábiles",
        )
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("update productos_bot set web_slug = 'test-f1-set' where sku = %s", (SKU_WEB,))

        assert ProductoBotRepository.obtener_por_slug_web("test-f1-set")["sku"] == SKU_WEB
        assert ProductoBotRepository.obtener_por_slug_web("no-existe-f1") is None

    def test_lead_directo_pasa_a_tienda_web_y_un_anuncio_lo_borra(self):
        conv = ConversacionRepository.crear(id_externo=T_WEB)
        lead = LeadRepository.obtener_o_crear(conv["id"], conv["contacto_id"], conv["telefono"], 30)
        assert lead["origen"] == "directo" and lead["web_producto_sku"] is None

        LeadRepository.registrar_llegada_web(lead["id"], "SKU-VISTO")
        assert _origen_y_web(lead["id"]) == ("tienda_web", "SKU-VISTO")
        assert LeadRepository.obtener_por_id(lead["id"])["web_producto_sku"] == "SKU-VISTO"

        referral = {"source_id": "test-f1-anuncio", "source_type": "ad", "ctwa_clid": "clic-f1"}
        AnuncioRepository.registrar_llegada(conv["id"], None, "wamid.f1-1", normalizar_referral(referral), referral)
        assert _origen_y_web(lead["id"]) == ("anuncio", None)

        # Volver desde la web después del anuncio: recuerda el producto, pero la atribución sigue siendo del anuncio.
        LeadRepository.registrar_llegada_web(lead["id"], "SKU-VISTO")
        assert _origen_y_web(lead["id"]) == ("anuncio", "SKU-VISTO")

    def test_conversacion_directo_pasa_a_tienda_web_pero_la_de_anuncio_no(self):
        directa = ConversacionRepository.crear(id_externo=T_WEB)
        de_anuncio = ConversacionRepository.crear(id_externo=T_ANUNCIO, origen="anuncio", id_anuncio="test-f1-anuncio")

        ConversacionRepository.marcar_llegada_web(directa["id"])
        ConversacionRepository.marcar_llegada_web(de_anuncio["id"])

        assert _origen_conversacion(directa["id"]) == "tienda_web"
        assert _origen_conversacion(de_anuncio["id"]) == "anuncio"
