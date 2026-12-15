"""
Orquesta crear + confirmar un pedido en Rocketfy con idempotencia real.

Estados de pedidos.estado_local usados aquí:
  pendiente_creacion -> intento en curso / resultado desconocido (ambiguo)
  error              -> /orders/create falló con respuesta clara (nada se
                        creó en Rocketfy, seguro reintentar)
  incompleto         -> se creó pero products_stock no trae todas las líneas
  creado             -> creado en Rocketfy, aún no confirmado
  confirmado         -> /orders/confirm exitoso

Ver PROGRESS.md sección "Plan de Desarrollo — Etapa 3" y el doc del
proveedor, secciones 4 y 5, para la lógica de negocio que esto traduce.
"""
import json
import logging
from dataclasses import asdict
from decimal import Decimal
from typing import Optional

from src.catalogs.ecuador_locations import EcuadorLocationsCatalog, get_catalog
from src.integrations.rocketfy import RECAUDO_MINIMO_CONTRAENTREGA, RocketfyBusinessError, RocketfyClient
from src.integrations.tienda_web import enlace_de_seguimiento

from .dto import (
    CrearPedidoInputDTO,
    LineaPedidoDTO,
    ModificarPedidoInputDTO,
    PedidoDetalleDTO,
    PedidoDTO,
    PedidoResumenDTO,
)
from .exceptions import (
    PedidoEnEstadoAmbiguoError,
    PedidoIncompletoError,
    PedidoNoEncontradoError,
    PedidoNoRechazableError,
    PedidoSinIdRocketfyError,
    RecaudoMinimoNoAlcanzadoError,
    UbicacionNoResueltaError,
)
from .repository import PedidoRepository

_MAPEO_CAMPOS_MODIFICACION_ROCKETFY = {
    "nombre_cliente": "name",
    "email": "email",
    "telefono": "phone",
    "direccion": "address",
    "direccion_2": "address_2",
    "canton": "city",
    "provincia": "province",
    "codigo_postal": "zip",
}

logger = logging.getLogger(__name__)

# Estados de Rocketfy en los que el pedido todavía se puede rechazar por sistema (entrada 0.0.181). Desde «Preparado» (4) la
# guía ya puede imprimirse y Rocketfy responde «No es posible rechazar un pedido con etiqueta YA IMPRESA»; desde ahí la
# cancelación va por soporte. None = todavía no llegó ningún aviso del webhook.
ESTADOS_QUE_SE_PUEDEN_RECHAZAR = frozenset({None, 1, 2, 11, 12, 14})


def se_puede_rechazar(fila: dict) -> bool:
    return (
        fila.get("id_rocketfy") is not None
        and fila.get("estado_local") != "rechazado"
        and fila.get("status_id_rocketfy") in ESTADOS_QUE_SE_PUEDEN_RECHAZAR
    )


def _iso(valor) -> Optional[str]:
    if valor is None:
        return None
    return valor.isoformat() if hasattr(valor, "isoformat") else str(valor)


