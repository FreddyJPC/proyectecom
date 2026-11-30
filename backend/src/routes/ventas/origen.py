"""
De dónde viene un producto y cuánto cuesta, sea de Rocketfy o propio (ADR-012).

Los productos se leen siempre con las columnas del proveedor (`proveedor_clave`, `proveedor_cierre`),
que salen del JOIN con `proveedores`. Estas funciones aceptan una fila de `productos_bot` ya leída y
son puras: se prueban con diccionarios.
"""
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Optional

PROVEEDOR_ROCKETFY_ID = 1
PROVEEDOR_PROPIO_ID = 2
CLAVE_ROCKETFY = "rocketfy"
CLAVE_PROPIO = "propio"
CIERRE_ROCKETFY = "rocketfy"
CIERRE_MANUAL = "manual"
PREFIJO_SKU_PROPIO = "PROP-"


def es_de_cierre_manual(producto: Optional[Dict[str, Any]]) -> bool:
    """True si la venta de este producto la gestiona el dueño (no se crea un pedido en Rocketfy).
    Una fila sin datos de proveedor se trata como de Rocketfy: es el comportamiento de siempre."""
    return bool(producto) and producto.get("proveedor_cierre") == CIERRE_MANUAL


def es_propio(producto: Optional[Dict[str, Any]]) -> bool:
    return bool(producto) and producto.get("proveedor_clave") == CLAVE_PROPIO


def _decimal(valor: Any) -> Optional[Decimal]:
    if valor is None or valor == "":
        return None
    try:
        return Decimal(str(valor)).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def costo_unitario(producto: Dict[str, Any]) -> Optional[Decimal]:
    """Lo que le cuesta una unidad al dueño: `costo_propio` en un producto propio, `costo_rocketfy` en
    uno de Rocketfy. None si no se conoce."""
    if es_de_cierre_manual(producto):
        return _decimal(producto.get("costo_propio"))
    return _decimal(producto.get("costo_rocketfy"))


def controla_su_stock(producto: Dict[str, Any]) -> bool:
    """True si el stock de este producto lo lleva la propia app (producto propio con control)."""
    return es_de_cierre_manual(producto) and bool(producto.get("controla_stock", True))


def flete_estimado(producto: Dict[str, Any], envio_general: Decimal) -> Decimal:
    """El flete que se resta de la ganancia al calcular precios y margen de este producto.

    - Si el envío se cobra APARTE al cliente, el flete no sale del precio: 0 (la ganancia real de cada
      venta, con lo que se cobró y lo que costó, queda guardada en `ventas`).
    - Si el precio incluye el envío y el dueño anotó el flete de ESTE producto, ese manda (un kit de 4 kg
      no cuesta lo mismo que unos audífonos).
    - Si no anotó nada, el envío estimado general."""
    if not producto.get("envio_incluido", True):
        return Decimal("0.00")
    propio = _decimal(producto.get("costo_flete_estimado"))
    return propio if propio is not None else envio_general


# ---------------------------------------------------------------------------
# Costo logístico por partes y bodegas (entrada 0.0.183)
# ---------------------------------------------------------------------------
CIEN = Decimal("100")
CENTAVO = Decimal("0.01")


def logistica_del_producto(producto: Dict[str, Any], logistica_general: Decimal) -> Decimal:
    """Lo que cobra el proveedor por preparar el pedido (fulfillment + caja), sin IVA.

    - Si el dueño anotó la logística de ESTE producto (p. ej. no lleva caja), esa manda.
    - Un producto propio no pasa por la bodega de Rocketfy: 0 (su envío lo anota el dueño en la ficha).
    - Si no, la de Rocketfy de los Ajustes."""
    propia = _decimal(producto.get("logistica_por_pedido"))
    if propia is not None:
        return propia
    if es_de_cierre_manual(producto):
        return Decimal("0.00")
    return logistica_general


def costo_logistico(producto: Dict[str, Any], ajustes: Any) -> Decimal:
    """Lo que le cuesta al negocio despachar UN pedido de este producto: (envío + logística) más el IVA.

    Es como lo factura Rocketfy: envío de Servientrega + fulfillment + caja + IVA. En un producto propio el IVA no se suma: el
    flete que anotó el dueño es lo que paga, sin una factura de Rocketfy encima. `ajustes` es el `AjustesNegocio` (o algo con
    `envio_estimado`, `logistica_por_pedido` e `iva_logistica_pct`)."""
    envio = flete_estimado(producto, Decimal(str(ajustes.envio_estimado)))
    logistica = logistica_del_producto(producto, Decimal(str(getattr(ajustes, "logistica_por_pedido", 0))))
    base = envio + logistica
    if es_de_cierre_manual(producto):
        return base.quantize(CENTAVO)
    iva = Decimal(str(getattr(ajustes, "iva_logistica_pct", 0)))
    return (base * (CIEN + iva) / CIEN).quantize(CENTAVO)


def bodega_de(producto: Dict[str, Any]) -> str:
    """De qué bodega sale el producto. Rocketfy no deja mezclar bodegas en un pedido: los divide, y cada pedido paga su logística.

    - La que anotó el dueño en la ficha, si la anotó.
    - Un producto propio: «propio» (sale de tu casa).
    - Un producto de Rocketfy: el inicio de su SKU antes del guion (`2067-BOWL-…` → «2067»), que en el catálogo coincide con el
      proveedor dentro de Rocketfy (deducción del 2026-11-30, pendiente confirmarla con Rocketfy, #96).
    - Si el SKU no tiene ese formato, «rocketfy»: no se sabe, se asume la misma. Si en realidad fueran de bodegas distintas,
      Rocketfy rechaza el pedido al crearlo y ese fallo ya pasa la conversación al dueño (no se pierde nada)."""
    anotada = (producto.get("bodega") or "").strip()
    if anotada:
        return anotada
    if es_de_cierre_manual(producto):
        return "propio"
    sku = str(producto.get("sku") or "").strip()
    prefijo = sku.split("-", 1)[0] if "-" in sku else ""
    return prefijo if prefijo.isdigit() else "rocketfy"
