import json
from typing import Optional

from psycopg2.extras import Json

from src.config.database import get_connection


class WebhookRepository:
    @staticmethod
    def guardar_evento(
        id_rocketfy: int,
        status_id: int,
        event_date,
        shopify_order_id,
        payload: dict,
    ) -> bool:
        """Inserta el evento crudo de forma idempotente por
        (id_rocketfy, status_id, event_date) — índice único de
        002_webhook_events_idempotencia.sql. Devuelve True si era nuevo,
        False si ya existía (duplicado — no se reprocesa, ver guía del
        proveedor sección 4.7)."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    insert into webhook_events
                        (id_rocketfy, status_id, event_date, shopify_order_id, payload)
                    values (%s, %s, %s, %s, %s)
                    on conflict (id_rocketfy, status_id, event_date) do nothing
                    """,
                    (
                        id_rocketfy,
                        status_id,
                        event_date,
                        shopify_order_id,
                        Json(payload, dumps=lambda o: json.dumps(o, default=str)),
                    ),
                )
                return cur.rowcount == 1

    @staticmethod
    def actualizar_estado_pedido(id_rocketfy: int, status_id: int) -> None:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "update pedidos set status_id_rocketfy = %s, actualizado_en = now() where id_rocketfy = %s",
                    (status_id, id_rocketfy),
                )

    @staticmethod
    def marcar_procesado(id_rocketfy: int, status_id: int, event_date) -> None:
        """Se llama tras aplicar el evento al pedido local. Deja rastro
        consultable de que ese evento ya fue atendido -- lo necesita el
        futuro dashboard (directriz 17: trazabilidad total visible)."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    update webhook_events set procesado = true, procesado_en = now()
                    where id_rocketfy = %s and status_id = %s and event_date = %s
                    """,
                    (id_rocketfy, status_id, event_date),
                )

    @staticmethod
    def obtener_datos_pedido(id_rocketfy: int) -> Optional[dict]:
        """Datos del cliente (teléfono, nombre) no vienen en el webhook —
        hay que cruzarlos con nuestro propio pedido (ver guía sección 2)."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("select payload_creacion from pedidos where id_rocketfy = %s", (id_rocketfy,))
                row = cur.fetchone()
                return row[0] if row else None

    # ------------------------------------------------------------------
    # Aviso al cliente «tu pedido ya está en la agencia» (migración 041, entrada 0.0.181)
    # ------------------------------------------------------------------
    @staticmethod
    def reservar_aviso_agencia(id_rocketfy: int) -> Optional[dict]:
        """Reserva el aviso de ESE pedido de forma atómica: solo el primero que llega lo consigue (dos avisos del webhook
        seguidos no mandan dos mensajes). Devuelve el pedido con su venta, su conversación y si el contacto pidió que no lo
        contacten; None si el pedido no es nuestro o su aviso ya se reservó antes."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    update pedidos set aviso_agencia_estado = 'reservado', aviso_agencia_en = now()
                    where id_rocketfy = %s and aviso_agencia_estado is null
                    returning id_local, lead_id, payload_creacion
                    """,
                    (id_rocketfy,),
                )
                fila = cur.fetchone()
                if fila is None:
                    return None
                pedido = {"id_local": fila[0], "lead_id": fila[1], "payload": fila[2] or {}}
                if pedido["lead_id"] is None:
                    return pedido
                cur.execute(
                    """
                    select l.nombre_cliente, l.canton, l.direccion, l.tipo_entrega, l.agencia_definida_en,
                           c.id as conversacion_id, c.canal, c.id_externo, c.numero_negocio,
                           coalesce(ct.no_contactar, false) as no_contactar
                    from leads l
                    join conversaciones c on c.id = l.conversacion_id
                    left join contactos ct on ct.id = c.contacto_id
                    where l.id = %s
                    """,
                    (pedido["lead_id"],),
                )
                datos = cur.fetchone()
                if datos is not None:
                    pedido.update(zip([d[0] for d in cur.description], datos))
                return pedido

    @staticmethod
    def marcar_aviso_agencia(id_local: int, estado: str, detalle: Optional[str]) -> None:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "update pedidos set aviso_agencia_estado = %s, aviso_agencia_detalle = %s, aviso_agencia_en = now() "
                    "where id_local = %s",
                    (estado, (detalle or "")[:500] or None, id_local),
                )

    @staticmethod
    def anotar_aviso_en_conversacion(conversacion_id: int, contenido: str, wamid: Optional[str]) -> None:
        """El aviso queda en el chat (rol `bot`, como el seguimiento): el dueño lo ve y, si el cliente contesta, Victoria sabe
        qué se le dijo."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "insert into mensajes (conversacion_id, rol, contenido, tipo, wamid) values (%s, 'bot', %s, 'texto', %s)",
                    (conversacion_id, contenido, wamid),
                )
                cur.execute("update conversaciones set actualizada_en = now() where id = %s", (conversacion_id,))
