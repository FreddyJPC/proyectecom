"""
Registro de ventas (ADR-012): el paso que une «se cerró una venta» con «queda guardada con sus números».

Dos entradas, una por cada forma de cerrar:
  - `registrar_venta_rocketfy`: el pedido YA se creó en Rocketfy. Guardar la foto de la venta es un extra
    para los reportes: si falla, se registra el error y nada se deshace (el pedido real manda).
  - `cerrar_manual`: producto propio. Aquí guardar la venta ES el cierre, así que si falla, falla el cierre
    (y la conversación se pasa a una persona).
"""
import logging
from decimal import Decimal
from typing import Any, Dict, Optional

from src.routes.ajustes.services import AjustesService

from .reglas import acciones_disponibles
from .repository import VentasRepository
from .snapshot import armar_venta, armar_venta_cotizada

logger = logging.getLogger(__name__)

LARGO_MAXIMO_TEXTO = 500


def _texto(valor: Optional[str]) -> Optional[str]:
    return (valor or "").strip()[:LARGO_MAXIMO_TEXTO] or None


def _iso(valor) -> Optional[str]:
    return valor.isoformat() if valor else None


class VentasService:
    def __init__(self, repo=None, ajustes_service=None):
        self._repo = repo or VentasRepository()
        self._ajustes = ajustes_service or AjustesService()

    def _envio_general(self):
        """Los Ajustes del negocio, para calcular lo que cuesta despachar cada pedido (envío + logística + IVA, entrada 0.0.183)."""
        try:
            return self._ajustes.obtener_ajustes()
        except Exception:
            logger.exception("No se pudieron leer los ajustes; se usa 0 de envío en la foto de la venta")
            return Decimal("0.00")

    def costo_logistico_pedido(self) -> Decimal:
        """Lo que cuesta despachar un pedido de Rocketfy según los Ajustes (0 si no se pueden leer)."""
        ajustes = self._envio_general()
        return ajustes if isinstance(ajustes, Decimal) else ajustes.costo_logistico_pedido

    def _armar(self, lead, producto, conversacion, entrega, estado: str, productos: Optional[Dict[str, Dict[str, Any]]]):
        """Con la cotización guardada en el lead (ADR-017) la foto lleva todas las líneas y los descuentos; sin ella, como siempre."""
        if lead.get("cotizacion") and productos is not None:
            return armar_venta_cotizada(lead, lead["cotizacion"], productos, producto, conversacion, entrega, estado, self._envio_general())
        return armar_venta(lead, producto, conversacion, entrega, estado, self._envio_general())

    def registrar_venta_rocketfy(
        self,
        lead: Dict[str, Any],
        producto: Dict[str, Any],
        conversacion: Optional[Dict[str, Any]],
        entrega: Optional[Dict[str, Any]],
        productos: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> None:
        try:
            venta, lineas = self._armar(lead, producto, conversacion, entrega, "despachada", productos)
            self._repo.registrar(venta, lineas)
        except Exception:
            logger.exception(
                "No se pudo guardar la venta del lead %s en `ventas` (el pedido de Rocketfy YA se creó; solo falta el registro)",
                lead.get("id"),
            )

    def agregar_pedido_adicional(self, lead_id: int, id_rocketfy: int, total: Decimal) -> bool:
        """Otro pedido de Rocketfy de la misma venta (entrada 0.0.181): ver `VentasRepository.agregar_pedido_adicional`. Desde la
        entrada 0.0.183 también suma su despacho al costo de la venta (cada pedido paga su logística)."""
        agregado = self._repo.agregar_pedido_adicional(lead_id, id_rocketfy, total)
        self.recalcular_logistica(lead_id)
        return agregado

    def recalcular_logistica(self, lead_id: int) -> bool:
        """El costo de despachar la venta según sus pedidos (reales o estimados). Ver `VentasRepository.recalcular_logistica`."""
        return self._repo.recalcular_logistica(lead_id, self.costo_logistico_pedido())

    def cerrar_manual(
        self,
        lead: Dict[str, Any],
        producto: Dict[str, Any],
        conversacion: Optional[Dict[str, Any]],
        entrega: Optional[Dict[str, Any]],
        controla_stock: bool,
        detalle_solicitud: str,
        productos: Optional[Dict[str, Dict[str, Any]]] = None,
        controla_por_sku: Optional[Dict[str, bool]] = None,
    ) -> Dict[str, Any]:
        venta, lineas = self._armar(lead, producto, conversacion, entrega, "por_gestionar", productos)
        if controla_por_sku is None:
            return self._repo.cerrar_manual(
                venta, lineas, producto["sku"], int(lead.get("cantidad") or 1), controla_stock, detalle_solicitud
            )
        return self._repo.cerrar_manual(
            venta, lineas, producto["sku"], int(lead.get("cantidad") or 1), controla_stock, detalle_solicitud,
            controla_por_sku=controla_por_sku,
        )

    # -- Lo que hace el dueño después de cerrar (ver `reglas.py`) -------------------------------
    def cobrar(self, venta_id: int, usuario: Optional[str], nota: Optional[str]) -> Dict[str, Any]:
        return self._a_dto(self._repo.cobrar(venta_id, usuario, _texto(nota)))

    def deshacer_cobro(self, venta_id: int) -> Dict[str, Any]:
        return self._a_dto(self._repo.deshacer_cobro(venta_id))

    def cancelar(self, venta_id: int, usuario: Optional[str], motivo: Optional[str]) -> Dict[str, Any]:
        return self._a_dto(self._repo.cancelar(venta_id, usuario, _texto(motivo)))

    @staticmethod
    def _a_dto(venta: Dict[str, Any]) -> Dict[str, Any]:
        total = venta.get("total")
        return {
            "id": venta["id"],
            "estado": venta["estado"],
            "total": f"{total:.2f}" if total is not None else None,
            "cobrada": venta.get("cobrada_en") is not None,
            "cobrada_en": _iso(venta.get("cobrada_en")),
            "cobrada_por": venta.get("cobrada_por"),
            "nota_cobro": venta.get("nota_cobro"),
            "cancelada_en": _iso(venta.get("cancelada_en")),
            "cancelada_por": venta.get("cancelada_por"),
            "motivo_cancelacion": venta.get("motivo_cancelacion"),
            "stock_devuelto": venta.get("stock_devuelto", 0),
            "producto_sigue_agotado": bool(venta.get("producto_sigue_agotado", False)),
            **acciones_disponibles(venta),
        }
