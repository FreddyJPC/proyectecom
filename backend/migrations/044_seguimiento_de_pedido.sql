-- Fase F3 de la tienda nacional (plan en AzoShop_FrontEnd/docs/PLAN_TIENDA_NACIONAL.md): «Seguir mi pedido».
--
-- Hoy el cliente no tiene un número de pedido: compra por WhatsApp y, para saber dónde está su paquete, pregunta, y Victoria
-- se lo pasa a una persona. Con esto cada venta tiene un ENLACE PRIVADO de seguimiento (azoshopec.com/seguimiento/<código>)
-- que el dueño copia desde el panel y le manda al cliente.
--
-- ventas.codigo_seguimiento
--   Un código al azar de 24 letras y números (unos 90 bits de azar de `gen_random_uuid`, que usa el generador seguro del
--   servidor). No se puede adivinar ni sale de otro dato: es la «llave» del enlace, así que no se pide el teléfono ni la
--   cédula para ver el estado. Cada venta tiene el suyo desde que se crea; las ventas que ya existen reciben uno ahora.
--   El enlace muestra solo lo necesario (estado del envío, guía, productos, cantón y nombre de pila); nunca la dirección,
--   el teléfono ni la cédula (lista blanca en `routes/publico/seguimiento.py`).
--
-- Solo AGREGA una columna con valor por defecto (idempotente): el código anterior no la lee y sigue igual.

alter table ventas
    add column if not exists codigo_seguimiento text not null
        default substr(replace(gen_random_uuid()::text, '-', ''), 1, 24);

alter table ventas drop constraint if exists ck_ventas_codigo_seguimiento;
alter table ventas add constraint ck_ventas_codigo_seguimiento
    check (codigo_seguimiento ~ '^[a-z0-9]{16,40}$');

create unique index if not exists uq_ventas_codigo_seguimiento on ventas (codigo_seguimiento);
