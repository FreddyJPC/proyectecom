"""
Lógica de negocio del webhook de WhatsApp (Fase 3.1 -- sin IA todavía).

Regla de oro, igual que el webhook de Rocketfy (ver
src/routes/webhooks/services.py): un fallo interno NUNCA debe traducirse
en una respuesta no-200 a Meta -- procesar_mensaje_entrante() nunca lanza.
"""
import logging
from typing import Any, Dict, Optional

from src.config.parametros import parametros
from src.integrations.canales import etiqueta_de_cliente
from src.integrations.telegram import TelegramNotifier, get_telegram_notifier
from src.integrations.whatsapp import (
    WhatsAppClient, WhatsAppError, get_whatsapp_client, get_whatsapp_client_para, normalizar_numero_negocio,
)

from src.routes.anuncios.servicio import AnuncioServicio
from src.routes.gestion.tipos import ESTADOS_EN_MANOS_DEL_DUENO
from src.routes.inmuebles.ruteo import INMUEBLES, VENTAS, RuteoDeAsistente

from .dto import MensajeEntranteDTO
from .factory import get_bot_worker
from .repository import ConversacionRepository, LeadRepository, MensajeRepository
from .worker import BotWorker

logger = logging.getLogger(__name__)


def referencia_web(texto: Optional[str]) -> Optional[str]:
    """La dirección del producto que el cliente estaba viendo en la tienda web, si su mensaje trae «(ref web: …)» (lo agrega
    el botón «Pedir por WhatsApp» de la tienda). None si no la trae."""
    from src.routes.publico.slug import extraer_referencia_web  # perezoso: el bot no necesita cargar la API pública

    return extraer_referencia_web(texto or "")


