"""
Aviso al CLIENTE «tu pedido ya está en la agencia» (pendiente #84, entrada 0.0.181; texto aprobado por Freddy el 2026-11-30).

Por qué: el paquete espera unos días en la oficina de Servientrega y, si el cliente no sabe que llegó, se devuelve y se pierde
el envío de ida y de vuelta. Ivan escribió «¿me entregan?» un día después de que su paquete llegó (análisis del 2026-11-30).

Cómo:
- Cuando Rocketfy avisa «Recogida en Agencia» (estado 23) de un pedido NUESTRO, se le manda al cliente la plantilla de Meta
  `pedido_en_agencia` (parámetro `entrega.plantilla_en_agencia`) con 4 variables: nombre, agencia, número de guía y enlace de
  rastreo de Servientrega. Es una plantilla: sale aunque hayan pasado más de 24 h desde el último mensaje del cliente.
- UNA sola vez por pedido (reserva atómica en `pedidos.aviso_agencia_estado`). Si Rocketfy separó la venta en dos pedidos,
  llega un aviso por cada guía.
- Nunca a quien pidió «no contactar», nunca si el aviso de Rocketfy es viejo (`entrega.horas_maximas_aviso_agencia`), y
  nada si el interruptor `entrega.avisar_cliente_en_agencia` está apagado.
- El aviso queda escrito en el chat. Si no se puede mandar, el dueño se entera por Telegram (en el mismo aviso de «paquete en
  agencia» que ya recibía) para que le escriba él.

Es un aviso del envío de algo que el cliente compró, no un mensaje de venta: por eso no va por el seguimiento automático
(`jobs/seguimiento`), pero respeta sus mismas protecciones (no contactar, una sola vez, interruptor).
"""
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from src.config.parametros import parametros

logger = logging.getLogger(__name__)

# El texto de la plantilla tal como se aprobó en Meta: se usa para dejar en el chat lo que el cliente recibió.
# Lleva «AzoShop» porque así lo aprobó Meta (fase F4): el nombre de otro negocio necesitaría su propia plantilla aprobada.
TEXTO_PLANTILLA = (
    "Hola {nombre}, tu pedido de AzoShop ya llegó a la agencia de Servientrega {agencia} y está listo para retirar. Lleva tu "
    "cédula y este número de guía: {guia}. Puedes ver el estado aquí: {enlace}. ¡Gracias por tu compra!"
)
NOMBRE_DE_PLANTILLA_VALIDO = re.compile(r"^[a-z0-9_]{1,100}$")

ENVIADO, FALLIDO, OMITIDO = "enviado", "fallido", "omitido"


@dataclass
class ResultadoAviso:
    estado: str  # enviado / fallido / omitido / no_aplica (no es nuestro, ya se avisó o el interruptor está apagado)
    detalle: str = ""

    def para_el_dueno(self) -> str:
        if self.estado == ENVIADO:
            return "✅ Ya le avisamos al cliente por WhatsApp (con la guía y el enlace de rastreo)."
        if self.estado in (FALLIDO, OMITIDO):
            return f"⚠️ NO se le pudo avisar al cliente ({self.detalle}). Escríbele tú."
        return ""


def _fecha(valor) -> Optional[datetime]:
    if not valor:
        return None
    try:
        fecha = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except ValueError:
        return None
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def es_reciente(event_date, ahora: datetime, horas: int) -> bool:
    """Un aviso de Rocketfy sin fecha legible se toma como reciente (lo normal es que llegue al momento)."""
    fecha = _fecha(event_date)
    return fecha is None or ahora - fecha <= timedelta(hours=horas)


def primer_nombre(nombre: Optional[str]) -> str:
    partes = (nombre or "").split()
    return partes[0].capitalize() if partes else "estimado cliente"


def texto_de_agencia(datos: dict) -> str:
    """La agencia exacta solo si la definió el dueño en «Datos de envío» (Victoria nunca nombra una agencia); si no, la
    ciudad: «… a la agencia de Servientrega de Quito …»."""
    if datos.get("tipo_entrega") == "agencia" and datos.get("agencia_definida_en") and (datos.get("direccion") or "").strip():
        return datos["direccion"].strip()
    ciudad = (datos.get("canton") or (datos.get("payload") or {}).get("canton") or "").strip()
    return f"de {ciudad.title()}" if ciudad else "de tu ciudad"