class PedidoService:
    def __init__(
        self,
        client: RocketfyClient,
        catalogo: Optional[EcuadorLocationsCatalog] = None,
        repo: Optional[PedidoRepository] = None,
    ):
        self._client = client
        self._catalogo = catalogo or get_catalog()
        self._repo = repo or PedidoRepository()

    def crear_y_confirmar(self, dto: CrearPedidoInputDTO) -> PedidoDTO:
        existente = self._repo.obtener(dto.id_local)

        if existente and existente["estado_local"] == "confirmado":
            logger.info("Pedido ya confirmado, no-op idempotente", extra={"order_id": dto.id_local})
            return self._to_dto(existente)

        if existente and existente["estado_local"] == "pendiente_creacion":
            raise PedidoEnEstadoAmbiguoError(
                f"El pedido {dto.id_local} quedó en un estado ambiguo en un intento "
                "anterior (no se sabe si Rocketfy llegó a crearlo). No se reintenta "
                "automáticamente — ver PedidoEnEstadoAmbiguoError."
            )

        reintentable = existente is None or (
            existente["estado_local"] == "error" and existente["id_rocketfy"] is None
        )
        if reintentable:
            if self._catalogo.resolver(dto.provincia, dto.canton) is None:
                raise UbicacionNoResueltaError(
                    f"'{dto.canton}' / '{dto.provincia}' no existe en el catálogo de Rocketfy."
                )
            if not dto.no_contra_entrega and dto.total < RECAUDO_MINIMO_CONTRAENTREGA:
                raise RecaudoMinimoNoAlcanzadoError(
                    f"El pedido {dto.id_local} es contraentrega y su total (${dto.total}) "
                    f"es menor al recaudo mínimo que exige Rocketfy para confirmarlo "
                    f"(${RECAUDO_MINIMO_CONTRAENTREGA}). Márquelo como prepagado "
                    "(no_contra_entrega=true) si el cliente ya pagó, o ajuste el monto."
                )
            self._repo.upsert_pendiente(dto.id_local, asdict(dto))
            existente = self._crear_en_rocketfy(dto)

        if existente["estado_local"] == "incompleto":
            raise PedidoIncompletoError(
                f"El pedido {dto.id_local} (id_rocketfy={existente['id_rocketfy']}) quedó con "
                "líneas incompletas en Rocketfy. Revisar manualmente antes de confirmar."
            )

        return self._confirmar_en_rocketfy(existente)

    def _crear_en_rocketfy(self, dto: CrearPedidoInputDTO) -> dict:
        payload = self._construir_payload(dto)
        try:
            respuesta = self._client.crear_pedido(payload)
        except RocketfyBusinessError as exc:
            # Respuesta clara de Rocketfy (p.ej. 405): "la transacción se
            # revierte por completo" según el doc -> seguro marcar 'error'
            # y permitir reintento limpio la próxima vez.
            self._repo.marcar_error_creacion(dto.id_local, exc.message)
            logger.error(
                "Fallo definitivo creando pedido en Rocketfy: %s", exc.message,
                extra={"order_id": dto.id_local},
            )
            raise
        # RocketfyRequestError (red/timeout) se propaga SIN tocar el estado:
        # queda en 'pendiente_creacion' (ambiguo) a propósito.

        id_rocketfy = respuesta["id"]
        products_stock = respuesta.get("products_stock", [])
        skus_simples = {linea.sku for linea in dto.lineas}
        completo = len(products_stock) >= len(skus_simples)
        estado = "creado" if completo else "incompleto"

        if not completo:
            logger.warning(
                "products_stock incompleto (%d/%d): posible SKU inexistente descartado en silencio",
                len(products_stock), len(skus_simples),
                extra={"order_id": dto.id_local, "id_rocketfy": id_rocketfy},
            )

        self._repo.marcar_creado(dto.id_local, id_rocketfy, estado)
        logger.info(
            "Pedido creado en Rocketfy", extra={"order_id": dto.id_local, "id_rocketfy": id_rocketfy}
        )
        return self._repo.obtener(dto.id_local)

    def _confirmar_en_rocketfy(self, existente: dict) -> PedidoDTO:
        id_local = existente["id_local"]
        try:
            self._client.confirmar_pedido(order_id=existente["id_rocketfy"])
        except RocketfyBusinessError as exc:
            # Errores de negocio en confirm son mayormente accionables (sin
            # cobertura, cantón no resuelto, saldo insuficiente...) — se
            # guarda el mensaje pero el pedido SIGUE en 'creado' (no se
            # marca como rechazado), porque el flujo recomendado por el
            # proveedor es corregir y reintentar confirmar, no recrear.
            self._repo.marcar_error_confirmacion(id_local, exc.message)
            logger.warning(
                "Confirmación rechazada por Rocketfy: %s", exc.message,
                extra={"order_id": id_local, "id_rocketfy": existente["id_rocketfy"]},
            )
            raise

        self._repo.marcar_confirmado(id_local)
        logger.info(
            "Pedido confirmado en Rocketfy",
            extra={"order_id": id_local, "id_rocketfy": existente["id_rocketfy"]},
        )
        return self._to_dto(self._repo.obtener(id_local))

    def modificar(self, id_local: int, cambios: ModificarPedidoInputDTO) -> PedidoDTO:
        """POST /orders/modify (Requerimiento 5). Solo valida localmente lo
        que es CIERTO de antemano (que exista y tenga id_rocketfy) — el
        resto de las reglas de negocio (estado del pedido en Rocketfy) las
        arbitra Rocketfy mismo, nunca las replicamos a ciegas localmente."""
        existente = self._repo.obtener(id_local)
        if existente is None:
            raise PedidoNoEncontradoError(f"No existe un pedido local con id_local={id_local}.")
        if existente["id_rocketfy"] is None:
            raise PedidoSinIdRocketfyError(
                f"El pedido {id_local} no tiene id_rocketfy asignado (estado_local="
                f"{existente['estado_local']}) — no se puede modificar en Rocketfy todavía."
            )

        # Si se cambia cantón o provincia, validar la combinación resultante
        # ANTES de enviar: el doc advierte que /orders/modify solo actualiza
        # el texto, no valida contra el catálogo — un cantón mal escrito
        # volverá a bloquear la confirmación más tarde si no lo atajamos aquí.
        if cambios.canton is not None or cambios.provincia is not None:
            actual = existente["payload_creacion"] or {}
            canton_final = cambios.canton or actual.get("canton")
            provincia_final = cambios.provincia or actual.get("provincia")
            if self._catalogo.resolver(provincia_final, canton_final) is None:
                raise UbicacionNoResueltaError(
                    f"'{canton_final}' / '{provincia_final}' no existe en el catálogo de Rocketfy."
                )

        payload = self._construir_payload_modificacion(existente["id_rocketfy"], cambios)
        self._client.modificar_pedido(payload)

        campos_cambiados = {k: v for k, v in asdict(cambios).items() if v is not None}
        self._repo.actualizar_datos_contacto(id_local, campos_cambiados)
        logger.info("Pedido modificado en Rocketfy", extra={"order_id": id_local, "id_rocketfy": existente["id_rocketfy"]})
        return self._to_dto(self._repo.obtener(id_local))

    def rechazar(self, id_local: int) -> PedidoDTO:
        """POST /orders/reject (Requerimiento 5). Posible hasta que se
        imprime la guía — a partir de ahí Rocketfy responde con un
        RocketfyBusinessError explícito que simplemente se propaga."""
        existente = self._repo.obtener(id_local)
        if existente is None:
            raise PedidoNoEncontradoError(f"No existe un pedido local con id_local={id_local}.")
        if existente["id_rocketfy"] is None:
            raise PedidoSinIdRocketfyError(
                f"El pedido {id_local} no tiene id_rocketfy asignado — no hay nada que rechazar en Rocketfy."
            )
        if not se_puede_rechazar(existente):
            raise PedidoNoRechazableError(
                "Este pedido ya avanzó en Rocketfy (preparado o enviado): ya no se puede rechazar por sistema. Para cancelarlo, "
                "escríbele al soporte de Rocketfy."
            )

        self._client.rechazar_pedido(existente["id_rocketfy"])
        self._repo.marcar_rechazado(id_local)
        logger.info("Pedido rechazado en Rocketfy", extra={"order_id": id_local, "id_rocketfy": existente["id_rocketfy"]})
        return self._to_dto(self._repo.obtener(id_local))

    def listar(self, estado: Optional[str] = None, page: int = 1, page_size: int = 20) -> dict:
        """Requerimiento del dashboard (Fase 2 - Etapa 2). Solo lee de
        nuestra propia base -- no llama a Rocketfy, por eso no hace falta
        manejar sus excepciones acá."""
        offset = (page - 1) * page_size
        filas = self._repo.listar(estado=estado, limit=page_size, offset=offset)
        return {
            "items": [self._to_resumen_dto(fila) for fila in filas],
            "total": self._repo.contar(estado=estado),
            "page": page,
            "page_size": page_size,
        }

    def obtener_detalle(self, id_local: int) -> PedidoDetalleDTO:
        fila = self._repo.obtener(id_local)
        if fila is None:
            raise PedidoNoEncontradoError(f"No existe un pedido local con id_local={id_local}.")
        detalle = self._to_detalle_dto(fila)
        self._completar_envio(detalle)
        return detalle

    def _completar_envio(self, detalle: PedidoDetalleDTO) -> None:
        """Entrada 0.0.181: el recorrido del paquete con la guía (de los avisos del webhook), el aviso al cliente y los otros
        pedidos de la misma venta. Solo lee de nuestra base."""
        if detalle.id_rocketfy is not None:
            eventos = self._repo.historial(detalle.id_rocketfy)
            detalle.historial = [
                {
                    "status_id": e["status_id"],
                    "estado": (e.get("payload") or {}).get("status_name"),
                    "detalle": (e.get("payload") or {}).get("details") or None,
                    "fecha": _iso(e.get("event_date") or e.get("recibido_en")),
                }
                for e in eventos
            ]
            con_guia = next((e["payload"] for e in eventos if (e.get("payload") or {}).get("tracking_code")), None)
            if con_guia:
                detalle.guia = str(con_guia["tracking_code"])
                detalle.url_rastreo = con_guia.get("tracking_url") or None
            detalle.transportadora = next(
                ((e.get("payload") or {}).get("shipping_company") for e in eventos if (e.get("payload") or {}).get("shipping_company")),
                None,
            )
        aviso = self._repo.datos_del_aviso(detalle.id_local) or {}
        if aviso.get("costo_logistico_real") is not None:
            detalle.costo_logistico_real = f"{Decimal(str(aviso['costo_logistico_real'])):.2f}"
        detalle.costo_logistico_estimado = self._costo_logistico_estimado()
        detalle.aviso_agencia_estado = aviso.get("aviso_agencia_estado")
        detalle.aviso_agencia_en = _iso(aviso.get("aviso_agencia_en"))
        detalle.aviso_agencia_detalle = aviso.get("aviso_agencia_detalle")
        detalle.venta_entregada_en = _iso(aviso.get("entregada_en"))
        detalle.enlace_seguimiento = enlace_de_seguimiento(aviso.get("codigo_seguimiento"))
        if aviso.get("lead_id"):
            detalle.pedidos_de_la_venta = [
                {
                    "id_local": p["id_local"],
                    "id_rocketfy": p["id_rocketfy"],
                    "status_id_rocketfy": p["status_id_rocketfy"],
                    "total": (p.get("payload_creacion") or {}).get("total"),
                }
                for p in self._repo.de_la_venta(aviso["lead_id"])
                if p["id_local"] != detalle.id_local
            ]

    @staticmethod
    def _costo_logistico_estimado() -> Optional[str]:
        """Lo que cuesta despachar un pedido de Rocketfy según los Ajustes (envío + logística + IVA). None si no se puede leer."""
        try:
            from src.routes.ajustes.services import AjustesService

            return f"{AjustesService().obtener_ajustes().costo_logistico_pedido:.2f}"
        except Exception:  # noqa: BLE001 — un dato de apoyo: el detalle se muestra igual
            logger.warning("No se pudo leer el costo logístico estimado", exc_info=True)
            return None

    def guardar_logistica_real(self, id_local: int, valor) -> PedidoDetalleDTO:
        """Entrada 0.0.183: el dueño copia de Rocketfy lo que costó despachar este pedido; la venta recalcula su ganancia con eso."""
        fila = self._repo.guardar_logistica_real(id_local, valor)
        if fila is None:
            raise PedidoNoEncontradoError(f"No existe un pedido local con id_local={id_local}.")
        if fila.get("lead_id"):
            try:
                from src.routes.ventas.servicio import VentasService

                VentasService().recalcular_logistica(fila["lead_id"])
            except Exception:  # noqa: BLE001 — el dato ya quedó guardado; la venta se recalcula la próxima vez
                logger.exception("Logística real guardada pero no se pudo recalcular la venta del pedido %s", id_local)
        return self.obtener_detalle(id_local)

    @staticmethod
    def _to_resumen_dto(row: dict) -> PedidoResumenDTO:
        payload = row["payload_creacion"] or {}
        return PedidoResumenDTO(
            id_local=row["id_local"],
            id_rocketfy=row["id_rocketfy"],
            estado_local=row["estado_local"],
            status_id_rocketfy=row["status_id_rocketfy"],
            nombre_cliente=payload.get("nombre_cliente", ""),
            telefono=payload.get("telefono", ""),
            canton=payload.get("canton", ""),
            provincia=payload.get("provincia", ""),
            total=Decimal(payload.get("total") or "0"),
            creado_en=row["creado_en"].isoformat() if row["creado_en"] else None,
            actualizado_en=row["actualizado_en"].isoformat() if row["actualizado_en"] else None,
        )

    @staticmethod
    def _to_detalle_dto(row: dict) -> PedidoDetalleDTO:
        payload = row["payload_creacion"] or {}
        return PedidoDetalleDTO(
            id_local=row["id_local"],
            id_rocketfy=row["id_rocketfy"],
            estado_local=row["estado_local"],
            status_id_rocketfy=row["status_id_rocketfy"],
            mensaje_error=row["mensaje_error"],
            nombre_cliente=payload.get("nombre_cliente", ""),
            telefono=payload.get("telefono", ""),
            direccion=payload.get("direccion", ""),
            direccion_2=payload.get("direccion_2", ""),
            canton=payload.get("canton", ""),
            provincia=payload.get("provincia", ""),
            codigo_postal=payload.get("codigo_postal"),
            total=Decimal(payload.get("total") or "0"),
            no_contra_entrega=payload.get("no_contra_entrega", False),
            observaciones_transportista=payload.get("observaciones_transportista", ""),
            lineas=[LineaPedidoDTO(**linea) for linea in payload.get("lineas", [])],
            creado_en=row["creado_en"].isoformat() if row["creado_en"] else None,
            confirmado_en=row["confirmado_en"].isoformat() if row["confirmado_en"] else None,
            actualizado_en=row["actualizado_en"].isoformat() if row["actualizado_en"] else None,
            puede_rechazar=se_puede_rechazar(row),
        )

    @staticmethod
    def _construir_payload_modificacion(id_rocketfy: int, cambios: ModificarPedidoInputDTO) -> dict:
        payload = {"order_id": id_rocketfy}
        for campo_interno, campo_rocketfy in _MAPEO_CAMPOS_MODIFICACION_ROCKETFY.items():
            valor = getattr(cambios, campo_interno)
            if valor is not None:
                payload[campo_rocketfy] = valor
        return payload

    @staticmethod
    def _construir_payload(dto: CrearPedidoInputDTO) -> dict:
        payload = {
            "id": dto.id_local,
            "name": dto.nombre_cliente,
            "phone": dto.telefono,
            "address": dto.direccion,
            "address_2": dto.direccion_2,
            "city": dto.canton,
            "province": dto.provincia,
            # Decimal -> string decimal con dos cifras: el proveedor advierte
            # no tratar los importes como número en coma flotante.
            "total": f"{dto.total:.2f}",
            "order_details": json.dumps(
                [{"sku": l.sku, "name": l.nombre, "quantity": l.cantidad} for l in dto.lineas]
            ),
            "not_COD": 1 if dto.no_contra_entrega else 0,
            # Enviar siempre, aunque sea "": si se omite, Rocketfy rellena
            # con un texto por defecto heredado que no aplica a Ecuador.
            "carrier_observations": dto.observaciones_transportista,
        }
        opcionales = {
            "email": dto.email,
            "zip": dto.codigo_postal,
            "store_id": dto.tienda_id,
            "ip": dto.ip,
            "latitude": dto.latitud,
            "longitude": dto.longitud,
        }
        payload.update({k: v for k, v in opcionales.items() if v is not None})
        return payload

    @staticmethod
    def _to_dto(row: dict) -> PedidoDTO:
        return PedidoDTO(
            id_local=row["id_local"],
            id_rocketfy=row["id_rocketfy"],
            estado_local=row["estado_local"],
            status_id_rocketfy=row["status_id_rocketfy"],
            mensaje_error=row["mensaje_error"],
            creado_en=row["creado_en"].isoformat() if row["creado_en"] else None,
            confirmado_en=row["confirmado_en"].isoformat() if row["confirmado_en"] else None,
            actualizado_en=row["actualizado_en"].isoformat() if row["actualizado_en"] else None,
        )
