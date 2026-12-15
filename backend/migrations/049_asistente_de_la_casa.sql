-- Módulo «Inmuebles», versión 2: el asistente de la casa de Sauces 8 (docs/PLAN_ASISTENTE_CASA.md, entrada 0.0.205).
--
-- 1. Ficha: el mensaje de bienvenida fijo (lo escribe el dueño, el código lo manda tal cual), el enlace de Google Maps, a quién se
--    pasan las ofertas y el número para quien quiere llamar. Los dos últimos son datos personales: viven solo aquí, nunca en el repo.
-- 2. Interesados: quién pidió el contacto para ofertar, quién quería financiamiento (para avisarles si un día se acepta BIESS o
--    crédito), los corredores y quién pidió llamar. Una fila por conversación y tipo.
-- 3. Visitas: estado «por_definir» (el cliente dijo «el fin de semana» sin día ni hora: se espera que confirme) y la hora en que
--    avisó que llegaba.
-- 4. Cola: `no_antes_de` para el horario de atención (un mensaje de las 3 a. m. se responde a las 6:00).
--
-- Todo es aditivo: el código anterior no usa estas columnas y sigue funcionando (se aplica ANTES de desplegar el código).

alter table inmuebles add column if not exists mensaje_bienvenida text;
alter table inmuebles add column if not exists enlace_mapa text;
alter table inmuebles add column if not exists contacto_ofertas text;
alter table inmuebles add column if not exists telefono_llamadas text;

create table if not exists inmuebles_interesados (
    id               bigserial primary key,
    -- Multiempresa (ADR-021): toda tabla nueva lleva su empresa.
    empresa_id       bigint not null default 1 references empresas (id) on delete restrict,
    inmueble_id      bigint not null references inmuebles (id) on delete restrict,
    conversacion_id  bigint references conversaciones (id) on delete restrict,
    contacto_id      bigint references contactos (id) on delete restrict,
    tipo             text not null,
    detalle          text,
    creado_en        timestamptz not null default now(),
    actualizado_en   timestamptz not null default now(),
    constraint ck_inmuebles_interesados_tipo check (tipo in ('oferta', 'financiamiento', 'corredor', 'llamada'))
);
create unique index if not exists uq_inmuebles_interesados_conversacion_tipo
    on inmuebles_interesados (conversacion_id, inmueble_id, tipo) where conversacion_id is not null;
create index if not exists ix_inmuebles_interesados_inmueble on inmuebles_interesados (inmueble_id, tipo, creado_en desc);
alter table inmuebles_interesados enable row level security;

alter table visitas add column if not exists llego_en timestamptz;
alter table visitas drop constraint if exists ck_visitas_estado;
alter table visitas add constraint ck_visitas_estado
    check (estado in ('por_definir', 'solicitada', 'confirmada', 'realizada', 'no_asistio', 'cancelada'));
-- Una visita abierta por conversación y propiedad: ahora también cuenta la que espera que el cliente confirme.
drop index if exists uq_visitas_abierta_por_conversacion;
create unique index if not exists uq_visitas_abierta_por_conversacion
    on visitas (conversacion_id, inmueble_id)
    where estado in ('por_definir', 'solicitada', 'confirmada') and conversacion_id is not null;

alter table cola_mensajes add column if not exists no_antes_de timestamptz;
