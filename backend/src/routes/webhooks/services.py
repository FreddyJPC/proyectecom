"""
Procesa eventos del webhook de Rocketfy.

Regla de oro (guía del proveedor, sección 4.3/4.4): un fallo interno NUNCA
debe traducirse en una respuesta no-200 al webhook — el presupuesto de error
es de solo 10 fallos acumulados EN TODA LA VIDA de la URL, sin reset. Por
eso procesar_evento() atrapa cualquier excepción y solo loguea; el
controlador ya respondió (o está por responder) 200 en cuanto la
autenticación fue válida.
"""
import logging
import threading
from typing import Callable, Optional

from src.config.parametros import parametros
from src.integrations.rocketfy.constants import RocketfyStatus
from src.notifications import LoggingNotificationChannel, NotificationMessage, NotificationService

from .aviso_agencia import AvisoAgencia, ResultadoAviso
from .repository import WebhookRepository

logger = logging.getLogger(__name__)

# Requerimiento original: avisar al cliente final cuando el paquete está en
# camino ("ten el efectivo listo").
EVENTOS_PARA_CLIENTE = {RocketfyStatus.EN_RUTA}
# Incidencias que ameritan atención del equipo interno, no del cliente.
EVENTOS_PARA_EQUIPO = {RocketfyStatus.NOVEDAD, RocketfyStatus.DEVUELTO_EN_TRANSITO}