class WebhookService:
    def __init__(
        self,
        whatsapp_client: Optional[WhatsAppClient] = None,
        conversacion_repo: Optional[ConversacionRepository] = None,
        mensaje_repo: Optional[MensajeRepository] = None,
        lead_repo: Optional[LeadRepository] = None,
        telegram_notifier: Optional[TelegramNotifier] = None,
        bot_worker: Optional[BotWorker] = None,
        anuncio_servicio: Optional[AnuncioServicio] = None,
        ruteo: Optional[RuteoDeAsistente] = None,
    ):
        # Con un cliente fijo (pruebas) se usa siempre ese; si no, el del número al que escribió el cliente.
        self._client_fijo = whatsapp_client
        self._client = whatsapp_client or get_whatsapp_client()
        self._conversaciones = conversacion_repo or ConversacionRepository()
        self._mensajes = mensaje_repo or MensajeRepository()
        self._leads = lead_repo or LeadRepository()
        self._telegram = telegram_notifier or get_telegram_notifier()
        self._bot_worker = bot_worker or get_bot_worker()
        self._anuncios = anuncio_servicio or AnuncioServicio()
        # Módulo «Inmuebles»: quién atiende cada conversación (Victoria o el asistente de propiedades).
        self._ruteo = ruteo or RuteoDeAsistente()

    def procesar_mensaje_entrante(self, dto: MensajeEntranteDTO) -> None:
        """Se llama desde un hilo que el controller dispara DESPUÉS de
        responder 200 a Meta (ver controllers.py) -- nunca debe propagar
        una excepción, no hay nadie esperando una respuesta HTTP acá."""
        try:
            self._procesar(dto)
        except Exception:
            logger.exception("Fallo procesando mensaje de WhatsApp entrante", extra={"wamid": dto.wamid})

    def _procesar(self, dto: MensajeEntranteDTO) -> None:
        # 1. Idempotencia: Meta puede reenviar el mismo webhook si no
        # recibe confirmación a tiempo -- un wamid ya visto no se reprocesa.
        if self._mensajes.existe_por_wamid(dto.wamid):
            logger.info("Mensaje duplicado (wamid ya procesado) -- ignorado", extra={"wamid": dto.wamid})
            return

        # 2 y 3. Conversación: se reutiliza si el cliente ya nos había
        # escrito antes por este canal; si no, se crea junto con su contacto (con detección de anuncio incluida).
        # Módulo «Inmuebles»: una conversación por número del negocio (None = el principal, el de Victoria).
        numero = normalizar_numero_negocio(dto.numero_negocio)
        conversacion = self._conversaciones.obtener_por_canal(dto.canal, dto.id_externo, numero)
        if conversacion is None:
            conversacion = self._crear_conversacion(dto, numero)
        else:
            self._conversaciones.actualizar_timestamp(conversacion["id"])
            if dto.referral:
                self._reasignar_por_anuncio(conversacion, numero, dto.referral.get("source_id"))
            elif conversacion.get("origen") == "directo" and referencia_web(dto.contenido):
                self._marcar_llegada_web(conversacion)

        # 4. Guardar el mensaje del cliente.
        extras = {}
        if dto.media_id:  # solo si trae un archivo (así los repositorios de prueba sin esos campos siguen sirviendo)
            extras = {"media_id": dto.media_id, "media_mime": dto.media_mime, "media_nombre": dto.media_nombre}
        mensaje = self._mensajes.crear(
            conversacion_id=conversacion["id"],
            rol="cliente",
            contenido=dto.contenido,
            tipo=dto.tipo,
            wamid=dto.wamid,
            **extras,
        )

        # 4 bis. Si el mensaje llegó desde un anuncio (Click-to-WhatsApp), se guarda TODO lo que Meta manda del anuncio
        # y se actualiza el origen de la conversación -- también si el cliente ya existía y vuelve por otro anuncio.
        # Va ANTES de encolar la respuesta para que Victoria ya vea el anuncio vigente.
        if dto.referral:
            self._registrar_llegada_por_anuncio(conversacion, mensaje, dto)

        # 5. Marcar como leído -- buena práctica (dos ticks azules), pero
        # best-effort: un fallo acá no debe impedir que se encole la
        # respuesta al cliente.
        try:
            cliente = self._client if (self._client_fijo is not None or numero is None) else get_whatsapp_client_para(numero)
            cliente.marcar_como_leido(dto.wamid)
        except WhatsAppError:
            logger.warning("No se pudo marcar el mensaje como leído", extra={"wamid": dto.wamid}, exc_info=True)

        # 6. Decidir qué encolar -- ver _encolar_respuesta para las 4
        # reglas deterministas (Fase 3.2, Tarea 6): tres de ellas escalan
        # a un humano SIN invocar al LLM siquiera, la última es el caso
        # normal donde Victoria responde.
        self._encolar_respuesta(conversacion, mensaje, dto)

    def _encolar_respuesta(self, conversacion: dict, mensaje: dict, dto: MensajeEntranteDTO) -> None:
        conversacion_id = conversacion["id"]

        # Regla 0: una reacción (👍 sobre un mensaje) queda guardada en la conversación, pero no es una pregunta: no se contesta.
        if dto.tipo == "reaccion":
            return

        # Regla 1: la conversación ya está en manos del dueño -- escalada, o en gestión (ADR-012:
        # intención de compra de un producto propio) --, no se genera ninguna respuesta automática más.
        if conversacion["estado"] in ESTADOS_EN_MANOS_DEL_DUENO:
            return

        # Módulo «Inmuebles»: una conversación de propiedades la contesta el asistente de inmuebles (el worker elige cuál por
        # la conversación). Las reglas de abajo (postventa, comprobante de pago) son de la tienda: no aplican. Con el asistente
        # apagado, pasa al dueño sin respuesta automática.
        if conversacion.get("asistente") == INMUEBLES:
            if not parametros.valor("inmuebles.activo"):
                self._escalar(conversacion, motivo="Mensaje de un interesado en una propiedad (el asistente de inmuebles está apagado)")
                return
            self._bot_worker.encolar(
                conversacion_id=conversacion_id,
                canal=dto.canal,
                id_externo=dto.id_externo,
                modo="ia",
                mensaje_id=mensaje["id"],
                texto_mensaje_cliente=dto.contenido,
            )
            return

        # Regla 2: postventa mínimo -- un contacto con un pedido previo (despachado por Rocketfy, o de un
        # producto propio que el dueño está gestionando) que vuelve a escribir se escala
        # directo, nunca pasa por Victoria (versión mínima del "Flujo 3"
        # de docs/BotPlanifiacion.md -- no el árbol completo de postventa).
        # Desde el módulo de Leads, Victoria ATIENDE por defecto a ese cliente como a un cliente conocido (ve su historial,
        # abre un lead nuevo si quiere comprar otra vez y escala lo de su pedido anterior): esta regla solo rige si el dueño
        # apaga el parámetro «bot.atender_clientes_recurrentes».
        if not parametros.valor("bot.atender_clientes_recurrentes") and self._leads.existe_pedido_previo(
            conversacion["contacto_id"]
        ):
            self._escalar(conversacion, motivo="Cliente con pedido previo escribió de nuevo")
            self._bot_worker.encolar(
                conversacion_id=conversacion_id,
                canal=dto.canal,
                id_externo=dto.id_externo,
                modo="fijo",
                mensaje_id=mensaje["id"],
                texto_fijo=parametros.valor("bot.texto_postventa"),
            )
            return

        # Regla 3: posible comprobante de pago. Con «Que Victoria vea las fotos» encendido (lo normal), la foto pasa a Victoria: ella la
        # ve, la registra como comprobante y el código avisa a una persona SIN dar el pago por confirmado (herramienta
        # registrar_imagen_recibida). Apagado, vuelve a la regla de siempre: se escala directo sin que la IA la mire.
        lead = self._leads.obtener_por_conversacion(conversacion_id)
        if (
            dto.tipo in ("imagen", "documento")
            and lead is not None
            and lead["estado"] == "esperando_pago"
            and not parametros.valor("bot.entender_imagenes")
        ):
            self._escalar(conversacion, motivo="Cliente envió posible comprobante de pago")
            self._bot_worker.encolar(
                conversacion_id=conversacion_id,
                canal=dto.canal,
                id_externo=dto.id_externo,
                modo="fijo",
                mensaje_id=mensaje["id"],
                texto_fijo=parametros.valor("bot.texto_comprobante_recibido"),
            )
            return

        # Regla 4: cualquier otro caso -- Victoria responde.
        self._bot_worker.encolar(
            conversacion_id=conversacion_id,
            canal=dto.canal,
            id_externo=dto.id_externo,
            modo="ia",
            mensaje_id=mensaje["id"],
            texto_mensaje_cliente=dto.contenido,
        )

    def _registrar_llegada_por_anuncio(self, conversacion: Dict[str, Any], mensaje: Dict[str, Any], dto: MensajeEntranteDTO) -> None:
        """Best-effort: guardar los datos del anuncio nunca puede impedir que el cliente reciba respuesta."""
        try:
            resultado = self._anuncios.registrar_llegada(conversacion["id"], mensaje["id"], dto.wamid, dto.referral)
        except Exception:
            logger.exception("No se pudo registrar la llegada por anuncio", extra={"wamid": dto.wamid})
            return
        # Un anuncio vinculado a una PROPIEDAD no es «sin vincular»: lo atiende el asistente de inmuebles y no se vincula a un
        # producto (entrada 0.0.213: el primer cliente de la casa disparó este aviso por error).
        if resultado["anuncio_nuevo"] and conversacion.get("asistente") != "inmuebles":
            datos = resultado["datos"]
            nombre = f"«{datos['titulo']}» " if datos.get("titulo") else ""
            self._telegram.notificar_aviso(
                "📣 Llegó un anuncio nuevo sin vincular",
                f"Anuncio: {nombre}(ID {datos.get('id_anuncio')})\n"
                "Vincúlalo a un producto en la app (Anuncios) para que Victoria sepa de qué hablar sin preguntar.",
            )

    def _escalar(self, conversacion: dict, motivo: str) -> None:
        # marcar_escalada() (no actualizar_estado() genérico) para que
        # también limpie vista_en -- el módulo de Conversaciones del
        # dashboard necesita que CUALQUIER camino de escalado (este
        # determinista, o el de Victoria vía pasar_a_asesor) deje la
        # conversación como "sin revisar" otra vez.
        conversacion_id = conversacion["id"]
        self._conversaciones.marcar_escalada(conversacion_id)
        self._telegram.notificar_escalado(
            conversacion_id,
            etiqueta_de_cliente(conversacion.get("canal"), conversacion.get("id_externo"), conversacion.get("telefono")),
            motivo,
            origen=self._anuncios.describir_origen(conversacion_id),
        )

    def _reasignar_por_anuncio(self, conversacion: dict, numero: Optional[str], id_anuncio: Optional[str]) -> None:
        """El cliente volvió por un anuncio: si es de una propiedad, lo atiende el asistente de inmuebles (y de esa propiedad);
        si es de la tienda y el número es de Victoria, vuelve a Victoria. Best-effort: nunca impide responder."""
        try:
            asistente, inmueble_id = self._ruteo.decidir(numero, id_anuncio)
            if asistente != conversacion.get("asistente", VENTAS) or (inmueble_id and inmueble_id != conversacion.get("inmueble_id")):
                self._conversaciones.fijar_asistente(conversacion["id"], asistente, inmueble_id)
                conversacion["asistente"], conversacion["inmueble_id"] = asistente, inmueble_id
        except Exception:
            logger.exception("No se pudo reasignar el asistente de la conversación %s", conversacion.get("id"))

    def _marcar_llegada_web(self, conversacion: dict) -> None:
        """Un cliente que ya nos había escrito vuelve desde la tienda web (su mensaje trae «(ref web: …)»). Best-effort: si
        falla, el mensaje se procesa igual y la conversación solo queda como «directo»."""
        try:
            self._conversaciones.marcar_llegada_web(conversacion["id"])
            conversacion["origen"] = "tienda_web"
        except Exception:
            logger.exception("No se pudo marcar la llegada desde la tienda web (conversación %s)", conversacion.get("id"))

    def _crear_conversacion(self, dto: MensajeEntranteDTO, numero: Optional[str] = None) -> dict:
        # La presencia de "referral" es la señal de que el cliente llegó desde un anuncio (Click-to-WhatsApp). La
        # ventana gratuita de Meta ya NO se calcula aquí (era «72 h desde el primer mensaje», la regla anterior): se
        # deduce de los mensajes, ver routes/anuncios/ventana.py. Los datos completos del anuncio los guarda
        # `_registrar_llegada_por_anuncio`.
        id_anuncio = dto.referral.get("source_id") if dto.referral else None
        asistente, inmueble_id = self._ruteo.decidir(numero, id_anuncio)
        ruteo = {"numero_negocio": numero, "asistente": asistente, "inmueble_id": inmueble_id}
        if dto.referral:
            return self._conversaciones.crear(
                id_externo=dto.id_externo,
                canal=dto.canal,
                nombre_perfil=dto.nombre_perfil,
                origen="anuncio",
                id_anuncio=id_anuncio,
                ctwa_clid=dto.referral.get("ctwa_clid"),
                **ruteo,
            )
        # Sin anuncio: si el mensaje trae «(ref web: …)», el cliente tocó «Pedir por WhatsApp» en la tienda web.
        origen = "tienda_web" if referencia_web(dto.contenido) else "directo"
        return self._conversaciones.crear(
            id_externo=dto.id_externo, canal=dto.canal, nombre_perfil=dto.nombre_perfil, origen=origen, **ruteo
        )
