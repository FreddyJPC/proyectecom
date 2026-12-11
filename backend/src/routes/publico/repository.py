"""
Lecturas de la API pública de la tienda web (fase F1). SOLO lectura y SOLO de lo publicado en la web.

Regla de oro: aquí se leen algunas columnas internas que hacen falta para CALCULAR (estado, stock, proveedor, reglas de
transferencia), pero la respuesta la arma `servicio.py` campo por campo con una lista blanca. Nunca se lee el costo, las
notas internas, los temas que no se responden ni las reglas de regateo: no salen de la base porque no se piden.
"""
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.config.database import get_connection

# Estados en los que un producto publicado se ve en la web: activo (se vende) y agotado (se muestra «Agotado»).
# Borrador, listo, pausado y archivado no se ven aunque tengan el interruptor encendido.
ESTADOS_VISIBLES = ("activo", "agotado")

_COLUMNAS_TARJETA = (
    "p.id, p.sku, p.web_slug, p.nombre, p.precio, p.estado, p.stock_ultimo, p.controla_stock, "
    "p.transferencia_tipo, p.transferencia_valor, p.max_unidades_por_pedido, p.envio_incluido, "
    "p.web_destacado, p.web_orden, p.publicado_en, p.actualizado_en, "
    "pr.cierre as proveedor_cierre, c.slug as categoria_slug, c.nombre as categoria_nombre"
)
_COLUMNAS_FICHA = (
    _COLUMNAS_TARJETA + ", p.descripcion, p.variantes, p.preguntas_frecuentes, p.tiempo_entrega, "
    "p.metodos_pago_aceptados, p.envio_gratis_desde_unidades, p.envio_gratis_desde_monto"
)
# La categoría solo se muestra si está activa y visible en la web; si no, el producto sale sin categoría.
_DESDE = (
    "from productos_bot p join proveedores pr on pr.id = p.proveedor_id "
    "left join categorias_producto c on c.id = p.categoria_id and c.activo and c.web_visible"
)
_PUBLICADO = "p.web_publicado and p.estado = any(%s)"

ORDENES = {
    "destacados": "p.web_destacado desc, p.web_orden asc nulls last, p.publicado_en desc nulls last, p.id desc",
    "nuevos": "p.publicado_en desc nulls last, p.id desc",
    "precio_asc": "p.precio asc, p.id desc",
    "precio_desc": "p.precio desc, p.id desc",
}


def _filas(cur) -> List[Dict[str, Any]]:
    columnas = [d[0] for d in cur.description]
    return [dict(zip(columnas, fila)) for fila in cur.fetchall()]


