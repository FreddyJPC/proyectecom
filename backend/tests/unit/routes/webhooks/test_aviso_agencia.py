"""
Aviso al cliente «tu pedido ya está en la agencia» (entrada 0.0.181, plantilla `pedido_en_agencia` aprobada por Freddy).

Lo que se protege: una sola vez por pedido, nunca a quien pidió no contactar, nunca por un aviso viejo, la agencia solo si la
definió el dueño, y el mensaje queda en el chat. Un fallo de Meta nunca rompe nada: se anota y el dueño se entera.
"""
from datetime import datetime, timezone

import pytest

from src.config.parametros import parametros
from src.integrations.whatsapp.exceptions import WhatsAppBusinessError
from src.routes.webhooks.aviso_agencia import TEXTO_PLANTILLA, AvisoAgencia, es_reciente, primer_nombre, texto_de_agencia

AHORA = datetime(2026, 11, 25, 22, 0, tzinfo=timezone.utc)
PAYLOAD = {
    "order_id": 414382, "status_id": 23, "event_date": "2026-11-25T21:25:16.000000Z",
    "tracking_code": "186328225", "tracking_url": "https://www.servientrega.com.ec/Tracking/?guia=186328225&tipo=GUIA",
}


def _pedido(**cambios):
    base = {
        "id_local": 1795448480, "lead_id": 32, "payload": {"nombre_cliente": "Ana Prueba", "canton": "QUITO"},
        "nombre_cliente": "ana prueba torres", "canton": "QUITO", "direccion": "IÑAQUITO (Av. Amazonas y Vicente Cárdenas)",
        "tipo_entrega": "agencia", "agencia_definida_en": "2026-11-23", "conversacion_id": 35, "canal": "whatsapp",
        "id_externo": "593900000123", "numero_negocio": None, "no_contactar": False,
    }
    base.update(cambios)
    return base


class RepoFalso:
    def __init__(self, pedido):
        self.pedido = pedido
        self.reservas = 0
        self.marcas = []
        self.anotados = []

    def reservar_aviso_agencia(self, id_rocketfy):
        self.reservas += 1
        return self.pedido if self.reservas == 1 else None

    def marcar_aviso_agencia(self, id_local, estado, detalle):
        self.marcas.append((id_local, estado, detalle))

    def anotar_aviso_en_conversacion(self, conversacion_id, contenido, wamid):
        self.anotados.append((conversacion_id, contenido, wamid))


class CanalFalso:
    def __init__(self, error=None):
        self.error = error
        self.enviadas = []

    def enviar_plantilla(self, id_externo, nombre, variables=None, idioma="es"):
        if self.error:
            raise self.error
        self.enviadas.append((id_externo, nombre, variables))
        return {"messages": [{"id": "wamid.aviso"}]}


class RegistroFalso:
    def __init__(self, canal):
        self.canal = canal
        self.pedidos = []

    def para_conversacion(self, conversacion):
        self.pedidos.append(conversacion)
        return self.canal


def _aviso(pedido=None, canal=None):
    repo = RepoFalso(pedido if pedido is not None else _pedido())
    canal = canal or CanalFalso()
    return AvisoAgencia(repo, canales=RegistroFalso(canal), reloj=lambda: AHORA), repo, canal


@pytest.fixture
def params(monkeypatch):
    valores = {}
    real = parametros.valor
    monkeypatch.setattr(parametros, "valor", lambda c: valores[c] if c in valores else real(c))
    return valores


