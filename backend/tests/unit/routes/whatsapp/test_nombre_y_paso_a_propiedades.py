"""
Entrada 0.0.208: (1) el nombre del perfil de WhatsApp solo se usa para saludar si parece un nombre; (2) si alguien escribe al
número de Victoria preguntando por una propiedad, Victoria pasa la conversación al asistente de inmuebles y este responde en el
mismo turno (Victoria no escribe nada).
"""
from unittest.mock import MagicMock

import pytest

from src.integrations.llm.contratos import LlamadaHerramienta, RespuestaLLM
from src.routes.whatsapp.conversation_service import VictoriaConversationService
from src.routes.whatsapp.dto import TareaRespuestaDTO
from src.routes.whatsapp.nombre_cliente import nombre_para_saludar
from src.routes.whatsapp.tools import HERRAMIENTA_PROPIEDAD, HerramientasVictoria, herramientas_de_victoria
from src.routes.whatsapp.worker import BotWorker
from tests.unit.routes.whatsapp.test_conversation_service import (
    EjecutorHerramientasFalso,
    FakeConversacionRepository,
    FakeLeadRepository,
    FakeMensajeRepository,
    FakeProductoBotRepository,
    LLMProviderFalso,
)


class TestNombreParaSaludar:
    @pytest.mark.parametrize(
        "perfil, esperado",
        [
            ("Freddy", "Freddy"),
            ("María José", "María José"),
            ("🔥El Pana🔥", "El Pana"),  # el emoji se va; si es un apodo lo decide la IA
            ("JUAN PEREZ", "Juan Perez"),
            ("  ana  ", "ana"),
            (".", None),
            ("😊😊", None),
            ("J", None),
            ("Juan2024", None),
            ("0991234567", None),
            ("", None),
            (None, None),
            ("Distribuidora de repuestos y accesorios del norte", None),
        ],
    )
    def test_descarta_lo_que_no_es_un_nombre(self, perfil, esperado):
        assert nombre_para_saludar(perfil) == esperado


class TestHerramientaOfrecida:
    def test_solo_se_ofrece_si_hay_propiedades(self):
        assert HERRAMIENTA_PROPIEDAD not in herramientas_de_victoria(False)
        assert herramientas_de_victoria(False, propiedades=True)[-1] is HERRAMIENTA_PROPIEDAD

    def test_la_descripcion_aclara_que_la_casa_de_entrega_no_cuenta(self):
        assert "me lo entregan en mi casa" in HERRAMIENTA_PROPIEDAD.descripcion
        # Entrada 0.0.216: ante un enlace sin contexto, una pregunta general (no «¿es por la casa o un producto?»).
        assert "¿En qué le puedo ayudar?" in HERRAMIENTA_PROPIEDAD.descripcion


class TestHandler:
    def test_pasa_la_conversacion_al_asistente_de_inmuebles_y_lo_anota(self):
        conversaciones, aprendizaje, leads = MagicMock(), MagicMock(), MagicMock()
        leads.obtener_por_id.return_value = {"id": 7}
        herramientas = HerramientasVictoria(
            lead_repo=leads, conversacion_repo=conversaciones, producto_repo=MagicMock(), pedido_service=MagicMock(),
            telegram_notifier=MagicMock(), stock_checker=MagicMock(), minimo_repo=MagicMock(), aprendizaje=aprendizaje,
        )
        resultado = herramientas.ejecutar("pasar_a_propiedades", 7, 54, {"motivo": "vi la casa del anuncio"}, "t1")
        conversaciones.fijar_asistente.assert_called_once_with(54, "inmuebles", None)
        tipo, origen, motivo, conversacion_id = aprendizaje.anotar.call_args.args
        assert (tipo, origen, conversacion_id) == ("otro", "victoria", 54) and "vi la casa del anuncio" in motivo
        assert "NO le escribas" in resultado.contenido


class TestTurnoDeVictoria:
    def _servicio(self, llm, mensajes, monkeypatch):
        monkeypatch.setattr(VictoriaConversationService, "_hay_propiedades", staticmethod(lambda: True))
        return VictoriaConversationService(
            llm_client=llm, lead_repo=FakeLeadRepository(),
            conversacion_repo=FakeConversacionRepository({1: {"id": 1, "contacto_id": 1, "telefono": "593987654321"}}),
            mensaje_repo=mensajes, producto_repo=FakeProductoBotRepository(), ejecutor_herramientas=EjecutorHerramientasFalso(),
            max_turnos_herramientas=5, max_mensajes_historial=40,
        )

    def test_al_pasar_a_propiedades_victoria_no_escribe_ni_guarda_nada(self, monkeypatch):
        llm = LLMProviderFalso([
            RespuestaLLM(
                texto="",
                llamadas_herramientas=[LlamadaHerramienta(id="t1", nombre="pasar_a_propiedades", entrada={"motivo": "la casa"})],
                razon_de_parada="necesita_herramientas",
            ),
        ])
        mensajes = FakeMensajeRepository(historial=[{"rol": "cliente", "contenido": "Hola, vi el anuncio de la casa"}])
        resultado = self._servicio(llm, mensajes, monkeypatch).procesar_turno(conversacion_id=1)
        assert resultado == "" and mensajes.guardados == [] and len(llm.llamadas) == 1
        assert "pasar_a_propiedades" in [h.nombre for h in llm.llamadas[0]["herramientas"]]


class TestWorker:
    def test_si_victoria_pasa_a_propiedades_responde_el_asistente_en_el_mismo_turno(self):
        canal, victoria, inmuebles, conversaciones = MagicMock(), MagicMock(), MagicMock(), MagicMock()
        # Antes del turno la atiende Victoria; después de su herramienta, el asistente de inmuebles.
        conversaciones.obtener_por_id.side_effect = [
            {"id": 54, "asistente": "ventas", "numero_negocio": None},
            {"id": 54, "asistente": "inmuebles", "numero_negocio": None},
        ]
        victoria.procesar_turno.return_value = ""
        inmuebles.procesar_turno.return_value = "Buenas tardes, estimado. Claro que sí: la casa está en $98.000…"
        registro = MagicMock()
        registro.para.return_value = canal
        worker = BotWorker(
            canales=registro, mensaje_repository=MagicMock(), cola_repository=MagicMock(), conversation_service=victoria,
            conversacion_repository=conversaciones, servicio_inmuebles=inmuebles, segundos_espera=0,
        )
        worker._procesar(TareaRespuestaDTO(cola_mensajes_id=1, conversacion_id=54, canal="whatsapp", id_externo="593990001101", modo="ia"))
        inmuebles.procesar_turno.assert_called_once()
        canal.enviar_texto.assert_called_once_with("593990001101", "Buenas tardes, estimado. Claro que sí: la casa está en $98.000…")

    def test_si_victoria_no_responde_por_otra_razon_no_se_llama_al_asistente(self):
        victoria, inmuebles, conversaciones = MagicMock(), MagicMock(), MagicMock()
        conversaciones.obtener_por_id.return_value = {"id": 5, "asistente": "ventas", "numero_negocio": None}
        victoria.procesar_turno.return_value = ""
        worker = BotWorker(
            canales=MagicMock(), mensaje_repository=MagicMock(), cola_repository=MagicMock(), conversation_service=victoria,
            conversacion_repository=conversaciones, servicio_inmuebles=inmuebles, segundos_espera=0,
        )
        worker._procesar(TareaRespuestaDTO(cola_mensajes_id=1, conversacion_id=5, canal="whatsapp", id_externo="1", modo="ia"))
        inmuebles.procesar_turno.assert_not_called()
