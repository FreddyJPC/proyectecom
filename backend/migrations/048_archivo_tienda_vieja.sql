-- Archivo de la tienda vieja (fase F5: retiro de su base, `AzoShop_FrontEnd/docs/RETIRO_BASE_VIEJA.md`, paso 2).
--
-- Antes de borrar la base de la tienda anterior se guarda aquí una copia de sus registros de ventas y de clientes:
-- pedidos, facturas, perfiles y direcciones (unas pocas filas, casi todas de prueba). Freddy pidió que la copia la haga
-- Claude (2026-12-11). Se guarda porque los comprobantes de venta se conservan varios años (SRI), aunque sean pocos.
--
-- Una fila por tabla de la base vieja, con sus filas tal cual en `datos` (un arreglo JSON) y una huella md5 para comprobar
-- que la copia es idéntica al original. Es SOLO un archivo: ningún código del panel, de Victoria ni de la tienda la lee.
-- Sin policies y con RLS: nadie la ve desde fuera; solo se consulta a mano en Supabase.
--
-- Solo AGREGA una tabla: nada de lo que existe cambia.

create table if not exists archivo_tienda_vieja (
    id          bigserial primary key,
    empresa_id  bigint not null default 1,
    -- Nombre de la tabla en la base vieja (`orders`, `invoices`, `profiles`…).
    tabla       text not null unique check (length(btrim(tabla)) > 0),
    filas       integer not null check (filas >= 0),
    datos       jsonb not null check (jsonb_typeof(datos) = 'array'),
    -- md5 de `datos::text`, calculado en la base vieja con el mismo orden de filas.
    huella      text not null,
    copiado_en  timestamptz not null default now()
);

alter table archivo_tienda_vieja drop constraint if exists fk_archivo_tienda_vieja_empresa;
alter table archivo_tienda_vieja add constraint fk_archivo_tienda_vieja_empresa
    foreign key (empresa_id) references empresas (id) on delete restrict;

alter table archivo_tienda_vieja enable row level security;
