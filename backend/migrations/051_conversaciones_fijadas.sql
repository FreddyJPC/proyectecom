-- Fijar chats arriba (entrada 0.0.216, pedido de Freddy): el dueño marca las conversaciones que quiere tener a mano y salen
-- primero en la lista de Conversaciones, sin buscarlas. `fijada_en` es cuándo se fijó (la última fijada va primero); null = no
-- está fijada. Es una marca compartida por todo el negocio (no por usuario).
--
-- Solo agrega una columna que puede ser nula: no toca ninguna fila y el código anterior la ignora.

alter table conversaciones add column if not exists fijada_en timestamptz;

-- Pocas filas fijadas en una tabla que crece: el índice parcial solo guarda esas.
create index if not exists ix_conversaciones_fijadas on conversaciones (fijada_en desc) where fijada_en is not null;