def _escapar_like(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# Búsqueda sin tildes: quien escribe «lampara» en el celular encuentra «Lámpara». Se aplica la MISMA tabla en la base
# (translate de Postgres) y en lo que escribió el cliente, sin depender de la extensión unaccent ni del idioma de la base.
_CON_TILDE = "ÁÉÍÓÚÀÈÌÒÙÄËÏÖÜÂÊÎÔÛÑáéíóúàèìòùäëïöüâêîôûñ"
_SIN_TILDE = "aeiouaeiouaeiouaeiounaeiouaeiouaeiouaeioun"
_TABLA_SIN_TILDE = str.maketrans(_CON_TILDE, _SIN_TILDE)
MAX_PALABRAS_BUSQUEDA = 6


def sin_tildes(texto: str) -> str:
    """«Lámpara Ñandú» -> «lampara nandu»: minúsculas y sin tildes, diéresis ni eñes."""
    return texto.translate(_TABLA_SIN_TILDE).lower()


def _comparable(columna: str) -> str:
    """La misma transformación que sin_tildes(), hecha en SQL sobre una columna."""
    return f"lower(translate({columna}, '{_CON_TILDE}', '{_SIN_TILDE}'))"


class PublicoRepository:
    @staticmethod
    def catalogo(
        categoria_slug: Optional[str], texto: Optional[str], orden: str, limite: int, desplazamiento: int
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Una página del catálogo y el total de productos que cumplen el filtro. El orden se aplica en la base, sobre
        TODO el catálogo (no solo sobre la página): así «precio de menor a mayor» es de verdad de menor a mayor."""
        condiciones = [_PUBLICADO]
        parametros: List[Any] = [list(ESTADOS_VISIBLES)]
        if categoria_slug:
            condiciones.append("c.slug = %s")
            parametros.append(categoria_slug)
        # Cada palabra por separado y en cualquier orden: «lampara pina» encuentra «Lámpara con forma de Piña».
        for palabra in sin_tildes(texto or "").split()[:MAX_PALABRAS_BUSQUEDA]:
            condiciones.append(f"({_comparable('p.nombre')} like %s or {_comparable('p.descripcion')} like %s)")
            patron = f"%{_escapar_like(palabra)}%"
            parametros += [patron, patron]
        donde = " and ".join(condiciones)
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f"select count(*) {_DESDE} where {donde}", parametros)
                total = int(cur.fetchone()[0])
                cur.execute(
                    f"select {_COLUMNAS_TARJETA} {_DESDE} where {donde} order by {ORDENES[orden]} limit %s offset %s",
                    (*parametros, limite, desplazamiento),
                )
                return _filas(cur), total

    @staticmethod
    def producto(slug: str) -> Optional[Dict[str, Any]]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"select {_COLUMNAS_FICHA} {_DESDE} where {_PUBLICADO} and p.web_slug = %s",
                    (list(ESTADOS_VISIBLES), slug),
                )
                filas = _filas(cur)
                return filas[0] if filas else None

    @staticmethod
    def productos_por_sku(skus: Iterable[str]) -> Dict[str, Dict[str, Any]]:
        """Los productos publicados en la web de esa lista de SKU (para armar las ofertas)."""
        lista = sorted({s for s in skus if s})
        if not lista:
            return {}
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"select {_COLUMNAS_TARJETA} {_DESDE} where {_PUBLICADO} and p.sku = any(%s)",
                    (list(ESTADOS_VISIBLES), lista),
                )
                return {fila["sku"]: fila for fila in _filas(cur)}

    @staticmethod
    def imagenes_de(skus: Iterable[str]) -> Dict[str, List[Dict[str, Any]]]:
        """La galería que subió el dueño, en su orden. La foto de Rocketfy NO se usa en la web (igual que en WhatsApp:
        pedido de Freddy del 2026-11-09, ver `imagenes/logica.py::galeria_para_enviar`)."""
        lista = sorted({s for s in skus if s})
        if not lista:
            return {}
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "select producto_sku, url, storage_path from imagenes_producto "
                    "where producto_sku = any(%s) order by producto_sku, orden, id",
                    (lista,),
                )
                salida: Dict[str, List[Dict[str, Any]]] = {}
                for fila in _filas(cur):
                    salida.setdefault(fila.pop("producto_sku"), []).append(fila)
                return salida

    @staticmethod
    def categorias() -> List[Dict[str, Any]]:
        """Categorías activas y visibles en la web que tienen al menos un producto a la vista."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    select c.slug, c.nombre, c.imagen_url, count(p.id) as productos
                      from categorias_producto c
                      join productos_bot p on p.categoria_id = c.id and p.web_publicado and p.estado = any(%s)
                     where c.activo and c.web_visible and c.slug is not null
                     group by c.id
                     order by c.orden asc nulls last, lower(c.nombre)
                    """,
                    (list(ESTADOS_VISIBLES),),
                )
                return _filas(cur)

    @staticmethod
    def mapa_del_sitio() -> Dict[str, List[Dict[str, Any]]]:
        """Todas las direcciones públicas (para el sitemap de la web y para generar las páginas por adelantado)."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"select p.web_slug as slug, p.actualizado_en {_DESDE} where {_PUBLICADO} order by p.id",
                    (list(ESTADOS_VISIBLES),),
                )
                productos = _filas(cur)
        return {"productos": productos, "categorias": [{"slug": c["slug"]} for c in PublicoRepository.categorias()]}

    # ------------------------------------------------------------------ Enlaces de la tienda vieja (fase F2c)
    @staticmethod
    def slug_de_producto_viejo(id_viejo: str) -> Optional[str]:
        """La dirección nueva de un producto de la tienda vieja que ya se trajo al panel, SOLO si hoy se ve en la web.
        Si no se trajo, se borró o no está publicado: None (la tienda lleva al catálogo)."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "select p.web_slug from tienda_vieja_productos t "
                    "join productos_bot p on p.sku = t.producto_sku "
                    f"where t.id_viejo = %s and t.estado = 'importado' and p.web_slug is not null and {_PUBLICADO}",
                    (id_viejo, list(ESTADOS_VISIBLES)),
                )
                fila = cur.fetchone()
        return fila[0] if fila else None

    # ------------------------------------------------------------------ «Seguir mi pedido» (fase F3)
    @staticmethod
    def venta_por_codigo(codigo: str) -> Optional[Dict[str, Any]]:
        """La venta de ese enlace de seguimiento, con sus productos, sus pedidos de Rocketfy y los avisos de cada pedido.
        Solo se leen las columnas que necesita `seguimiento.py`: nunca la dirección, el teléfono, la cédula ni los costos."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    select v.id, v.lead_id, v.estado, v.metodo_pago, v.cliente_nombre, v.canton, v.provincia, v.total,
                           v.id_pedido_local, v.cerrada_en, v.gestionada_en, v.cobrada_en, v.cancelada_en, v.entregada_en,
                           pr.cierre as proveedor_cierre
                      from ventas v left join proveedores pr on pr.id = v.proveedor_id
                     where v.codigo_seguimiento = %s
                    """,
                    (codigo,),
                )
                filas = _filas(cur)
                if not filas:
                    return None
                venta = filas[0]
                cur.execute(
                    "select producto_sku, producto_nombre, variante, cantidad from ventas_lineas where venta_id = %s order by id",
                    (venta["id"],),
                )
                lineas = _filas(cur)
                cur.execute(
                    """
                    select id_local, id_rocketfy, status_id_rocketfy from pedidos
                     where lead_id = %s or id_local = %s
                     order by creado_en, id_local
                    """,
                    (venta["lead_id"], venta["id_pedido_local"]),
                )
                pedidos = _filas(cur)
                ids = [p["id_rocketfy"] for p in pedidos if p.get("id_rocketfy") is not None]
                eventos: Dict[int, List[Dict[str, Any]]] = {}
                if ids:
                    # Del aviso del webhook solo se sacan la guía, el enlace de rastreo y la transportadora.
                    cur.execute(
                        """
                        select id_rocketfy, status_id, event_date, recibido_en,
                               payload->>'tracking_code' as tracking_code, payload->>'tracking_url' as tracking_url,
                               payload->>'shipping_company' as shipping_company
                          from webhook_events where id_rocketfy = any(%s)
                        """,
                        (ids,),
                    )
                    for evento in _filas(cur):
                        eventos.setdefault(evento.pop("id_rocketfy"), []).append(evento)
        return {"venta": venta, "lineas": lineas, "pedidos": pedidos, "eventos": eventos}
