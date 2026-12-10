"""
«Seguir mi pedido» (fase F3 de la tienda web): lo que ve el cliente en azoshopec.com/seguimiento/<código>.

Lógica PURA: recibe lo que se leyó de la base y arma la respuesta campo por campo (lista blanca). Se prueba con diccionarios
(tests/unit/routes/publico/test_seguimiento.py).

Qué se muestra y qué NO:
- SÍ: en qué paso va (recibido, preparando, en camino, en la agencia, entregado), los avisos que le importan al cliente
  (novedad, reprogramado, devuelto, cancelado), la transportadora, la guía y el enlace de rastreo, los productos y
  cantidades, el total y cómo paga, el cantón y la provincia, y el NOMBRE DE PILA.
- NO: la dirección, el teléfono, la cédula, el correo, los costos, las notas internas ni el detalle libre de las novedades
  de Rocketfy (puede traer datos del cliente o comentarios del courier). El estado se escribe con NUESTROS textos a partir
  del número de estado de Rocketfy (`status_id`), nunca copiando el texto de Rocketfy.
- Un enlace vence `DIAS_VISIBLE_DESPUES_DE_TERMINAR` días después de entregado o cancelado, y `DIAS_VISIBLE_MAXIMO` días
  después de la compra: un enlace viejo reenviado no muestra nada.
"""
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.config.negocio import NOMBRE_DE_RESPALDO
from src.integrations.rocketfy.constants import RocketfyStatus as S
from src.routes.ventas.origen import CIERRE_MANUAL

DIAS_VISIBLE_DESPUES_DE_TERMINAR = 60
DIAS_VISIBLE_MAXIMO = 180

# Las etapas por las que pasa un pedido, en orden. «en_agencia» solo aparece si el paquete llegó a una agencia.
RECIBIDO, PREPARANDO, EN_CAMINO, EN_AGENCIA, ENTREGADO = "recibido", "preparando", "en_camino", "en_agencia", "entregado"
ORDEN_DE_ETAPAS = (RECIBIDO, PREPARANDO, EN_CAMINO, EN_AGENCIA, ENTREGADO)
_RANGO = {etapa: i for i, etapa in enumerate(ORDEN_DE_ETAPAS)}

# Avisos: algo que el cliente tiene que saber además de la etapa.
NOVEDAD, REPROGRAMADO, DEVUELTO, CANCELADO = "novedad", "reprogramado", "devuelto", "cancelado"

# Estado de Rocketfy -> etapa a la que corresponde (None: no dice nada de la etapa).
_ETAPA_DE_ROCKETFY = {
    S.NUEVO: RECIBIDO,
    S.PENDIENTE_CONFIRMACION: RECIBIDO,
    S.CONFIRMADO_PENDIENTE_PREPARACION: PREPARANDO,
    S.PREPARADO: PREPARANDO,
    S.ENVIADO: EN_CAMINO,
    S.EN_RUTA: EN_CAMINO,
    S.NOVEDAD: EN_CAMINO,
    S.RECOGIDA_EN_AGENCIA: EN_AGENCIA,
    S.ENTREGADO: ENTREGADO,
}
# Estado ACTUAL de Rocketfy -> aviso para el cliente.
_AVISO_DE_ROCKETFY = {
    S.NOVEDAD: NOVEDAD,
    S.APLAZADO: REPROGRAMADO,
    S.DEVUELTO_EN_TRANSITO: DEVUELTO,
    S.DEVUELTO_RECEPCIONADO: DEVUELTO,
    S.RECHAZADO: CANCELADO,
    S.NO_CONFIRMABLE: CANCELADO,
}
# Pedidos de Rocketfy que no son un envío de verdad: no se muestran.
_NO_ES_UN_ENVIO = {S.DUPLICADO, S.CARRITO_ABANDONADO}

TITULOS_DE_ETAPA = {
    RECIBIDO: "Pedido recibido",
    PREPARANDO: "Preparando tu pedido",
    EN_CAMINO: "En camino",
    EN_AGENCIA: "Listo para retirar en la agencia",
    ENTREGADO: "Entregado",
}
# Para los productos propios el dueño coordina la entrega con el cliente por WhatsApp.
TITULOS_DE_ETAPA_PROPIO = {**TITULOS_DE_ETAPA, PREPARANDO: "Coordinando la entrega"}

