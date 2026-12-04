"""
El resumen que se le muestra al cliente para que confirme sus datos de envío antes de cerrar la venta (lógica pura).

Lo arma el CÓDIGO con los datos guardados, no Victoria: así lo que el cliente confirma es exactamente lo que se va a
enviar (el total, la dirección…), sin que la IA invente, redondee o cambie algo al redactarlo. El dinero se muestra con
`Decimal`, nunca con `float`.
"""
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from src.routes.ventas.origen import es_de_cierre_manual

from .ubicacion import nombre_para_mostrar

_ETIQUETAS_QUE_FALTAN = (
    ("nombre_cliente", "el nombre del cliente"),
    ("direccion", "la dirección"),
    ("canton", "la ciudad"),
    ("provincia", "la provincia"),
    ("producto_sku", "el producto"),
    ("metodo_pago", "la forma de pago"),
    ("telefono", "el teléfono"),
)

# Modos de `entrega.modo` en los que primero se pregunta la agencia: mientras el cliente no elija su casa, la dirección de la
# casa no se pide (la de la agencia la escribe el asesor). «Agencia primero» es el de fábrica desde la entrada 0.0.187.
MODOS_AGENCIA_PRIMERO = ("agencia_primero", "solo_agencia")

_PAGO = {"contraentrega": "Contra entrega (paga al recibir)", "transferencia": "Transferencia"}


def datos_que_faltan(lead: Dict[str, Any], producto: Optional[Dict[str, Any]], modo_entrega: Optional[str] = None) -> List[str]:
    """Lo que todavía hay que pedirle al cliente antes de poder mostrarle el resumen. Con los modos que preguntan primero la
    agencia (`entrega.modo`, entradas 0.0.179 y 0.0.187) la dirección de la casa no se pide aunque todavía no haya elegido."""
    agencia = lead.get("tipo_entrega") == "agencia" or (
        modo_entrega in MODOS_AGENCIA_PRIMERO and not lead.get("tipo_entrega") and not es_de_cierre_manual(producto)
    )
    # Con retiro en agencia la dirección la escribe el asesor (la de la agencia): no se le pide al cliente.
    faltan = [texto for campo, texto in _ETIQUETAS_QUE_FALTAN if not lead.get(campo) and not (agencia and campo == "direccion")]
    # Entrada 0.0.179: la cédula (para retirar en la agencia) y el celular al que llama Servientrega. El correo es opcional.
    # Un producto propio no va por Servientrega: su dueño pide lo que necesita (ADR-012).
    if not es_de_cierre_manual(producto):
        if not lead.get("cedula"):
            faltan.append("la cédula")
        if not lead.get("telefono_contacto"):
            faltan.append("el celular de contacto (si es este mismo número de WhatsApp, guárdalo como «mismo»)")
    if producto is not None and not producto.get("envio_incluido", True) and lead.get("entrega_opcion_id") is None:
        faltan.append("la opción de entrega")
    return faltan


def _dinero(valor: Any) -> str:
    try:
        return f"${Decimal(str(valor)).quantize(Decimal('0.01'))}"
    except (InvalidOperation, ValueError):
        return str(valor)


def _telefono(telefono: str) -> str:
    """593987654321 -> 0987654321 (como lo escribe un ecuatoriano)."""
    if telefono.startswith("593") and len(telefono) == 12:
        return "0" + telefono[3:]
    return telefono


def texto_de_confirmacion(lead: Dict[str, Any]) -> str:
    cantidad = int(lead.get("cantidad") or 1)
    producto = lead.get("producto_nombre") or lead.get("producto_sku") or ""
    if lead.get("producto_variante"):
        producto = f"{producto} ({lead['producto_variante']})"
    ubicacion = ", ".join(p for p in (nombre_para_mostrar(lead.get("canton")), nombre_para_mostrar(lead.get("provincia"))) if p)

    if lead.get("tipo_entrega") == "agencia":
        lugar = [f"• Retiro en agencia Servientrega: {lead.get('direccion')} — {ubicacion}"]
    else:
        lugar = [f"• Dirección: {lead.get('direccion')} — {ubicacion}"]
    if lead.get("referencia"):
        lugar.append(f"• Referencia: {lead['referencia']}")
    lineas = [
        "Para dejar listo su pedido, ¿me confirma por favor que estos datos están correctos para el envío?",
        "",
        f"• Nombre: {lead.get('nombre_cliente')}",
        *lugar,
        *([f"• Cédula: {lead['cedula']}"] if lead.get("cedula") else []),
        f"• Celular: {lead.get('telefono_contacto') or _telefono(str(lead.get('telefono') or ''))}",
        *([f"• Correo: {lead['correo']}"] if lead.get("correo") else []),
        f"• Producto: {cantidad} × {producto}",
    ]
    if lead.get("entrega_nombre"):
        costo = Decimal(str(lead.get("costo_envio") or 0))
        lineas.append(f"• Entrega: {lead['entrega_nombre']}" + (f" ({_dinero(costo)})" if costo > 0 else ""))
    lineas += [
        f"• Total a pagar: {_dinero(lead.get('total'))}",
        f"• Forma de pago: {_PAGO.get(str(lead.get('metodo_pago')), lead.get('metodo_pago'))}",
    ]
    if lead.get("tipo_entrega") == "agencia":
        lineas.append("Para retirarlo en la agencia lleve su cédula.")
    lineas += [
        "",
        "Si todo está bien, respóndame «sí»; si hay algo que corregir, dígame qué.",
    ]
    return "\n".join(lineas)
