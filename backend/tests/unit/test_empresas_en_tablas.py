"""Fase F4 (multiempresa paso 1, migración 045): toda tabla del negocio sabe de qué empresa es cada fila.

Si este test falla porque agregaste una tabla: ponle `empresa_id bigint not null default 1 references empresas (id)` en su
migración (mira la 045). Solo las tablas técnicas del sistema, que no guardan datos de ningún negocio, van en la lista de abajo.
"""
from src.config.database import get_connection

TABLAS_TECNICAS = {
    "schema_migrations",  # qué migraciones se aplicaron
    "job_locks",  # candados de los trabajos automáticos
    "latido",  # el pulso de la base (una fila)
    "empresas",  # la propia tabla de empresas
}


def _consultar(sql):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


def test_toda_tabla_del_negocio_tiene_empresa_id():
    sin_columna = _consultar(
        """
        select t.table_name
          from information_schema.tables t
         where t.table_schema = 'public' and t.table_type = 'BASE TABLE'
           and not exists (
               select 1 from information_schema.columns c
                where c.table_schema = 'public' and c.table_name = t.table_name and c.column_name = 'empresa_id'
           )
         order by 1
        """
    )
    assert sorted(f[0] for f in sin_columna if f[0] not in TABLAS_TECNICAS) == []


def test_empresa_id_es_obligatoria_vale_1_y_apunta_a_empresas():
    filas = _consultar(
        """
        select c.table_name, c.is_nullable, c.column_default,
               exists (
                   select 1
                     from pg_constraint k
                     join pg_class tabla on tabla.oid = k.conrelid
                     join pg_class destino on destino.oid = k.confrelid
                    where k.contype = 'f' and tabla.relname = c.table_name and destino.relname = 'empresas'
                      and k.conkey = array[(select attnum from pg_attribute
                                             where attrelid = tabla.oid and attname = 'empresa_id')]::int2[]
               ) as referencia
          from information_schema.columns c
         where c.table_schema = 'public' and c.column_name = 'empresa_id'
         order by 1
        """
    )
    assert len(filas) >= 45
    malas = [f for f in filas if f[1] != "NO" or f[2] != "1" or not f[3]]
    assert malas == []


def test_azoshop_es_la_empresa_1():
    assert _consultar("select id, nombre from empresas where id = 1") == [(1, "AzoShop")]