_RESUMEN = {
    RECIBIDO: ("Recibimos tu pedido", "Lo estamos confirmando para prepararlo."),
    PREPARANDO: ("Estamos preparando tu pedido", "Cuando salga hacia tu ciudad, aquí verás la guía de la transportadora."),
    EN_CAMINO: ("Tu pedido va en camino", "La transportadora lo está llevando a tu ciudad."),
    EN_AGENCIA: ("Tu pedido llegó a la agencia", "Retíralo con tu cédula y el número de guía. Si no se retira a tiempo, regresa."),
    ENTREGADO: ("Tu pedido fue entregado", "¡Gracias por comprar en {negocio}!"),
}
_RESUMEN_PROPIO = {
    **_RESUMEN,
    RECIBIDO: ("Recibimos tu pedido", "Te escribimos por WhatsApp para coordinar la entrega."),
    PREPARANDO: ("Estamos coordinando tu entrega", "Te escribimos por WhatsApp con los detalles."),
}
_AVISOS = {
    NOVEDAD: ("Hubo una novedad con la entrega", "Te vamos a escribir por WhatsApp para resolverla. Si quieres, escríbenos tú primero."),
    REPROGRAMADO: ("La entrega quedó para otra fecha", "Si necesitas cambiar algo, escríbenos por WhatsApp."),
    DEVUELTO: ("Tu paquete no se pudo entregar", "Está regresando a nuestra bodega. Escríbenos por WhatsApp si todavía lo quieres."),
    CANCELADO: ("Pedido cancelado", "Si crees que es un error, escríbenos por WhatsApp."),
}
# Si hay varios envíos con avisos distintos, se muestra el más importante.
_PRIORIDAD_AVISO = (CANCELADO, DEVUELTO, NOVEDAD, REPROGRAMADO)


def _status(valor: Any) -> Optional[int]:
    try:
        return int(valor) if valor is not None else None
    except (TypeError, ValueError):
        return None


def _iso(valor) -> Optional[str]:
    return valor.isoformat() if isinstance(valor, datetime) else None


def _dinero(valor) -> Optional[str]:
    if valor is None:
        return None
    return f"{Decimal(str(valor)):.2f}"


def _https(valor: Any) -> Optional[str]:
    texto = str(valor or "").strip()
    return texto if texto.lower().startswith("https://") and len(texto) <= 500 and " " not in texto else None


# Línea interna que agrega `ventas/repository.py::agregar_pedido_adicional` cuando Rocketfy separa la compra en varios
# pedidos: la API no dice qué productos lleva, así que al cliente se le muestra un texto general, sin el número interno.
PREFIJO_LINEA_PEDIDO_ADICIONAL = "ROCKETFY-"
TEXTO_OTROS_PRODUCTOS = "Otros productos de tu compra"


