# Plan de desarrollo: el asistente de la casa de Sauces 8 (versión 2 del módulo Inmuebles)

> Escrito el 2026-12-15, después de que Freddy (Javier Paguay) dio toda la información de la casa y las reglas
> (`docs/INMUEBLE_CASA_SAUCES8.md`). Este plan es para que Claude lo siga paso a paso. Al cerrar cada fase se marca aquí,
> se anota en `docs/BITACORA_INMUEBLES.md` y se hace commit y push. **Nada se despliega sin el visto bueno de Freddy.**

## 0. Decisiones que dan forma al plan

| Tema | Decisión |
|---|---|
| **Número de WhatsApp** | **Camino C: el número propio de la casa, +593 99 619 6100.** La página de la casa ya está conectada a ese número, el anuncio ya lleva ahí (verificado en Meta el 2026-12-15) y el número ya está en la API (registrado en el portafolio AzoShop, en su propia cuenta de WhatsApp). **No hay que crear un anuncio nuevo.** Reemplaza al camino B (número de Victoria) del 2026-11-23. |
| Quién habla | Javier Paguay, hijo del dueño (el papá es el único dueño). Trato directo, sin intermediarios. |
| Dinero | Precio publicado sí; «¿es negociable?» sí; cualquier número, oferta, financiamiento o forma de pago → contacto del papá (contesta pasado las 8 p. m.; si no contesta, avisar a Javier) + aviso por Telegram. |
| Financiamiento (BIESS, hipotecario) | «Por el momento no» + queda anotado como interesado con financiamiento. |
| Llamadas | Solo si el cliente **escribe** que quiere llamar: se le da el número personal de Javier. Detectar llamadas reales: después (I-14). |
| Pasar a una persona | En silencio: no se despide; marca la conversación y avisa por Telegram. Incluye «¿es usted un bot?». |
| Horario | Responde de 6:00 a 1:00 (Ecuador). Lo de 1:00 a 6:00 se responde a las 6:00. |
| Datos personales | El celular del papá y el de Javier van **solo en la base de datos** (ficha de la app), nunca en el repositorio. |

## Fase 0. Verificaciones en Meta antes de programar (lectura; lo que escriba, con permiso)

> **Revisado el 2026-12-15 (solo lectura):** Meta muestra el +593 99 619 6100 como **registrado en la API** («Ready to send»),
> en una cuenta de WhatsApp sin nombre del portafolio AzoShop, y esa cuenta **no está suscrita** a nuestra app «AzoShop Bot»
> (la de Victoria sí). Freddy creía que era un número normal de la app del teléfono: lo más probable es que en algún momento
> quedó registrado en la API, y por eso ya no funciona en su teléfono (no verificado cuándo ni cómo). Si es así, **hoy los
> mensajes que lleguen a ese número no los ve nadie** (la campaña está frenada, así que por ahora no se pierde nada).
> **Orden obligatorio:** primero registrar el número en `numeros_whatsapp` como `inmuebles` (Fase 4) y **después** suscribir la
> cuenta; al revés, Victoria contestaría a los clientes de la casa.

1. Que **nuestra app** reciba los mensajes del número de la casa: que esté suscrita a la cuenta de WhatsApp de ese número
   (hoy en la base no hay ninguna conversación de ese número). Si no lo está, suscribirla (`whatsapp_biz_subscribe_webhook`)
   **pidiendo confirmación**: es una escritura sin deshacer.
2. Que el token del servidor (`WHATSAPP_API_TOKEN`) pueda **enviar** desde ese número (el código ya sabe responder desde otro
   número: `get_whatsapp_client_para`). Si no tiene permiso, Freddy le asigna el activo al usuario del sistema en Meta (con guía).
3. Ver el **nombre visible** del número («Freddy Paguay») y la foto de perfil.
4. Anotar el `phone_number_id` del número de la casa para registrarlo en `numeros_whatsapp` (Fase 4).

## Fase 1. Base de datos (migración 043, archivo nuevo; no se toca ninguna migración aplicada)

- `inmuebles`: columnas nuevas `mensaje_bienvenida` (texto fijo aprobado), `enlace_mapa` (enlace de Google Maps),
  `contacto_ofertas` (a quién se pasan las ofertas: número y horario; dato personal, solo en la base), `telefono_llamadas`
  (número para quien quiere llamar; dato personal, solo en la base).
- Tabla nueva `inmuebles_interesados`: `inmueble_id`, `conversacion_id`, `contacto_id`, `tipo` (`oferta` | `financiamiento` |
  `corredor` | `llamada`), `detalle`, `creado_en`; una fila por conversación y tipo. Sirve para la lista «interesados con
  financiamiento» (avisarles si un día se acepta BIESS) y para medir.
- `visitas`: estado nuevo `por_definir` («esperando que el cliente confirme»: dijo «el fin de semana» sin día ni hora) y columna
  `llego_en` (cuándo avisó que llegó).
- `cola_mensajes`: columna `no_antes_de` (para el horario: el mensaje de las 3 a. m. se procesa a las 6:00).
- Seguridad por filas (RLS) en la tabla nueva, como en las demás de inmuebles.

## Fase 2. Backend

