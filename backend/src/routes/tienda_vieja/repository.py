"""La copia del catálogo de la tienda vieja (tabla `tienda_vieja_productos`, migración 046)."""
import json
from typing import Any, Dict, List, Optional

from src.config.acceso import EMPRESA_PRINCIPAL
from src.config.database import get_connection

_COLUMNAS = (
    "t.id, t.id_viejo, t.nombre, t.descripcion, t.categorias, t.variantes, t.fotos, t.estado, t.producto_sku, "
    "t.actualizado_en, t.actualizado_por, p.nombre as producto_nombre, p.estado as producto_estado"
)
_DESDE = "from tienda_vieja_productos t left join productos_bot p on p.sku = t.producto_sku"


def _filas(cur) -> List[Dict[str, Any]]:
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, fila)) for fila in cur.fetchall()]


class TiendaViejaRepository:
    @staticmethod
    def listar() -> List[Dict[str, Any]]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"select {_COLUMNAS} {_DESDE} where t.empresa_id = %s order by lower(t.nombre), t.id",
                    (EMPRESA_PRINCIPAL,),
                )
                return _filas(cur)

    @staticmethod
    def obtener(fila_id: int) -> Optional[Dict[str, Any]]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f"select {_COLUMNAS} {_DESDE} where t.id = %s and t.empresa_id = %s", (fila_id, EMPRESA_PRINCIPAL))
                filas = _filas(cur)
                return filas[0] if filas else None

    @staticmethod
    def cambiar_estado(fila_id: int, desde: str, hacia: str, usuario: Optional[str], sku: Optional[str] = None) -> bool:
        """Pasa la fila de `desde` a `hacia` solo si sigue en `desde` (dos clics a la vez no traen el producto dos veces).
        Devuelve si cambió."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    update tienda_vieja_productos
                       set estado = %s, producto_sku = case when %s = 'importado' then %s else producto_sku end,
                           actualizado_en = now(), actualizado_por = %s
                     where id = %s and empresa_id = %s and estado = %s
                    """,
                    (hacia, hacia, sku, usuario, fila_id, EMPRESA_PRINCIPAL, desde),
                )
                return cur.rowcount == 1

    @staticmethod
    def anotar_producto(fila_id: int, sku: str) -> None:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "update tienda_vieja_productos set producto_sku = %s, actualizado_en = now() where id = %s and empresa_id = %s",
                    (sku, fila_id, EMPRESA_PRINCIPAL),
                )

    @staticmethod
    def cargar(productos: List[Dict[str, Any]]) -> int:
        """Carga la copia (una sola vez; repetirla no duplica: `id_viejo` es único). Devuelve cuántos entraron nuevos."""
        nuevos = 0
        with get_connection() as conn:
            with conn.cursor() as cur:
                for producto in productos:
                    cur.execute(
                        """
                        insert into tienda_vieja_productos (id_viejo, nombre, descripcion, categorias, variantes, fotos)
                        values (%s, %s, %s, %s, %s::jsonb, %s)
                        on conflict (id_viejo) do nothing
                        """,
                        (
                            producto["id_viejo"], producto["nombre"], producto.get("descripcion"),
                            list(producto.get("categorias") or []), json.dumps(producto.get("variantes") or []),
                            list(producto.get("fotos") or []),
                        ),
                    )
                    nuevos += cur.rowcount
        return nuevos