class WebhookService:
    def __init__(
        self,
        repo: Optional[WebhookRepository] = None,
        notificador: Optional[NotificationService] = None,
        telegram=None,
        aviso_agencia: Optional[AvisoAgencia] = None,
        ventas=None,
        en_segundo_plano: Optional[Callable[[Callable[[], None]], None]] = None,
    ):
        self._repo = repo or WebhookRepository()
        self._notificador = notificador or NotificationService(LoggingNotificationChannel())
        self._telegram_fijo = telegram
        self._aviso_agencia = aviso_agencia or AvisoAgencia(self._repo)
        self._ventas_fijo = ventas
        # El aviso al cliente llama a Meta: se hace fuera de la respuesta al webhook (Rocketfy exige respuesta en < 10 s).
        self._en_segundo_plano = en_segundo_plano or (lambda tarea: threading.Thread(target=tarea, daemon=True).start())

    def _ventas(self):
        if self._ventas_fijo is None:
            from src.routes.ventas.repository import VentasRepository  # perezoso: evita importar ventas al arrancar el webhook

            self._ventas_fijo = VentasRepository()
        return self._ventas_fijo

    def _telegram(self):
        if self._telegram_fijo is None:
            from src.integrations.telegram import get_telegram_notifier  # perezoso: solo si hay algo que avisar

            self._telegram_fijo = get_telegram_notifier()
        return self._telegram_fijo

    def procesar_evento(self, payload: dict) -> None:
        order_id = payload.get("order_id")
        if not order_id:
            return  # ping de validación de alta (cuerpo vacío) — nada que hacer

        try:
            self._procesar(payload, order_id)
        except Exception:
            logger.exception(
                "Fallo procesando evento de webhook (no se propaga — Rocket ya recibió 200)",
                extra={"order_id": order_id},
            )

    def _procesar(self, payload: dict, order_id: int) -> None:
        status_id = payload.get("status_id")
        event_date = payload.get("event_date")
        shopify_order_id = payload.get("shopify_order_id")

        es_nuevo = self._repo.guardar_evento(
            id_rocketfy=order_id,
            status_id=status_id,
            event_date=event_date,
            shopify_order_id=shopify_order_id,
            payload=payload,
        )
        if not es_nuevo:
            logger.info(
                "Evento duplicado (order_id, status_id, event_date) — ignorado",
                extra={"order_id": order_id},
            )
            return

        self._repo.actualizar_estado_pedido(id_rocketfy=order_id, status_id=status_id)
        self._repo.marcar_procesado(id_rocketfy=order_id, status_id=status_id, event_date=event_date)
        if status_id == RocketfyStatus.ENTREGADO:
            self._marcar_venta_entregada(order_id)
        self._notificar_si_aplica(order_id, status_id, payload)

    def _marcar_venta_entregada(self, order_id: int) -> None:
        """Entrada 0.0.181: la venta pasa a entregada cuando TODOS sus pedidos lo están (antes se quedaba «despachada»)."""
        try:
            self._ventas().marcar_entregada_si_corresponde(order_id)
        except Exception:  # noqa: BLE001 — nunca rompe el webhook
            logger.exception("No se pudo marcar la venta del pedido %s como entregada", order_id)

    def _notificar_si_aplica(self, order_id: int, status_id, payload: dict) -> None:
        try:
            estado = RocketfyStatus(status_id)
        except ValueError:
            logger.info(
                "status_id desconocido (%s) — evento guardado, sin notificación", status_id,
                extra={"order_id": order_id},
            )
            return

        if estado == RocketfyStatus.RECOGIDA_EN_AGENCIA:
            self._en_segundo_plano(lambda: self._paquete_en_agencia(order_id, payload))
            return

        if estado in EVENTOS_PARA_EQUIPO:
            logger.warning(
                "Incidencia en pedido: %s", payload.get("details", ""),
                extra={"order_id": order_id},
            )
            return

        if estado not in EVENTOS_PARA_CLIENTE:
            return

        datos_pedido = self._repo.obtener_datos_pedido(order_id) or {}
        telefono = datos_pedido.get("telefono")
        if not telefono:
            logger.info(
                "No se encontró teléfono local para notificar (pedido no gestionado por nosotros?)",
                extra={"order_id": order_id},
            )
            return

        self._notificador.send(
            NotificationMessage(
                to=telefono,
                template_name="rocketfy_en_ruta",
                components=[{"tipo": "status_name", "valor": payload.get("status_name", "")}],
            )
        )

    def _paquete_en_agencia(self, order_id: int, payload: dict) -> None:
        """El paquete espera en una oficina de Servientrega (estado 23): primero se le avisa al cliente (plantilla de Meta,
        entrada 0.0.181) y después al dueño por Telegram, con el resultado de ese aviso."""
        try:
            resultado = self._aviso_agencia.avisar(order_id, payload)
        except Exception:  # noqa: BLE001
            logger.exception("Fallo inesperado avisando al cliente el paquete en agencia", extra={"order_id": order_id})
            resultado = ResultadoAviso("fallido", "error inesperado del sistema")
        self._avisar_paquete_en_agencia(order_id, resultado)

    def _avisar_paquete_en_agencia(self, order_id: int, resultado: Optional[ResultadoAviso] = None) -> None:
        """Aviso al dueño por Telegram (entrada 0.0.140), con lo que pasó con el aviso al cliente."""
        if not parametros.valor("entrega.avisar_paquete_en_agencia"):
            return
        datos = self._repo.obtener_datos_pedido(order_id) or {}
        cliente = datos.get("nombre_cliente") or "cliente sin nombre"
        telefono = datos.get("telefono") or "sin teléfono"
        lugar = ", ".join(p for p in (datos.get("direccion"), datos.get("canton")) if p)
        try:
            self._telegram().notificar_aviso(
                "📦 Paquete esperando en agencia",
                f"El pedido {order_id} de {cliente} ({telefono}) ya está en la agencia de Servientrega"
                + (f" ({lugar})" if lugar else "")
                + ". "
                + ((resultado.para_el_dueno() if resultado else "") or "Recuérdale retirarlo con su cédula antes de que lo devuelvan."),
            )
        except Exception:  # noqa: BLE001 — un aviso que falla no puede romper el webhook (siempre responde 200)
            logger.warning("No se pudo avisar por Telegram el paquete en agencia", exc_info=True, extra={"order_id": order_id})
