"""Categorías de producto (tabla `categorias_producto`, migración 020): sirven para medir qué tipo de producto deja más.
Desde la fase F1 (migración 043) también ordenan la tienda web: cada una tiene su dirección (`slug`), si se ve en el menú
de la web (`web_visible`) y su orden."""
from typing import Any, Dict, List, Optional

import psycopg2.errors

from src.config.database import get_connection
from src.routes.publico.slug import slug_de

_COLUMNAS = "id, nombre, activo, slug, web_visible, orden"
_SIN_CAMBIO = object()


class CategoriaYaExisteError(Exception):
    pass


def _error_de_unicidad(exc: psycopg2.errors.UniqueViolation, nombre: Optional[str]) -> CategoriaYaExisteError:
    if getattr(exc.diag, "constraint_name", "") == "uq_categorias_producto_slug":
        return CategoriaYaExisteError("Esa dirección web ya la usa otra categoría: elige otra.")
    return CategoriaYaExisteError(f"Ya existe una categoría llamada «{nombre}».")


def _slug_libre(cur, nombre: str, excepto_id: Optional[int] = None) -> str:
    """La dirección web de una categoría nueva: desde el nombre, con «-2», «-3»… si ya la usa otra."""
    base = slug_de(nombre, respaldo="categoria")
    candidato, numero = base, 2
    while True:
        cur.execute("select 1 from categorias_producto where slug = %s and id is distinct from %s", (candidato, excepto_id))
        if cur.fetchone() is None:
            return candidato
        candidato, numero = f"{base}-{numero}", numero + 1


class CategoriaRepository:
    @staticmethod
    def listar(incluir_inactivas: bool = False) -> List[Dict[str, Any]]:
        filtro = "" if incluir_inactivas else "where c.activo = true"
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    select c.id, c.nombre, c.activo, c.slug, c.web_visible, c.orden,
                           (select count(*) from productos_bot p where p.categoria_id = c.id) as productos
                      from categorias_producto c {filtro}
                     order by lower(c.nombre)
                    """
                )
                cols = [d[0] for d in cur.description]
                return [dict(zip(cols, fila)) for fila in cur.fetchall()]

    @staticmethod
    def obtener(categoria_id: int) -> Optional[Dict[str, Any]]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f"select {_COLUMNAS} from categorias_producto where id = %s", (categoria_id,))
                fila = cur.fetchone()
                return dict(zip([d[0] for d in cur.description], fila)) if fila else None

    @staticmethod
    def crear(nombre: str) -> Dict[str, Any]:
        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        f"insert into categorias_producto (nombre, slug) values (%s, %s) returning {_COLUMNAS}",
                        (nombre, _slug_libre(cur, nombre)),
                    )
                    fila = cur.fetchone()
                    return dict(zip([d[0] for d in cur.description], fila))
        except psycopg2.errors.UniqueViolation as exc:
            raise _error_de_unicidad(exc, nombre) from exc

    @staticmethod
    def actualizar(
        categoria_id: int,
        nombre: Optional[str],
        activo: Optional[bool],
        slug: Optional[str] = None,
        web_visible: Optional[bool] = None,
        orden: Any = _SIN_CAMBIO,
    ) -> Optional[Dict[str, Any]]:
        """Cambiar el nombre NO cambia la dirección web (los enlaces que circulan siguen sirviendo): para eso se envía
        `slug`. `orden` acepta None para quitarlo; si no se envía, queda como estaba."""
        cambiar_orden = orden is not _SIN_CAMBIO
        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        f"""
                        update categorias_producto set
                            nombre = coalesce(%s, nombre), activo = coalesce(%s, activo),
                            slug = coalesce(%s, slug), web_visible = coalesce(%s, web_visible),
                            orden = case when %s then %s else orden end
                        where id = %s returning {_COLUMNAS}
                        """,
                        (nombre, activo, slug, web_visible, cambiar_orden, orden if cambiar_orden else None, categoria_id),
                    )
                    fila = cur.fetchone()
                    return dict(zip([d[0] for d in cur.description], fila)) if fila else None
        except psycopg2.errors.UniqueViolation as exc:
            raise _error_de_unicidad(exc, nombre) from exc