1. **Cómo se presenta.** Parámetros: `inmuebles.nombre_asistente` = «Javier Paguay» y una frase de quién es («hijo del dueño»).
   Reescribir `routes/inmuebles/asistente_prompt.txt` con las reglas de `docs/INMUEBLE_CASA_SAUCES8.md`:
   saludo según la hora, trato de usted, mensajes cortos, sin emojis; ubicación por pasos (primero el enlace, la dirección exacta
   solo si insisten); seguridad con la respuesta sincera; venta solo completa; corredores; motivo de la venta; nunca opinar de
   una cifra; nunca decir que es una persona.
2. **Mensaje de bienvenida fijo.** En el primer turno de una conversación de inmuebles, el **código** (no la IA) manda
   `mensaje_bienvenida` con el saludo según la hora de Ecuador y el enlace de Maps. Después la IA solo responde lo que la
   bienvenida no cubrió (o nada).
3. **Herramientas nuevas o cambiadas** (`routes/inmuebles/herramientas.py`):
   - `pasar_contacto_para_ofertas`: le da a la IA el contacto del papá y su horario para decirlo con sus palabras; anota
     `oferta`; avisa a Javier por Telegram.
   - `anotar_interes` (`financiamiento` | `corredor`): anota y devuelve qué responder («por el momento no…» / «por ahora no
     estamos interesados…»); en `corredor`, Telegram.
   - `dar_telefono_para_llamar`: solo si el cliente pide llamar; devuelve el número personal; anota `llamada`.
   - `solicitar_visita`: acepta `por_definir` (días vagos) y la hora concreta propuesta («¿le agendo a las 5:30?»).
   - `cambiar_visita` (cambio o cancelación del cliente) y `avisar_llegada` («ya estoy llegando», «ya llegué»): Telegram
     inmediato.
   - `pasar_al_dueno` **en silencio**: marca la conversación y avisa; el asistente no escribe nada más (hoy se despide).
4. **Horario 6:00–1:00.** Parámetros `inmuebles.hora_inicio` (6) y `inmuebles.hora_fin` (1). Si llega un mensaje fuera de
   horario, la tarea se encola con `no_antes_de` = las 6:00 siguientes. **Solo para inmuebles**; Victoria no cambia.
5. **Mensaje de visita confirmada.** Parámetro `inmuebles.texto_confirmacion_visita` con el texto aprobado (con `{fecha}`,
   `{hora}` y el enlace de Maps).
6. **Menos costo:** instrucciones en caché (como Victoria) y ficha compacta.

## Fase 3. Panel (frontend)

- Ficha de la propiedad: campos nuevos (bienvenida, enlace de Maps, contacto para ofertas, teléfono para llamadas).
- Sección «Interesados» por propiedad, con filtro por tipo (sobre todo «con financiamiento»).
- Agenda: el estado «Esperando que el cliente confirme» y la hora de llegada.
- Mobile-first, explicaciones en ⓘ, `npm run lint`, `npx next build`, auditoría de accesibilidad sin violaciones y capturas.

## Fase 4. Datos (con el visto bueno de Freddy; escritura en producción)

1. Cargar la ficha de la casa (`CASA-GYE-01`) con todo lo de `docs/INMUEBLE_CASA_SAUCES8.md`, coordenadas −2.132048,
   −79.905200, los dos teléfonos y la bienvenida aprobada.
2. Registrar el número de la casa en `numeros_whatsapp` con el asistente `inmuebles`.
3. Vincular el anuncio `120252118114240418` a la propiedad (por si algún día el anuncio apunta a otro número).
4. Freddy sube las fotos y los videos desde la ficha.

## Fase 5. Pruebas

- Pruebas automáticas de todo lo nuevo + la suite completa del backend (hoy 2929).
- **Prueba con la IA real** (sin clientes, con la clave de pruebas), con estos casos, y mostrarle a Freddy las respuestas:
  «estoy interesado», «¿dónde queda exactamente?» (insistiendo), «¿es negociable?», «le ofrezco 70 mil», «¿acepta BIESS?»,
  «¿me vende solo el local?», «soy de una inmobiliaria», «¿se inunda?», «¿cuánto da de renta?», «¿le puedo llamar?»,
  «¿es usted un bot?», «quiero verla a eso de las 5», «el fin de semana le visito», «ya estoy llegando», una pregunta que no está
  en la ficha, y un mensaje a las 3 a. m.

## Fase 6. Despliegue (solo con el visto bueno de Freddy)

1. Migración 043 en Supabase (antes del código; las columnas nuevas no estorban al código viejo).
2. Pull request, fusión, Railway (reconectar la fuente y revisar los logs) y Vercel.
3. Datos de la Fase 4.
4. **Prueba real:** Freddy escribe desde su celular al número de la casa y revisamos la conversación juntos.

## Fase 7. Encender

- Freddy sube el límite de gasto de su cuenta publicitaria personal para reactivar la campaña.

## Después (no entra en este plan)
Fotos y videos (Freddy), techo de losa y cisterna (Freddy averigua), mensajes de recuperación (I-12), detectar llamadas (I-14),
recordatorio a los «esperando que el cliente confirme» (I-15), instrucciones editables desde la app (I-10).
