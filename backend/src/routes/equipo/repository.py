"""
Acceso a `empresas` y `usuarios_empresa` (migración 045) y, solo para leer correos y últimos ingresos, a `auth.users` de
Supabase. La base de pruebas local no tiene el esquema `auth`: ahí las cuentas no tienen correo y no hay «cuentas sin acceso».
Solo SQL: las reglas (qué rol existe, que nunca quede un negocio sin dueño) viven en servicio.py y aquí, en la transacción.
"""
from typing import Any, Dict, List, Optional

from src.config.database import get_connection


class UltimoDuenoError(Exception):
    """El cambio dejaría al negocio sin ningún dueño (y nadie podría volver a dar permisos)."""


class CuentaNoExisteError(Exception):
    """La cuenta no existe en Supabase Auth."""


def _hay_auth(cur) -> bool:
    cur.execute("select to_regclass('auth.users') is not null")
    return bool(cur.fetchone()[0])


class EquipoRepository:
    @staticmethod
    def membresia(usuario_id: str) -> Optional[Dict[str, Any]]:
        """El acceso de una cuenta (el de su primer negocio si tuviera varios: hoy hay uno solo)."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    select ue.empresa_id, e.nombre, ue.rol
                      from usuarios_empresa ue
                      join empresas e on e.id = ue.empresa_id
                     where ue.usuario_id = %s::uuid
                     order by ue.empresa_id
                     limit 1
                    """,
                    (usuario_id,),
                )
                fila = cur.fetchone()
        if fila is None:
            return None
        return {"empresa_id": fila[0], "empresa_nombre": fila[1], "rol": fila[2]}

    @staticmethod
    def empresa(empresa_id: int) -> Optional[Dict[str, Any]]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "select id, nombre, actualizada_en, actualizado_por from empresas where id = %s",
                    (empresa_id,),
                )
                fila = cur.fetchone()
        if fila is None:
            return None
        return {"id": fila[0], "nombre": fila[1], "actualizada_en": fila[2], "actualizado_por": fila[3]}

    @staticmethod
    def renombrar_empresa(empresa_id: int, nombre: str, usuario: Optional[str]) -> Optional[Dict[str, Any]]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    update empresas
                       set nombre = %s, actualizada_en = now(), actualizado_por = %s
                     where id = %s
                 returning id, nombre, actualizada_en, actualizado_por
                    """,
                    (nombre, usuario, empresa_id),
                )
                fila = cur.fetchone()
        if fila is None:
            return None
        return {"id": fila[0], "nombre": fila[1], "actualizada_en": fila[2], "actualizado_por": fila[3]}

    @staticmethod
    def miembros(empresa_id: int) -> List[Dict[str, Any]]:
        """Las cuentas con acceso al negocio, los dueños primero."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                if _hay_auth(cur):
                    cur.execute(
                        """
                        select ue.usuario_id::text, u.email, ue.rol, ue.creado_en, u.last_sign_in_at
                          from usuarios_empresa ue
                          left join auth.users u on u.id = ue.usuario_id
                         where ue.empresa_id = %s
                         order by (ue.rol = 'dueno') desc, lower(coalesce(u.email, '')), ue.creado_en
                        """,
                        (empresa_id,),
                    )
                else:
                    cur.execute(
                        """
                        select usuario_id::text, null::text, rol, creado_en, null::timestamptz
                          from usuarios_empresa
                         where empresa_id = %s
                         order by (rol = 'dueno') desc, creado_en
                        """,
                        (empresa_id,),
                    )
                filas = cur.fetchall()
        return [
            {"usuario_id": f[0], "correo": f[1], "rol": f[2], "desde": f[3], "ultimo_ingreso": f[4]}
            for f in filas
        ]

    @staticmethod
    def cuentas_sin_acceso() -> List[Dict[str, Any]]:
        """Cuentas de Supabase Auth que no son de NINGÚN negocio: las que el dueño creó para alguien y todavía no tienen
        permiso. (Nunca muestra cuentas de otro negocio.)"""
        with get_connection() as conn:
            with conn.cursor() as cur:
                if not _hay_auth(cur):
                    return []
                cur.execute(
                    """
                    select u.id::text, u.email, u.created_at, u.last_sign_in_at
                      from auth.users u
                     where not exists (select 1 from usuarios_empresa ue where ue.usuario_id = u.id)
                     order by u.created_at desc
                     limit 50
                    """
                )
                filas = cur.fetchall()
        return [{"usuario_id": f[0], "correo": f[1], "desde": f[2], "ultimo_ingreso": f[3]} for f in filas]

    @staticmethod
    def fijar_rol(empresa_id: int, usuario_id: str, rol: str, usuario: Optional[str]) -> None:
        """Da acceso o cambia el rol. Nunca deja al negocio sin dueño (`UltimoDuenoError`)."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                if _hay_auth(cur):
                    cur.execute("select 1 from auth.users where id = %s::uuid", (usuario_id,))
                    if cur.fetchone() is None:
                        raise CuentaNoExisteError(usuario_id)
                duenos = _duenos_bloqueados(cur, empresa_id)
                if rol != "dueno" and duenos == [usuario_id]:
                    raise UltimoDuenoError(usuario_id)
                cur.execute(
                    """
                    insert into usuarios_empresa (usuario_id, empresa_id, rol, actualizado_por)
                    values (%s::uuid, %s, %s, %s)
                    on conflict (usuario_id, empresa_id) do update
                       set rol = excluded.rol, actualizado_en = now(), actualizado_por = excluded.actualizado_por
                    """,
                    (usuario_id, empresa_id, rol, usuario),
                )

    @staticmethod
    def quitar(empresa_id: int, usuario_id: str) -> bool:
        """Le quita el acceso (la cuenta sigue existiendo en Supabase). False si no lo tenía."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                duenos = _duenos_bloqueados(cur, empresa_id)
                if duenos == [usuario_id]:
                    raise UltimoDuenoError(usuario_id)
                cur.execute(
                    "delete from usuarios_empresa where empresa_id = %s and usuario_id = %s::uuid",
                    (empresa_id, usuario_id),
                )
                return cur.rowcount > 0


def _duenos_bloqueados(cur, empresa_id: int) -> List[str]:
    """Los dueños del negocio, bloqueados hasta el final de la transacción: dos cambios a la vez no pueden dejarlo sin dueño."""
    cur.execute(
        "select usuario_id::text from usuarios_empresa where empresa_id = %s and rol = 'dueno' order by usuario_id for update",
        (empresa_id,),
    )
    return [f[0] for f in cur.fetchall()]
