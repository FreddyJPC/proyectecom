-- Recordatorios de la casa (entrada 0.0.214): el seguimiento automático también le escribe, una vez y dentro de las 24 h
-- gratuitas, a los interesados en una propiedad que se quedaron callados:
--   casa_visita         su visita quedó «Esperando al cliente» (dijo «mañana o pasado» sin día ni hora) y no volvió a escribir;
--   casa_sin_respuesta  recibió la información y no siguió la conversación ni pidió visita.
--
-- Usan la MISMA tabla `seguimientos` (regla del proyecto: todo mensaje por iniciativa propia pasa por el seguimiento, que respeta
-- «no contactar», «una vez de por vida por tipo» y el tope). Una conversación de propiedades no tiene lead (los leads son de la
-- tienda), así que `lead_id` deja de ser obligatorio SOLO para estos dos tipos.
--
-- Solo cambia reglas de la tabla: no toca ninguna fila. El código anterior sigue funcionando (nunca escribe estos tipos).

alter table seguimientos alter column lead_id drop not null;

alter table seguimientos drop constraint if exists seguimientos_tipo_check;
alter table seguimientos drop constraint if exists ck_seguimientos_tipo;
alter table seguimientos add constraint ck_seguimientos_tipo
    check (tipo in ('empujon', 'plantilla', 'casa_visita', 'casa_sin_respuesta'));

-- Los de la tienda siguen exigiendo su lead.
alter table seguimientos drop constraint if exists ck_seguimientos_lead;
alter table seguimientos add constraint ck_seguimientos_lead
    check (lead_id is not null or tipo in ('casa_visita', 'casa_sin_respuesta'));
