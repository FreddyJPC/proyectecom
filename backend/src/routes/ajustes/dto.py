from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class AjustesNegocio:
    """Los números del negocio con los que se calcula el precio (Fase C).

    Los valores por defecto son los de PARTIDA de la propuesta del plan
    (docs/PLAN_GESTION_PRODUCTOS.md, decisión 1) y son lo mismo que trae la
    fila inicial de la migración 015. Mientras `confirmado` sea falso, el dueño
    todavía no los ha revisado: la app lo avisa y no los usa para bloquear.

    Los porcentajes están en porcentaje (25 = 25 %), no como fracción. El
    margen es ganancia / precio de venta (no recargo sobre el costo).
    """

    margen_minimo_pct: Decimal = Decimal("25.00")
    margen_objetivo_pct: Decimal = Decimal("35.00")
    # Envío PROMEDIO de Servientrega, sin IVA (entrada 0.0.183: antes era «envío estimado» y se usaba como el costo total).
    envio_estimado: Decimal = Decimal("5.00")
    otros_costos_fijos: Decimal = Decimal("0.00")
    otros_costos_pct: Decimal = Decimal("0.00")
    redondeo: str = "terminado_99"
    # Entrada 0.0.183: lo que cobra Rocketfy por preparar cada pedido (fulfillment + caja), sin IVA, y el IVA sobre la logística.
    # Valores por defecto en cero para que un objeto viejo (pruebas) siga valiendo lo mismo que antes.
    logistica_por_pedido: Decimal = Decimal("0.00")
    iva_logistica_pct: Decimal = Decimal("0.00")
    # Borradores de IA permitidos por día (propuesta del plan: 20). Cada uno cuesta plata.
    tope_redacciones_dia: int = 20
    # Mensajes de prueba con Victoria permitidos por día (Fase E): cada uno llama a la IA.
    tope_pruebas_dia: int = 100
    confirmado: bool = False
    actualizado_por: Optional[str] = None
    actualizado_en: Optional[str] = None

    @property
    def costo_logistico_pedido(self) -> Decimal:
        """Lo que cuesta despachar un pedido de Rocketfy: (envío + logística) más el IVA. Es el número que va al piso de margen."""
        base = self.envio_estimado + self.logistica_por_pedido
        return (base * (Decimal("100") + self.iva_logistica_pct) / Decimal("100")).quantize(Decimal("0.01"))


@dataclass
class CalibracionEnvioDTO:
    """Lo que sugieren los rechazos de Rocketfy por importe mínimo sobre el
    costo real de envío. Dinero como string con dos decimales."""

    observaciones: int
    minimo: str
    mediana: str
    maximo: str


@dataclass
class AjustesRespuestaDTO:
    margen_minimo_pct: str
    margen_objetivo_pct: str
    envio_estimado: str
    otros_costos_fijos: str
    otros_costos_pct: str
    redondeo: str
    tope_redacciones_dia: int
    tope_pruebas_dia: int
    confirmado: bool
    actualizado_por: Optional[str]
    actualizado_en: Optional[str]
    calibracion_envio: Optional[CalibracionEnvioDTO]
    # Entrada 0.0.183: logística de Rocketfy por pedido, IVA sobre la logística y el total por pedido (envío + logística + IVA).
    logistica_por_pedido: str = "0.00"
    iva_logistica_pct: str = "0.00"
    costo_logistico_pedido: str = "0.00"
