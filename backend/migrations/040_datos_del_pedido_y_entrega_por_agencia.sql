-- Lo aprendido en la primera prueba con anuncios (Set 3 en 1, 21–25 nov; docs/ANALISIS_PRUEBA_SET3EN1_2026-11-21.md).
-- Decisiones de Freddy del 2026-11-29 (entrada 0.0.179).
--
-- 1) Datos nuevos del cliente en el lead, que se piden en UN solo mensaje fijo (`datos.texto_pedir_datos_*`):
--    - cedula: para retirar en la agencia de Servientrega. Rocketfy no tiene campo para ella: va en las indicaciones al
--      repartidor (`carrier_observations`) y el dueño la ve en «Datos de envío» al armar el pedido a mano.
--    - correo: opcional; Rocketfy lo acepta como `email`.
--    - telefono_contacto: el celular al que llama Servientrega; si falta, se usa el número de WhatsApp (`telefono`).
--    - datos_solicitados_en: cuándo se le mandó al cliente el mensaje con todos los datos (para no repetirlo).
-- 2) Dos motivos nuevos para pasar a un asesor, para MEDIR: 'pide_domicilio' (en el modo «Solo agencia» el cliente insiste en
--    recibir en su casa u otra forma de envío) y 'otros_productos' (pregunta por otros productos o pide el catálogo).
--
-- Solo AGREGA columnas y amplía una lista (idempotente): el código anterior las ignora.

alter table leads
    add column if not exists cedula               text,
    add column if not exists correo               text,
    add column if not exists telefono_contacto    text,
    add column if not exists datos_solicitados_en timestamptz;

alter table victoria_aprendizaje drop constraint if exists ck_aprendizaje_tipo;
alter table victoria_aprendizaje add constraint ck_aprendizaje_tipo check (tipo in (
    'no_entendio', 'sin_respuesta', 'fuera_de_reglas', 'pidio_asesor', 'cliente_molesto', 'problema_pago',
    'problema_entrega', 'agencia_por_definir', 'gestion', 'cierre_frenado', 'error_proveedor', 'error_sistema',
    'dueno_intervino', 'pide_domicilio', 'otros_productos', 'otro'
));