def _wamid(respuesta) -> Optional[str]:
    try:
        return respuesta["messages"][0]["id"]
    except (KeyError, IndexError, TypeError):
        return None


class AvisoAgencia:
    def __init__(self, repo, canales=None, reloj=None):
        self._repo = repo
        self._canales_fijo = canales
        self._reloj = reloj or (lambda: datetime.now(timezone.utc))

    def _canales(self):
        if self._canales_fijo is None:
            from src.integrations.canales import get_registro_canales  # perezoso: solo si hay algo que enviar

            self._canales_fijo = get_registro_canales()
        return self._canales_fijo

    def avisar(self, order_id: int, payload: dict) -> ResultadoAviso:
        if not parametros.valor("entrega.avisar_cliente_en_agencia"):
            return ResultadoAviso("no_aplica", "el aviso al cliente está apagado")
        if not es_reciente(payload.get("event_date"), self._reloj(), int(parametros.valor("entrega.horas_maximas_aviso_agencia"))):
            return ResultadoAviso("no_aplica", "el aviso de Rocketfy es viejo")
        pedido = self._repo.reservar_aviso_agencia(order_id)
        if pedido is None:
            return ResultadoAviso("no_aplica", "no es un pedido nuestro o ya se le avisó")
        resultado = self._enviar(pedido, payload)
        try:
            self._repo.marcar_aviso_agencia(pedido["id_local"], resultado.estado, resultado.detalle)
        except Exception:  # noqa: BLE001 — el mensaje pudo salir: no se reintenta (la fila sigue «reservada» y no se repite)
            logger.exception("No se pudo anotar el resultado del aviso en agencia del pedido %s", order_id)
        return resultado

    def _enviar(self, pedido: dict, payload: dict) -> ResultadoAviso:
        if not pedido.get("conversacion_id"):
            return ResultadoAviso(OMITIDO, "el pedido no está unido a una conversación")
        if pedido.get("no_contactar"):
            return ResultadoAviso(OMITIDO, "el cliente pidió que no lo contacten")
        guia, enlace = (payload.get("tracking_code") or "").strip(), (payload.get("tracking_url") or "").strip()
        if not guia or not enlace:
            return ResultadoAviso(OMITIDO, "Rocketfy no mandó el número de guía")
        plantilla = (parametros.valor("entrega.plantilla_en_agencia") or "").strip()
        if not NOMBRE_DE_PLANTILLA_VALIDO.match(plantilla):
            return ResultadoAviso(FALLIDO, f"el nombre de la plantilla «{plantilla}» no es válido")

        nombre = primer_nombre(pedido.get("nombre_cliente") or (pedido.get("payload") or {}).get("nombre_cliente"))
        agencia = texto_de_agencia(pedido)
        try:
            canal = self._canales().para_conversacion(
                {"canal": pedido.get("canal"), "numero_negocio": pedido.get("numero_negocio")}
            )
            if not hasattr(canal, "enviar_plantilla"):
                return ResultadoAviso(OMITIDO, "ese canal no permite plantillas")
            respuesta = canal.enviar_plantilla(pedido["id_externo"], plantilla, [nombre, agencia, guia, enlace])
        except Exception as exc:  # noqa: BLE001 — cualquier fallo de Meta: se anota y el dueño se entera
            logger.warning("No se pudo mandar el aviso en agencia del pedido %s: %s", pedido["id_local"], exc)
            return ResultadoAviso(FALLIDO, f"Meta respondió: {exc}"[:300])

        texto = TEXTO_PLANTILLA.format(nombre=nombre, agencia=agencia, guia=guia, enlace=enlace)
        try:
            self._repo.anotar_aviso_en_conversacion(pedido["conversacion_id"], texto, _wamid(respuesta))
        except Exception:  # noqa: BLE001
            logger.exception("Aviso en agencia enviado pero no se pudo anotar en la conversación %s", pedido["conversacion_id"])
        return ResultadoAviso(ENVIADO, f"guía {guia}")
