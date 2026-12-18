# Bitácora del módulo «Inmuebles»

> Bitácora propia del módulo de propiedades (pedido de Freddy, 2026-11-23): todo lo de inmuebles se anota aquí para no mezclarlo
> con la tienda. `PROGRESS.md` solo lleva un resumen (ADR-019, entrada 0.0.173 y pendiente #88) y apunta a este archivo.
> El plan original está en `docs/PLAN_INMUEBLE.md`.

## 1. Qué es y para qué sirve

**Hacemos esto para** que los mensajes de los anuncios de propiedades (hoy, la casa en venta en Guayaquil) los atienda un
asistente automático y Freddy no tenga que contestar a mano lo de siempre: dónde queda, cuánto mide, cuántas habitaciones,
mandar fotos, y anotar quién quiere visitarla.

- **No es Victoria.** Es un asistente aparte, con sus propias instrucciones (`backend/src/routes/inmuebles/asistente_prompt.txt`)
  y herramientas. Informa y toma pedidos de visita. **No vende, no negocia, no da rebajas, no se presenta como asesor**, no crea
  pedidos ni toca Rocketfy, y no le llega el seguimiento automático de la tienda.
- **Pensado para un portafolio**: muchas propiedades, cada una con su ficha, sus fotos y sus anuncios. Cuando se venda la casa,
  queda todo listo para subir la siguiente propiedad.
- **La agenda es manual a propósito**: el asistente solo anota lo que el cliente pidió («el sábado en la mañana») y avisa por
  Telegram. Freddy confirma el día y la hora en la Agenda y decide cuándo avisarle al cliente.

## 2. Estado (2026-11-23)

| Parte | Estado |
|---|---|
| Base de datos (migraciones 037 y 038) | **Aplicadas en Supabase** (2026-11-23; 38 migraciones). La 038 quitó el índice viejo de `conversaciones` después de desplegar el código. |
| Backend (asistente, ruteo, agenda, API) | **Desplegado** en Railway (PR #54, despliegue `e9e4fd29`): arranque limpio, `/health` 200. 2713 pruebas. |
| Panel (Propiedades, ficha, Agenda, conversación) | **Desplegado** en Vercel (`dpl_66Mqskw4qFx3noG2kh2URasYqLAM`). |
| Datos de la casa | **Faltan** (ver pendientes I-1 a I-4). Mientras no haya una propiedad publicada ni un anuncio vinculado, todo sigue igual que antes: Victoria atiende todo. |
| Conexión del número / anuncio | **Camino B** (número de Victoria). Falta que el anuncio apunte a ese número y vincularlo en la ficha (I-5, I-7). |
| Forma de hablar del asistente | **La dirá Freddy en detalle** (I-11). Hoy usa las instrucciones genéricas. |

## 3. Cómo funciona (en palabras simples)

1. **¿Quién atiende?** Cada conversación tiene un «asistente»: `ventas` (Victoria) o `inmuebles`. Se decide al llegar el mensaje:
   - si el cliente llegó por un **anuncio vinculado a una propiedad** (en la ficha → «Anuncios de esta propiedad»), lo atiende el
     asistente de inmuebles y ya sabe de qué propiedad se habla, **aunque el anuncio apunte al número de Victoria**;
   - si escribió a un **número de WhatsApp asignado a inmuebles** (Propiedades → «Números de WhatsApp»), también;
   - en cualquier otro caso, Victoria, como siempre.
   El dueño lo puede cambiar a mano en la conversación («Atiende» → «Cambiar quién atiende»).
2. **Qué sabe el asistente**: solo la ficha de la propiedad. Lo que no está, no lo inventa: pasa la conversación al dueño.
3. **Herramientas**: mandar la **ubicación como pin de WhatsApp** (las coordenadas salen de la ficha), mandar **fotos y videos**
   (sin repetir), **registrar un pedido de visita** (nunca la confirma) y **pasar al dueño** (aviso por Telegram).
4. **Precio**: por propiedad, el dueño decide si se dice y si es conversable. Si no se dice, el asistente responde que lo indica
   el propietario y le pasa la conversación. Nunca acepta ni rechaza ofertas.
5. **Agenda**: Por confirmar → Confirmar (día y hora de Ecuador, quién la enseña) → Avisar al cliente (mensaje editable, solo dentro
   de las 24 h de WhatsApp) → Se realizó / No asistió / Cancelar. También se puede agendar a mano a quien llamó por teléfono.
6. **Varios números**: si una propiedad se atiende por otro número, la respuesta sale de ese mismo número. Una persona que escribe
   a dos números del negocio tiene dos conversaciones (una por número); las conversaciones de siempre no cambiaron.

### Piezas del código
- Migración `backend/migrations/037_inmuebles.sql`: `inmuebles`, `inmuebles_material`, `inmuebles_anuncios`, `visitas`,
  `numeros_whatsapp`; en `conversaciones`: `asistente`, `inmueble_id`, `numero_negocio` y la clave única nueva
  `(canal, id_externo, coalesce(numero_negocio,''))`.
- `backend/src/routes/inmuebles/`: `repository.py`, `logica.py` (fichas, fechas en hora de Ecuador, transiciones de la agenda),
  `ruteo.py`, `herramientas.py`, `asistente.py` + `asistente_prompt.txt`, `servicio.py`, `schemas.py`, `api.py`.
- Cambios fuera del módulo: webhook (`numero_negocio` y ruteo), worker (elige el asistente y el número), registro de canales
  (`para(canal, numero)`, `para_conversacion`, envío de ubicación), seguimiento (excluye inmuebles), conversaciones (asistente en
  detalle y lista, filtro).
- Parámetros nuevos (grupo «Inmuebles»): `inmuebles.activo`, `inmuebles.nombre_asistente`, `inmuebles.como_llamar_al_dueno`,
  `inmuebles.texto_paso_al_dueno`, `inmuebles.texto_confirmacion_visita` (81 parámetros en total).
- Panel: menú «Inmuebles» → Propiedades (`/inmuebles`), ficha (`/inmuebles/[id]`), Agenda de visitas (`/agenda`); en cada
  conversación, la sección «Atiende».

## 4. ¿Se puede el camino A (mismo número de la casa, en el teléfono y en la app)? — Verificado 2026-11-23

**Resultado: hoy NO es viable para AzoShop.** Lo que encontré (solo lectura):

- Meta lo llama **«Coexistencia»** (onboarding de usuarios de la app WhatsApp Business): el mismo número sigue en la app del
  teléfono y además lo atiende la API, con los mensajes sincronizados. Requisitos según la documentación oficial de Meta:
  - ser **Solution Partner o Tech Provider** de Meta (proceso de alta con verificación de empresa y revisión de la app);
  - implementar **Embedded Signup** (el «registro incrustado» de Meta, con su ventana de inicio de sesión) en nuestra app;
  - app WhatsApp Business 2.24.17 o superior; y webhooks extra (`history`, `smb_message_echoes`, `smb_app_state_sync`).
- El conector de WhatsApp que tenemos lo dice explícitamente: **no hace migraciones ni coexistencia**.
- El portafolio AzoShop **no tiene la verificación de empresa** (requisito para ser Tech Provider).

**Conclusión y recomendación:** dejar el camino A como posible mejora futura (si algún día AzoShop se verifica y se hace Tech
Provider) y elegir entre:
- **C — número nuevo solo para propiedades (recomendado):** un chip nuevo registrado en la API (el conector sí puede: agregar →
  verificar → registrar, con confirmación de Freddy), con su nombre visible propio. Se registra en «Números de WhatsApp» con el
  asistente de inmuebles y se cambia el número del anuncio. Ventaja: identidad propia, no se mezcla con AzoShop.
- **B — usar el número de Victoria:** vincular el anuncio a la propiedad en su ficha (ya funciona, sin chip nuevo). Contra: el
  cliente ve «AzoShop» al escribir sobre una casa, y hay que vincular la página de la casa a ese número.

Dato útil: la campaña de la casa («Campaña Casa Guayaquil - Mensajes», cuenta publicitaria personal `853869848927360`) está activa
pero **frenada por el límite de gasto de la cuenta**; trajo 447 conversaciones a $0,34. Reactivarla = subir el límite (al final).

## 5. Pendientes (las dudas de Freddy y lo que falta)

| # | Qué | Quién |
|---|---|---|
| I-1 | ~~Información~~ **HECHA 2026-12-15** (ficha `CASA-GYE-01` en producción). Faltan solo **fotos/videos** y dos datos (techo de losa, cisterna). Antes: **Información de la casa**: dirección o sector, cómo llegar, enlace de Google Maps, metros de terreno y de construcción (frente × fondo), pisos, habitaciones, baños, parqueo, si es zona comercial, servicios, papeles al día, preguntas que siempre hacen y sus respuestas, y fotos o videos (MP4). | Freddy |
| I-2 | **Precio**: ¿el asistente lo dice? ¿dice que es conversable o lo deja a Freddy? (en la ficha: «Que el asistente diga el precio» y «¿Es conversable?»). | Freddy |
| I-3 | **Cómo se presenta**: sin nombre, «el equipo de la casa» u otro nombre (parámetro «Nombre del asistente de inmuebles»), y cómo nombra al dueño («el propietario», «Freddy»…). | Freddy |
| I-4 | **Visitas**: días y horas en que se puede visitar y quién la enseña (en la ficha). Revisar el texto del mensaje de visita confirmada (parámetro). | Freddy |
| I-5 | **HECHO 2026-12-15 (0.0.207): el anuncio ya apunta al número de Victoria.** ~~Decidir B o C~~ **DECIDIDO 2026-11-23: camino B** (el anuncio de la casa apunta al número de Victoria y se vincula a la propiedad en su ficha). A Freddy no le importa que se vea «AzoShop»: el asistente puede saludar como «le habla Freddy». Falta que el anuncio apunte al número de Victoria (hoy apunta al WhatsApp Business del teléfono). | Freddy, con guía |
| I-6 | ~~Desplegar~~ **HECHO 2026-11-23**: migración 037 → código (PR #54, Railway `e9e4fd29`, Vercel `dpl_66Mqskw4…`) → migración 038. | — |
| I-7 | **HECHO 2026-12-15** (ficha cargada y anuncio vinculado). Antes: **Cargar la ficha** de la casa en la app, publicarla y vincular el anuncio `120252118114240418` (si es camino B) o registrar el número (camino C). | Freddy o Claude con los datos |
| I-8 | **HECHO en parte 2026-12-15:** 16 casos simulados con la IA real y una prueba real por WhatsApp (ubicación con tres mensajes seguidos). Lo demás se verá con clientes reales. Antes: **Probar con la IA real** antes de reactivar: preguntas típicas, «¿dónde queda?», «mándeme fotos», «quiero visitarla», «dígame usted la hora», una oferta de precio, una pregunta que no está en la ficha. Hoy solo hay pruebas con una IA simulada. | Claude |
| I-9 | **Reactivar la campaña** (subir el límite de gasto de la cuenta personal) cuando todo lo anterior esté listo. | Freddy |
| I-11 | **HECHO 2026-12-15 (versión 2, 0.0.205).** Antes: **Cómo actúa el asistente (lo dirá Freddy en detalle):** cómo habla y se presenta («Hola, buenos días/tardes/noches, le habla Freddy»), qué decir y qué no, y sobre todo: **cuando necesite a una persona NO debe decir «le paso con un asesor»: se queda callado y marca la conversación para gestión** (hoy, al pasar al dueño, se despide con una frase). Se ajusta en `asistente_prompt.txt` y en la herramienta `pasar_al_dueno`. | Freddy explica; Claude ajusta |
| I-12 | **Mensajes de recuperación** («¿sigue interesado?») para interesados que dejaron de responder: definir reglas (a quién, cuándo, cuántas veces); fuera de las 24 h necesitan plantilla aprobada por Meta (texto a aprobar por Freddy). | Por decidir (Freddy) |
| I-13 | **Futuro: aceptar crédito hipotecario de banco o BIESS.** Hoy no (se quiere lo más directo, sin avalúos ni trámites). Los clientes que pregunten quedan anotados como «interesado con financiamiento» para avisarles si cambia. | Decisión futura (dueño) |
| I-14 | **Detectar llamadas** al número del asistente: Freddy lo aprueba aunque afecte a AzoShop (2026-12-15). Investigado en la documentación oficial de Meta (Calling API): (1) las llamadas de clientes a la empresa **no cuestan**; (2) se activa por número y se recibe el aviso `calls`; la llamada se puede **rechazar** y enseguida mandar el mensaje con el número personal de Javier; (3) **requisitos**: número en la API (sí), app suscrita (sí), **método de pago en la cuenta de mensajería** (sin verificar) y **límite diario de al menos 2 000 destinatarios** (sin verificar; una empresa sin verificación suele empezar en 250 → probablemente hoy **no se cumple**); (4) **desviar la llamada a otro celular** no viene de fábrica: solo con un proveedor de telefonía por SIP (p. ej. Twilio), que cobra por minuto y llama al celular desde otro número. | Verificar límite y método de pago; luego construir |
| I-15 | **Estado HECHO (0.0.205); falta el recordatorio con plantilla.** **Visitas «esperando que el cliente confirme»** (dijo «el fin de semana», «entre lunes y martes»): estado nuevo en la agenda y, más adelante, recordatorio con plantilla (junto con I-12). | Construir el estado; plantilla después |
| I-16 | **Idea para analizar a futuro (no planteada ni analizada): embudo propio de la casa** dentro del módulo Inmuebles, por ejemplo «preguntó → pidió visita → visitó → ofertó → vendida/descartada», para ver en qué paso se quedan los interesados y medir el anuncio. NO usar los «leads» de la tienda (son de productos: cotización, pago, envío, Rocketfy) para no mezclar las dos cosas. Hoy esa gestión la cubren la Agenda de visitas, «Interesados» y las conversaciones. Antes de construir: definir con Freddy las etapas, quién mueve cada una (el asistente, el dueño o los hechos) y qué se quiere ver. Recordatorios de la casa (0.0.214) ya en producción y **encendidos** el 2026-12-16. | Por analizar (Freddy) |
| I-10 | Más adelante: recordatorio de la visita el día anterior (necesita una **plantilla aprobada por Meta**: texto a aprobar por Freddy); instrucciones del asistente editables desde la app (hoy se cambian en el archivo); probar el asistente desde la app como «Probar con Victoria». | Por decidir |

## 6. Historial

| Fecha | Qué |
|---|---|
| 2026-11-23 | Idea asentada (`docs/PLAN_INMUEBLE.md`). Revisado en Meta: campaña de la casa frenada por límite de gasto; coexistencia (camino A) requiere ser Tech Provider + Embedded Signup → no viable hoy. Construido el módulo completo: migración 037, asistente, ruteo por anuncio y por número, respuestas desde el número correcto, agenda manual con aviso al cliente, API y panel. 2713 pruebas; lint, build y accesibilidad sin violaciones. Sin desplegar. |
| 2026-11-23 | Freddy elige el **camino B** (número de Victoria; puede saludar «le habla Freddy») y pide desplegar. Agregada la seguridad por filas (RLS) a las 5 tablas nuevas y el borrado del índice viejo pasado a una migración **038** aparte (el código anterior lo usaba). **Desplegado:** 037 en Supabase → PR #54 fusionado → Railway `e9e4fd29` (arranque limpio, BotWorker y scheduler, `/health` 200) y Vercel → 038 en Supabase (queda solo la clave única nueva; 24 conversaciones intactas, todas de Victoria). Anotado I-11: Freddy dará después cómo debe hablar el asistente y que, cuando necesite a una persona, **se quede callado y marque la conversación** en vez de decir «le paso con un asesor». **No probado** con la IA real ni con un mensaje real. |
| 2026-12-15 | Revisado el estado en producción: **ninguna propiedad cargada**, 0 fotos, 0 anuncios vinculados, 0 visitas, 0 conversaciones del asistente; la campaña de la casa sigue frenada por el límite de gasto. Freddy empezó a dar la información de la casa (precio, distribución, medidas, ubicación, reglas de dinero y visitas, cómo se presenta): guardada en `docs/INMUEBLE_CASA_SAUCES8.md` (sin el celular del papá, que va solo en la app). Nuevas reglas que cambian el asistente: habla **como Javier, hijo del dueño**; ante ofertas o dinero **pasa el contacto del papá** (contesta pasado las 8 p. m.); mensaje de bienvenida fijo con el enlace de Maps. Dudas abiertas en ese archivo, §6. |
| 2026-12-15 | Freddy respondió las dudas (Maps, desocupada, un solo medidor, solo venta completa, 20–25 años, no se inunda, local 2,5 × 4 m, primo Stalin, horario 6:00–1:00, BIESS «por ahora no» con anotación de interesados, silencio ante «¿es un bot?»). Coordenadas sacadas del enlace de Maps (se habilitó `maps.app.goo.gl` en la red del entorno de Claude, con su aprobación). Quedan: fotos y videos, techo de losa, cisterna, corredores, crédito hipotecario de banco, reparto de servicios entre inquilinos y aprobar el mensaje de bienvenida. |
| 2026-12-15 | Más respuestas: corredores e inmobiliarias → «por ahora no, si lo necesitamos los contactamos»; crédito hipotecario de banco → por ahora no (futuro posible, I-13); servicios con un solo medidor → se reparten por acuerdo según el uso; **mensaje de bienvenida aprobado**. Nuevo pendiente I-12: mensajes de recuperación. |
| 2026-12-15 | Respuestas finales: llamadas → por mensaje, y si insiste en llamar, el número personal de Javier (solo en la app); se entrega vacía; una sola escritura; mensaje de visita confirmada aprobado («le recibe mi primo» + «me avisa cuando esté por llegar»), con aviso por Telegram cuando el cliente llega. Revisada la documentación de Meta sobre llamadas: detectarlas exige activar la función de llamadas en el número (I-14). **Información completa para construir.** |
| 2026-12-15 | Freddy aprueba detectar llamadas (I-14, investigado: requisitos de Meta probablemente no cumplidos hoy; desvío a celular solo con proveedor SIP de pago). Reglas nuevas de visitas: horas aproximadas → proponer una concreta («¿le agendo a las 5:30?»); días vagos → «quedo atento a su confirmación» y estado «esperando que el cliente confirme» (I-15); cambios y cancelaciones → Telegram. |
| 2026-12-15 | **Cambio de camino: B → C.** Verificado en Meta: la página de la casa está conectada al número **+593 99 619 6100**, el anuncio de la casa ya lleva a ese número y el número ya está en la API (portafolio AzoShop, cuenta de WhatsApp propia). Se usa ese número para la casa: no hay que crear un anuncio nuevo y el cliente no ve «AzoShop». Para llamadas se da el número personal de Javier. Plan detallado en `docs/PLAN_ASISTENTE_CASA.md`. |
| 2026-12-15 | **Prueba del número de la casa: no sirve para el asistente.** Freddy le escribió al +593 99 619 6100 desde su celular y se intentó responder por la API: Meta dijo «Account not registered». Es un número de la app WhatsApp Business de su teléfono (él lo sigue usando); Meta solo lo lista en el portafolio por estar conectado a la página. **Se vuelve al camino B** (número de Victoria): falta conectarlo a la página de la casa y crear un anuncio nuevo (Fase 0 del plan). |
| 2026-12-15 | **Construida la versión 2 (entrada 0.0.205, sin desplegar):** migración 049, asistente que habla como Javier, bienvenida fija por código, ofertas al contacto del papá, interesados (oferta, financiamiento, corredor, llamada), visitas «esperando al cliente», aviso de llegada y cancelación, paso al dueño en silencio, horario 6:00–1:00; panel con los campos nuevos, «Interesados» y la agenda. Pruebas automáticas: 2950. **Falta la prueba con la IA real** (clave de pruebas vencida) y las fases con Freddy (conectar el número de Victoria a la página, cambiar el número del anuncio, cargar la ficha, desplegar). Simulación lista con 16 casos (en el entorno de Claude, fuera del repositorio). |
| 2026-12-15 | **Prueba con la IA real (simulación, 16 casos):** Freddy renovó la clave de pruebas (la anterior venció el 9 de diciembre: duraba 30 días) y se corrió `backend/tools/inmuebles/simular_asistente_casa.py` en otra sesión. Los 16 casos se portaron como el plan: bienvenida fija, parqueo, ubicación por pasos (calle exacta solo al insistir), negociable → contacto del papá, oferta, BIESS, venta solo completa, inmobiliaria, inundaciones, renta, llamada, «¿es un bot?» → silencio, hora aproximada → «¿le agendo a las 5:30?», fin de semana → por definir, llegada, dato que no está (techo) → silencio. Ajustes de estilo: no cerrar con preguntas de relleno y respetar el género del cliente («recibirle/recibirla»). Falta la prueba con un número real. |
| 2026-12-18 | **Revisión de los 40 chats reales (#55–#94) y correcciones (entrada 0.0.216, desplegada el mismo día, PR #76):** «negociable» en vez de «conversable»; «Le mandé las fotos» sin números ni «no hay videos»; el papá siempre «el dueño de la casa», con su número, sin «condiciones» ni «formas de pago» y solo cuando el cliente quiere negociar; no repetir y responder corto (o nada) a «ok/gracias»; «vivienda y local comercial (uso de suelo comercial)» en vez de «mixto»; saludo por la hora real; sin aviso de Telegram por cada recordatorio; Victoria pregunta «¿En qué le puedo ayudar?» ante un enlace sin contexto. Hallazgos: 16 chats empiezan con las preguntas automáticas genéricas del anuncio («¿Costo de los servicios?», «¿Puedo reservar una cita?», «¿Qué servicios ofrecen?»), que Freddy cambia en el Administrador de anuncios por una sola: «Hola, quiero más información»; el primer recordatorio funcionó (Salo respondió a los 7 minutos). |
