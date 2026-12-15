from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional


@dataclass
class LineaPedidoDTO:
    sku: str
    nombre: str
    cantidad: int


@dataclass
class CrearPedidoInputDTO:
    id_local: int
    nombre_cliente: str
    telefono: str
    direccion: str
    canton: str
    provincia: str
    total: Decimal
    lineas: List[LineaPedidoDTO]
    direccion_2: str = ""
    email: Optional[str] = None
    codigo_postal: Optional[str] = None
    no_contra_entrega: bool = False
    observaciones_transportista: str = ""
    tienda_id: Optional[int] = None
    ip: Optional[str] = None
    latitud: Optional[float] = None
    longitud: Optional[float] = None


@dataclass
class ModificarPedidoInputDTO:
    """Todos opcionales a propósito: /orders/modify solo aplica los campos
    enviados y conserva el resto (sección 8.1 del doc del proveedor). No
    incluye líneas de producto ni total: eso no se puede modificar, hay que
    rechazar y crear un pedido nuevo."""
    nombre_cliente: Optional[str] = None
    email: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    direccion_2: Optional[str] = None
    canton: Optional[str] = None
    provincia: Optional[str] = None
    codigo_postal: Optional[str] = None


@dataclass
class PedidoDTO:
    id_local: int
    id_rocketfy: Optional[int]
    estado_local: str
    status_id_rocketfy: Optional[int]
    mensaje_error: Optional[str]
    creado_en: Optional[str]
    confirmado_en: Optional[str]
    actualizado_en: Optional[str]


@dataclass
class PedidoResumenDTO:
    """Para el listado (Fase 2 - Etapa 2 del frontend): lo mínimo para
    identificar un pedido en una tabla, sin traer todo payload_creacion."""
    id_local: int
    id_rocketfy: Optional[int]
    estado_local: str
    status_id_rocketfy: Optional[int]
    nombre_cliente: str
    telefono: str
    canton: str
    provincia: str
    total: Decimal
    creado_en: Optional[str]
    actualizado_en: Optional[str]


@dataclass
class PedidoDetalleDTO:
    """Vista de detalle: todo lo que se guardó al crear el pedido más el
    estado actual. No incluye historial de eventos del webhook -- eso es
    de la Etapa 3 (Incidencias)."""
    id_local: int
    id_rocketfy: Optional[int]
    estado_local: str
    status_id_rocketfy: Optional[int]
    mensaje_error: Optional[str]
    nombre_cliente: str
    telefono: str
    direccion: str
    direccion_2: str
    canton: str
    provincia: str
    codigo_postal: Optional[str]
    total: Decimal
    no_contra_entrega: bool
    observaciones_transportista: str
    lineas: List[LineaPedidoDTO]
    creado_en: Optional[str]
    confirmado_en: Optional[str]
    actualizado_en: Optional[str]
    # Entrada 0.0.181: el recorrido del paquete (avisos del webhook), la guía, si todavía se puede rechazar, el aviso al
    # cliente «ya está en la agencia» y los otros pedidos de la misma venta.
    guia: Optional[str] = None
    url_rastreo: Optional[str] = None
    transportadora: Optional[str] = None
    puede_rechazar: bool = False
    historial: List[Dict[str, Any]] = field(default_factory=list)
    aviso_agencia_estado: Optional[str] = None
    aviso_agencia_en: Optional[str] = None
    aviso_agencia_detalle: Optional[str] = None
    venta_entregada_en: Optional[str] = None
    # F3: el enlace «Seguir mi pedido» de la venta (None hasta que la tienda nueva tenga su dominio, ver tienda_web.py).
    enlace_seguimiento: Optional[str] = None
    pedidos_de_la_venta: List[Dict[str, Any]] = field(default_factory=list)
    # Entrada 0.0.183: lo que cuesta despachar este pedido — lo real (si el dueño lo copió de Rocketfy) y el estimado.
    costo_logistico_real: Optional[str] = None
    costo_logistico_estimado: Optional[str] = None
