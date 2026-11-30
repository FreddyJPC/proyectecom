-- Entrada 0.0.183 (decisión de Freddy, 2026-11-30): el costo de cada pedido de Rocketfy se separa en sus partes reales, como
-- lo muestra Rocketfy en el detalle del pedido:
--   envío de Servientrega (cambia con la ciudad y el peso) + logística del proveedor (fulfillment $0,74 y caja $1,00) + IVA.
-- Antes había un solo «envío estimado» de $5,00 y la realidad medida en 3 pedidos fue de $9,25 a $10,69.
--
-- 1) ajustes_negocio:
--    - envio_estimado pasa a ser el ENVÍO PROMEDIO de Servientrega, sin IVA. Se fija en $7,50 (entre la Costa, $6,40, y la
--      Sierra, $7,73) solo si sigue en el valor viejo de partida ($5,00): si el dueño ya lo cambió, se respeta.
--    - logistica_por_pedido: lo que cobra Rocketfy por preparar el pedido (fulfillment + caja), sin IVA: $1,74.
--    - iva_logistica_pct: el IVA que se suma sobre el envío y la logística (15 %).
-- 2) productos_bot (opcionales, para corregir un producto puntual):
--    - logistica_por_pedido: si este producto no lleva caja o cuesta distinto prepararlo.
--    - bodega: de qué bodega de Rocketfy sale. Si está vacío se deduce del inicio del SKU (`2067-…`, `3430-…`). Dos productos
--      de bodegas distintas = dos pedidos en Rocketfy = dos logísticas.
-- 3) pedidos.costo_logistico_real: lo que Rocketfy cobró DE VERDAD por ese pedido (lo copia el dueño desde Rocketfy). Si está,
--    la ganancia de la venta usa ese número en vez del estimado.
--
-- Solo AGREGA columnas (idempotente) y ajusta un valor de partida: el código anterior las ignora.

alter table ajustes_negocio
    add column if not exists logistica_por_pedido numeric(10, 2) not null default 1.74,
    add column if not exists iva_logistica_pct    numeric(5, 2)  not null default 15.00;

alter table ajustes_negocio drop constraint if exists ck_ajustes_logistica;
alter table ajustes_negocio add constraint ck_ajustes_logistica
    check (logistica_por_pedido >= 0 and iva_logistica_pct >= 0 and iva_logistica_pct < 100);

update ajustes_negocio set envio_estimado = 7.50 where id = 1 and envio_estimado = 5.00;

alter table productos_bot
    add column if not exists logistica_por_pedido numeric(10, 2),
    add column if not exists bodega               text;

alter table productos_bot drop constraint if exists ck_productos_logistica;
alter table productos_bot add constraint ck_productos_logistica check (logistica_por_pedido is null or logistica_por_pedido >= 0);

alter table pedidos add column if not exists costo_logistico_real numeric(10, 2);

alter table pedidos drop constraint if exists ck_pedidos_costo_logistico_real;
alter table pedidos add constraint ck_pedidos_costo_logistico_real check (costo_logistico_real is null or costo_logistico_real >= 0);
