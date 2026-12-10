-- Fase F1 de la tienda nacional (plan en AzoShop_FrontEnd/docs/PLAN_TIENDA_NACIONAL.md, decisión de Freddy del 2026-12-10):
-- la tienda pública (azoshopec.com) deja de tener su propio catálogo y lee los productos del panel por la API pública de solo
-- lectura `/publico/*`. Esta migración agrega lo que la web necesita saber de cada producto y de cada categoría.
--
-- Solo AGREGA columnas con valor por defecto (idempotente): el código anterior no las lee y sigue igual, y ningún producto
-- aparece en la web hasta que el dueño encienda su interruptor (viene APAGADO).
--
-- productos_bot
--   web_publicado   «Mostrar en la tienda web». Sirve para cualquier proveedor (Rocketfy, propio u otro). Apagado por defecto.
--   web_slug        La dirección del producto en la web (`/p/set-3-en-1`): minúsculas, números y guiones. Única. Es también la
--                   referencia que viaja en el mensaje de WhatsApp («(ref web: set-3-en-1)») para que Victoria sepa qué vio el
--                   cliente. Un producto publicado en la web siempre tiene una.
--   web_destacado   Aparece primero en la portada y en el catálogo.
--   web_orden       Orden manual entre los destacados y en el catálogo (menor = antes). Vacío = después de los que tienen número.
-- categorias_producto
--   slug            Dirección de la categoría en la web (`/c/tecnologia`). Se rellena sola a partir del nombre.
--   web_visible     Si la categoría se muestra en el menú de la web (una categoría solo interna se apaga aquí).
--   imagen_url      Foto de la categoría en la portada (opcional; enlace https).
--   orden           Orden en el menú de la web (menor = antes).
-- leads
--   web_producto_sku  El producto que el cliente estaba viendo en la web cuando escribió por WhatsApp (su mensaje trae
--                     «(ref web: …)»). Como `id_anuncio`, es POR LEAD (cada intención de compra) y vale la llegada MÁS
--                     RECIENTE: si después llega por un anuncio, se borra. Victoria lo usa para saber de qué producto hablar
--                     mientras el cliente no elija otro. El origen del lead pasa de «directo» a «tienda_web» (uno que vino
--                     por un anuncio sigue siendo «anuncio»: esa atribución la necesita Meta).

alter table productos_bot
    add column if not exists web_publicado boolean not null default false,
    add column if not exists web_slug      text,
    add column if not exists web_destacado boolean not null default false,
    add column if not exists web_orden     integer;

alter table productos_bot drop constraint if exists ck_productos_web_slug;
alter table productos_bot add constraint ck_productos_web_slug
    check (web_slug is null or (length(web_slug) between 1 and 80 and web_slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'));

alter table productos_bot drop constraint if exists ck_productos_web_publicado_con_slug;
alter table productos_bot add constraint ck_productos_web_publicado_con_slug
    check (not web_publicado or web_slug is not null);

create unique index if not exists uq_productos_bot_web_slug on productos_bot (web_slug) where web_slug is not null;
create index if not exists idx_productos_bot_web on productos_bot (web_destacado desc, web_orden, id) where web_publicado;

alter table categorias_producto
    add column if not exists slug        text,
    add column if not exists web_visible boolean not null default true,
    add column if not exists imagen_url  text,
    add column if not exists orden       integer;

alter table categorias_producto drop constraint if exists ck_categorias_slug;
alter table categorias_producto add constraint ck_categorias_slug
    check (slug is null or (length(slug) between 1 and 80 and slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'));

alter table categorias_producto drop constraint if exists ck_categorias_imagen_url;
alter table categorias_producto add constraint ck_categorias_imagen_url
    check (imagen_url is null or imagen_url like 'https://%');

-- Slug de las categorías que ya existen, a partir del nombre («Tecnología» -> «tecnologia»). Si dos nombres dan el mismo slug,
-- la segunda lleva su número al final («ropa-7»). La misma regla la aplica el código al crear una categoría nueva.
with base as (
    select id,
           coalesce(
               nullif(
                   regexp_replace(
                       regexp_replace(translate(lower(btrim(nombre)), 'áéíóúüñàèìòùâêîôû', 'aeiouunaeiouaeiou'), '[^a-z0-9]+', '-', 'g'),
                       '(^-+|-+$)', '', 'g'
                   ),
                   ''
               ),
               'categoria'
           ) as slug
      from categorias_producto
     where slug is null
),
numerada as (
    select id, left(slug, 70) as slug,
           row_number() over (partition by left(slug, 70) order by id) as n
      from base
)
update categorias_producto c
   set slug = case
                  when n.n = 1 and not exists (select 1 from categorias_producto o where o.slug = n.slug) then n.slug
                  else n.slug || '-' || c.id
              end
  from numerada n
 where n.id = c.id;

create unique index if not exists uq_categorias_producto_slug on categorias_producto (slug) where slug is not null;

-- Llegadas desde la tienda web (ver arriba). Sin llave foránea, como `producto_sku`: el lead guarda la referencia aunque el
-- producto se archive después.
alter table leads add column if not exists web_producto_sku text;