class TestEnvio:
    def test_manda_la_plantilla_con_nombre_agencia_guia_y_enlace(self, params):
        aviso, repo, canal = _aviso()
        resultado = aviso.avisar(414382, PAYLOAD)
        assert resultado.estado == "enviado"
        assert canal.enviadas == [(
            "593900000123", "pedido_en_agencia",
            ["Ana", "IÑAQUITO (Av. Amazonas y Vicente Cárdenas)", "186328225", PAYLOAD["tracking_url"]],
        )]
        conversacion_id, texto, wamid = repo.anotados[0]
        assert conversacion_id == 35 and wamid == "wamid.aviso"
        assert texto.startswith("Hola Ana, tu pedido de AzoShop ya llegó a la agencia de Servientrega IÑAQUITO")
        assert "186328225" in texto and repo.marcas == [(1795448480, "enviado", "guía 186328225")]

    def test_una_sola_vez_por_pedido(self, params):
        aviso, _, canal = _aviso()
        aviso.avisar(414382, PAYLOAD)
        assert aviso.avisar(414382, PAYLOAD).estado == "no_aplica"
        assert len(canal.enviadas) == 1

    def test_el_nombre_de_la_plantilla_es_un_parametro(self, params):
        params["entrega.plantilla_en_agencia"] = "aviso_agencia_v2"
        aviso, _, canal = _aviso()
        aviso.avisar(414382, PAYLOAD)
        assert canal.enviadas[0][1] == "aviso_agencia_v2"

    def test_el_texto_del_chat_es_el_de_la_plantilla_aprobada(self):
        assert TEXTO_PLANTILLA.count("{") == 4 and "Lleva tu cédula" in TEXTO_PLANTILLA


class TestCuandoNoSeManda:
    def test_interruptor_apagado(self, params):
        params["entrega.avisar_cliente_en_agencia"] = False
        aviso, repo, canal = _aviso()
        assert aviso.avisar(414382, PAYLOAD).estado == "no_aplica"
        assert repo.reservas == 0 and canal.enviadas == []

    def test_aviso_viejo_de_rocketfy(self, params):
        aviso, repo, canal = _aviso()
        viejo = {**PAYLOAD, "event_date": "2026-11-20T10:00:00Z"}
        assert aviso.avisar(414382, viejo).estado == "no_aplica" and repo.reservas == 0

    def test_no_contactar(self, params):
        aviso, repo, canal = _aviso(_pedido(no_contactar=True))
        resultado = aviso.avisar(414382, PAYLOAD)
        assert resultado.estado == "omitido" and "no lo contacten" in resultado.detalle and canal.enviadas == []
        assert repo.marcas[0][1] == "omitido"

    def test_pedido_sin_conversacion(self, params):
        aviso, _, canal = _aviso(_pedido(conversacion_id=None, lead_id=None))
        assert aviso.avisar(414382, PAYLOAD).estado == "omitido" and canal.enviadas == []

    def test_sin_guia(self, params):
        aviso, _, canal = _aviso()
        assert aviso.avisar(414382, {**PAYLOAD, "tracking_code": None}).estado == "omitido" and canal.enviadas == []

    def test_meta_rechaza_se_anota_como_fallido(self, params):
        aviso, repo, _ = _aviso(canal=CanalFalso(WhatsAppBusinessError("plantilla sin aprobar")))
        resultado = aviso.avisar(414382, PAYLOAD)
        assert resultado.estado == "fallido" and "plantilla sin aprobar" in resultado.detalle
        assert repo.marcas[0][1] == "fallido" and repo.anotados == []
        assert "Escríbele tú" in resultado.para_el_dueno()

    def test_nombre_de_plantilla_invalido(self, params):
        params["entrega.plantilla_en_agencia"] = "Pedido En Agencia"
        aviso, _, canal = _aviso()
        assert aviso.avisar(414382, PAYLOAD).estado == "fallido" and canal.enviadas == []


class TestDatosDelMensaje:
    def test_la_agencia_solo_si_la_definio_el_dueno(self):
        assert texto_de_agencia(_pedido()) == "IÑAQUITO (Av. Amazonas y Vicente Cárdenas)"
        assert texto_de_agencia(_pedido(agencia_definida_en=None)) == "de Quito"
        assert texto_de_agencia(_pedido(tipo_entrega="domicilio")) == "de Quito"
        assert texto_de_agencia(_pedido(agencia_definida_en=None, canton=None, payload={"canton": "NARANJITO"})) == "de Naranjito"
        assert texto_de_agencia(_pedido(agencia_definida_en=None, canton=None, payload={})) == "de tu ciudad"

    def test_primer_nombre(self):
        assert primer_nombre("rómulo lorenzo mora") == "Rómulo"
        assert primer_nombre(None) == "estimado cliente" and primer_nombre("  ") == "estimado cliente"

    def test_reciente(self):
        assert es_reciente("2026-11-25T21:25:16.000000Z", AHORA, 48)
        assert not es_reciente("2026-11-22T21:25:16Z", AHORA, 48)
        assert es_reciente(None, AHORA, 48) and es_reciente("no es fecha", AHORA, 48)