def _productos(lineas: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    salida, hay_otros = [], False
    for linea in lineas:
        if str(linea.get("producto_sku") or "").startswith(PREFIJO_LINEA_PEDIDO_ADICIONAL):
            hay_otros = True
            continue
        salida.append(
            {
                "nombre": str(linea.get("producto_nombre") or "Producto")[:120],
                "variante": (str(linea["variante"])[:60] if linea.get("variante") else None),
                "cantidad": int(linea.get("cantidad") or 1),
            }
        )
    if hay_otros:
        salida.append({"nombre": TEXTO_OTROS_PRODUCTOS, "variante": None, "cantidad": None})
    return salida


def nombre_de_pila(nombre: Optional[str]) -> Optional[str]:
    """«maría josé PÉREZ» -> «María». Solo el primer nombre: el enlace no muestra el nombre completo."""
    partes = (nombre or "").split()
    if not partes:
        return None
    primero = partes[0][:30]
    return primero[:1].upper() + primero[1:].lower()


def vencido(venta: Dict[str, Any], ahora: datetime) -> bool:
    """True si el enlace ya no muestra nada (pedido terminado hace mucho, o compra muy vieja)."""
    cerrada = venta.get("cerrada_en")
    if isinstance(cerrada, datetime) and ahora - cerrada > timedelta(days=DIAS_VISIBLE_MAXIMO):
        return True
    terminada = venta.get("entregada_en") or venta.get("cancelada_en")
    return isinstance(terminada, datetime) and ahora - terminada > timedelta(days=DIAS_VISIBLE_DESPUES_DE_TERMINAR)


# ---------------------------------------------------------------------------
# Un envío (un pedido de Rocketfy)
# ---------------------------------------------------------------------------
def _fecha(evento: Dict[str, Any]) -> Optional[datetime]:
    return evento.get("event_date") or evento.get("recibido_en")


def armar_envio(pedido: Dict[str, Any], eventos: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Un pedido de Rocketfy visto por el cliente. `eventos`: sus avisos del webhook (cualquier orden). None si no es un envío
    de verdad (duplicado, carrito abandonado)."""
    ordenados = sorted(eventos, key=lambda e: (_fecha(e) is None, _fecha(e) or datetime.min))
    actual = _status(pedido.get("status_id_rocketfy"))
    if actual is None and ordenados:
        actual = _status(ordenados[-1].get("status_id"))
    if actual in _NO_ES_UN_ENVIO:
        return None

    # La etapa más avanzada a la que llegó (los estados de Rocketfy pueden ir y volver: 7 -> 6 -> 7 -> 8), con la primera fecha
    # en que llegó a cada una.
    fechas: Dict[str, datetime] = {}
    for evento in ordenados:
        etapa = _ETAPA_DE_ROCKETFY.get(_status(evento.get("status_id")))
        cuando = _fecha(evento)
        if etapa and cuando and etapa not in fechas:
            fechas[etapa] = cuando
    candidatas = [e for e in fechas] + ([_ETAPA_DE_ROCKETFY[actual]] if actual in _ETAPA_DE_ROCKETFY else [])
    etapa = max(candidatas, key=_RANGO.__getitem__) if candidatas else RECIBIDO
    if actual == S.ENTREGADO:
        etapa = ENTREGADO
    aviso = _AVISO_DE_ROCKETFY.get(actual)

    con_guia = next((e for e in reversed(ordenados) if e.get("tracking_code")), None)
    transportadora = next((e.get("shipping_company") for e in reversed(ordenados) if e.get("shipping_company")), None)
    ultima = _fecha(ordenados[-1]) if ordenados else None
    return {
        "etapa": etapa,
        "aviso": aviso,
        "titulo": _AVISOS[aviso][0] if aviso else TITULOS_DE_ETAPA[etapa],
        "transportadora": str(transportadora)[:60] if transportadora else None,
        "guia": str(con_guia["tracking_code"])[:60] if con_guia else None,
        "url_rastreo": _https(con_guia.get("tracking_url")) if con_guia else None,
        "actualizado_en": _iso(ultima),
        "fechas": fechas,
    }


# ---------------------------------------------------------------------------
# La venta completa
# ---------------------------------------------------------------------------
def _etapa_propia(venta: Dict[str, Any]) -> Tuple[str, Dict[str, datetime]]:
    """Producto propio (el dueño coordina la entrega): recibido -> coordinando -> entregado. Se da por entregado cuando
    Rocketfy no interviene y el pago contra entrega ya se cobró (se cobra al entregar)."""
    fechas: Dict[str, datetime] = {}
    if isinstance(venta.get("cerrada_en"), datetime):
        fechas[RECIBIDO] = venta["cerrada_en"]
    etapa = RECIBIDO
    if venta.get("estado") in ("gestionada", "despachada"):
        etapa = PREPARANDO
        if isinstance(venta.get("gestionada_en"), datetime):
            fechas[PREPARANDO] = venta["gestionada_en"]
    entregada = venta.get("entregada_en")
    if entregada is None and venta.get("metodo_pago") == "contraentrega" and venta.get("cobrada_en") is not None:
        entregada = venta["cobrada_en"]
    if entregada is not None:
        etapa = ENTREGADO
        if isinstance(entregada, datetime):
            fechas[ENTREGADO] = entregada
    return etapa, fechas


def armar_seguimiento(
    venta: Dict[str, Any],
    lineas: Iterable[Dict[str, Any]],
    pedidos: Iterable[Dict[str, Any]],
    eventos_por_pedido: Dict[int, List[Dict[str, Any]]],
    nombre_negocio: str = NOMBRE_DE_RESPALDO,
) -> Dict[str, Any]:
    """La respuesta de `GET /publico/seguimiento/<código>`. Solo los campos de la lista blanca (ver arriba).
    `nombre_negocio`: el de Parámetros → Tu negocio y tu equipo (fase F4; antes estaba escrito aquí)."""
    propio = venta.get("proveedor_cierre") == CIERRE_MANUAL
    envios = []
    if not propio:
        for pedido in pedidos:
            envio = armar_envio(pedido, eventos_por_pedido.get(pedido.get("id_rocketfy"), []) if pedido.get("id_rocketfy") else [])
            if envio is not None:
                envios.append(envio)

    fechas: Dict[str, datetime] = {}
    if isinstance(venta.get("cerrada_en"), datetime):
        fechas[RECIBIDO] = venta["cerrada_en"]
    aviso: Optional[str] = None
    if propio:
        etapa, fechas = _etapa_propia(venta)
    elif envios:
        activos = [e for e in envios if e["aviso"] != CANCELADO] or envios
        # La venta va por el envío MENOS avanzado: «entregado» solo cuando llegaron todos.
        etapa = min((e["etapa"] for e in activos), key=_RANGO.__getitem__)
        for envio in activos:
            for clave, cuando in envio["fechas"].items():
                if clave != RECIBIDO and (clave not in fechas or cuando < fechas[clave]):
                    fechas[clave] = cuando
        avisos = {e["aviso"] for e in envios if e["aviso"]}
        if avisos and all(e["aviso"] == CANCELADO for e in envios):
            aviso = CANCELADO
        else:
            aviso = next((a for a in _PRIORIDAD_AVISO if a in avisos and a != CANCELADO), None)
    else:
        etapa = RECIBIDO
    if venta.get("entregada_en") is not None and aviso is None:
        etapa = ENTREGADO
        if isinstance(venta["entregada_en"], datetime):
            fechas[ENTREGADO] = venta["entregada_en"]  # cuando llegó el ÚLTIMO paquete
    if venta.get("estado") == "cancelada":
        aviso = CANCELADO
    if aviso in (DEVUELTO, CANCELADO) and etapa == ENTREGADO:
        etapa = EN_CAMINO

    titulos = TITULOS_DE_ETAPA_PROPIO if propio else TITULOS_DE_ETAPA
    con_agencia = etapa == EN_AGENCIA or EN_AGENCIA in fechas or any(e["etapa"] == EN_AGENCIA for e in envios)
    pasos = [
        {
            "clave": clave,
            "titulo": titulos[clave],
            "hecho": _RANGO[clave] <= _RANGO[etapa],
            "fecha": _iso(fechas.get(clave)) if _RANGO[clave] <= _RANGO[etapa] else None,
        }
        for clave in ORDEN_DE_ETAPAS
        if clave != EN_AGENCIA or con_agencia
    ]
    if propio:
        pasos = [p for p in pasos if p["clave"] != EN_CAMINO]

    titulo, detalle = _AVISOS[aviso] if aviso else (_RESUMEN_PROPIO if propio else _RESUMEN)[etapa]
    detalle = detalle.replace("{negocio}", nombre_negocio)
    metodo = venta.get("metodo_pago") if venta.get("metodo_pago") in ("contraentrega", "transferencia") else None
    return {
        "etapa": etapa,
        "aviso": aviso,
        "titulo": titulo,
        "detalle": detalle,
        "pasos": pasos,
        "nombre": nombre_de_pila(venta.get("cliente_nombre")),
        "fecha_compra": _iso(venta.get("cerrada_en")),
        "canton": (venta.get("canton") or None),
        "provincia": (venta.get("provincia") or None),
        "productos": _productos(lineas),
        "total": _dinero(venta.get("total")),
        "metodo_pago": metodo,
        # Se recuerda cuánto tener listo solo mientras el pedido no llega ni se canceló.
        "pagar_al_recibir": _dinero(venta.get("total"))
        if metodo == "contraentrega" and etapa != ENTREGADO and aviso not in (CANCELADO, DEVUELTO)
        else None,
        "envios": [
            {
                "numero": i,
                "etapa": e["etapa"],
                "aviso": e["aviso"],
                "titulo": e["titulo"],
                "transportadora": e["transportadora"],
                "guia": e["guia"],
                "url_rastreo": e["url_rastreo"],
                "actualizado_en": e["actualizado_en"],
            }
            for i, e in enumerate(envios, start=1)
        ],
    }
