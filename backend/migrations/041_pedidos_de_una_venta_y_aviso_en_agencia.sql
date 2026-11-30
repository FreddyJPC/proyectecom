-- Entrada 0.0.181 (pedido de Freddy, 2026-11-30), tras la venta de Ivan: un solo cliente compró dos productos de dos
-- proveedores distintos y Rocketfy los separó en DOS pedidos (y dos guías). El sistema solo sabía unir UN pedido a una venta.
--
-- 1) pedidos.lead_id: a qué venta (lead) pertenece cada pedido. Una venta puede tener varios pedidos de Rocketfy; el
--    primero sigue en leads.id_pedido_local / id_pedido_rocketfy (lo que ya usaba todo el sistema) y los demás se unen aquí.
-- 2) pedidos.aviso_agencia_*: el aviso al cliente «tu pedido ya está en la agencia» (plantilla de Meta `pedido_en_agencia`)
--    se manda UNA sola vez por pedido. `estado` = reservado (se está enviando) / enviado / fallido / omitido (no correspondía:
--    no contactar, sin conversación, interruptor apagado…). La reserva es atómica: dos avisos del webhook seguidos no
--    mandan dos mensajes.
-- 3) ventas.entregada_en: cuándo Rocketfy marcó como «Entregado» el ÚLTIMO pedido de la venta (todos entregados). Hasta hoy
--    la venta se quedaba «despachada» para siempre.
--
-- Solo AGREGA columnas (idempotente) y rellena lo que ya se sabe: el código anterior las ignora.

alter table pedidos
    add column if not exists lead_id               bigint references leads(id) on delete restrict,
    add column if not exists aviso_agencia_estado  text,
    add column if not exists aviso_agencia_en      timestamptz,
    add column if not exists aviso_agencia_detalle text;

alter table pedidos drop constraint if exists ck_pedidos_aviso_agencia_estado;
alter table pedidos add constraint ck_pedidos_aviso_agencia_estado
    check (aviso_agencia_estado is null or aviso_agencia_estado in ('reservado', 'enviado', 'fallido', 'omitido'));

create index if not exists ix_pedidos_lead_id on pedidos (lead_id);

alter table ventas add column if not exists entregada_en timestamptz;

-- Los pedidos que ya están unidos a su venta (el pedido principal de cada lead).
update pedidos p set lead_id = l.id
from leads l
where l.id_pedido_local = p.id_local and p.lead_id is null;

-- Las ventas cuyo pedido ya fue entregado: la fecha del aviso «Entregado» (estado 8) de Rocketfy.
update ventas v set entregada_en = w.cuando
from (
    select id_rocketfy, max(event_date) as cuando from webhook_events where status_id = 8 group by id_rocketfy
) w
where v.id_pedido_rocketfy = w.id_rocketfy and v.entregada_en is null;
