-- Fase F2 de la tienda nacional, último paso (plan en AzoShop_FrontEnd/docs/PLAN_TIENDA_NACIONAL.md, decisión D-01 punto 2
-- de Freddy): «Productos viejos: se migran solo los que Freddy elija. No se migran los de marca ni las réplicas. Entran
-- apagados para revisarlos».
--
-- La tienda vieja (otra base de Supabase, que se retira en la fase F5) tiene 122 productos. Esta tabla guarda una COPIA de su
-- catálogo público (nombre, descripción, categorías, variantes con precio y las direcciones de sus fotos), sin nada de
-- clientes ni pedidos. Desde el panel («Catálogo» → «Traer de la tienda vieja») el dueño revisa cada uno y decide:
--   - «Traer al panel»: se crea un producto PROPIO en borrador (Victoria y la web no lo ven) con su nombre, descripción,
--     precio y variantes; el panel copia sus fotos al bucket `productos`. Después el dueño pone costo, stock y entregas.
--   - «Descartar»: queda fuera de la lista (se puede deshacer).
-- Los productos con nombre de una marca de terceros o que se ven como réplica NO se pueden traer (lo decide el código, en
-- `src/routes/tienda_vieja/logica.py`, no esta tabla).
--
-- Solo AGREGA una tabla: nada de lo que existe cambia. Los datos se cargan aparte, una sola vez, desde la base vieja
-- (ver PROGRESS.md, entrada de esta fase); en la base de pruebas queda vacía.

create table if not exists tienda_vieja_productos (
    id              bigserial primary key,
    empresa_id      bigint not null default 1,
    -- El id del producto en la base vieja: evita cargar dos veces el mismo.
    id_viejo        uuid not null unique,
    nombre          text not null check (length(btrim(nombre)) > 0),
    descripcion     text,
    -- Las categorías que tenía en la tienda vieja («Hombre», «Ropa»…), como referencia.
    categorias      text[] not null default '{}',
    -- [{"nombre": "Talla M", "precio": 18.00, "descuento": 0}], en el orden de la tienda vieja. El stock viejo no se copia:
    -- eran números de relleno (400 de cada uno) y el dueño pone el real al traerlo.
    variantes       jsonb not null default '[]'::jsonb check (jsonb_typeof(variantes) = 'array'),
    -- Las direcciones públicas de sus fotos en la tienda vieja, la principal primero.
    fotos           text[] not null default '{}',
    estado          text not null default 'pendiente',
    -- El producto que se creó al traerlo. Si después se borra del panel, queda vacío y la fila sigue como «traída».
    producto_sku    text references productos_bot (sku) on update cascade on delete set null,
    creado_en       timestamptz not null default now(),
    actualizado_en  timestamptz not null default now(),
    actualizado_por text
);

alter table tienda_vieja_productos drop constraint if exists ck_tienda_vieja_estado;
alter table tienda_vieja_productos add constraint ck_tienda_vieja_estado
    check (estado in ('pendiente', 'importado', 'descartado'));

alter table tienda_vieja_productos drop constraint if exists fk_tienda_vieja_productos_empresa;
alter table tienda_vieja_productos add constraint fk_tienda_vieja_productos_empresa
    foreign key (empresa_id) references empresas (id) on delete restrict;

create index if not exists idx_tienda_vieja_estado on tienda_vieja_productos (empresa_id, estado, lower(nombre));

-- Sin policies: solo el backend (rol postgres) la lee y escribe.
alter table tienda_vieja_productos enable row level security;
