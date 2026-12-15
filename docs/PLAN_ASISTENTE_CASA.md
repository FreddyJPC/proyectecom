# Plan de desarrollo: el asistente de la casa de Sauces 8 (versión 2 del módulo Inmuebles)

> **Avance (2026-12-15):** Fases 1, 2 y 3 **hechas** (entrada 0.0.190: migración 043, backend, panel; 2950 tests; lint, build y
> accesibilidad sin violaciones). Fase 5: **hecha** (pruebas automáticas y simulación de 16 casos con la IA real, todos correctos;
> se ajustaron dos detalles de estilo). Pendientes: Fases 0, 4, 6 y 7 (con Freddy).

> Escrito el 2026-12-15, después de que Freddy (Javier Paguay) dio toda la información de la casa y las reglas
> (`docs/INMUEBLE_CASA_SAUCES8.md`). Este plan es para que Claude lo siga paso a paso. Al cerrar cada fase se marca aquí,
> se anota en `docs/BITACORA_INMUEBLES.md` y se hace commit y push. **Nada se despliega sin el visto bueno de Freddy.**

## 0. Decisiones que dan forma al plan

| Tema | Decisión |
|---|---|
| **Número de WhatsApp** | **Camino B: el número de Victoria (+593 96 316 2902), que ya está en la API.** Prueba del 2026-12-15: se intentó enviar desde el +593 99 619 6100 por la API y Meta respondió «Account not registered». Ese número es de la app WhatsApp Business del teléfono de Freddy (como él decía); Meta solo lo lista en el portafolio porque está conectado a la página. El asistente **no puede** usarlo. Hay que conectar el número de Victoria a la página de la casa y crear un anuncio nuevo que lleve ahí. El cliente verá «AzoShop» (Freddy lo aceptó el 2026-11-23). |
| Quién habla | Javier Paguay, hijo del dueño (el papá es el único dueño). Trato directo, sin intermediarios. |
| Dinero | Precio publicado sí; «¿es negociable?» sí; cualquier número, oferta, financiamiento o forma de pago → contacto del papá (contesta pasado las 8 p. m.; si no contesta, avisar a Javier) + aviso por Telegram. |
| Financiamiento (BIESS, hipotecario) | «Por el momento no» + queda anotado como interesado con financiamiento. |
| Llamadas | Solo si el cliente **escribe** que quiere llamar: se le da el número personal de Javier. Detectar llamadas reales: después (I-14). |
| Pasar a una persona | En silencio: no se despide; marca la conversación y avisa por Telegram. Incluye «¿es usted un bot?». |
| Horario | Responde de 6:00 a 1:00 (Ecuador). Lo de 1:00 a 6:00 se responde a las 6:00. |
| Datos personales | El celular del papá y el de Javier van **solo en la base de datos** (ficha de la app), nunca en el repositorio. |

## Fase 0. Preparar Meta (con Freddy; las escrituras, con su permiso)

1. **Conectar el número de Victoria a la página de la casa** (página `1153068301232084`, «Cuentas vinculadas → WhatsApp»; enlace
   que da Meta). Si Meta manda un código de verificación a ese número, llega al chat de Victoria: se lee en el panel
   (Conversaciones) y Victoria no debe contestarle (revisar en ese momento).
2. **Primero intentar cambiar el número en el anuncio que ya existe** (pregunta de Freddy, 2026-12-15): en un anuncio de WhatsApp el
   número de destino se elige en el **conjunto de anuncios** («Inversionistas Guayaquil - WhatsApp.», `120252118114250418`), no en el
   video ni en el texto. Si Meta acepta el cambio, el anuncio conserva su ID, su video y su historial (447 conversaciones); vuelve a
   revisión y puede reiniciar su aprendizaje. Se prueba en Ads Manager (Freddy, con guía) o con la herramienta de Meta en borrador.
   **Solo si Meta no lo permite**, anuncio nuevo con el mismo video y texto (un anuncio publicado no deja cambiar su contenido).
3. El +593 99 619 6100 sigue en el teléfono de Freddy para atender a mano a los interesados de antes.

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
2. **Vincular el anuncio nuevo** (Fase 0) a la propiedad: así el cliente que llega por ese anuncio lo atiende el asistente de la
   casa aunque escriba al número de Victoria (ruteo por anuncio, ya construido).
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
4. **Prueba real:** Freddy entra por el anuncio nuevo (vista previa) desde su celular y revisamos la conversación juntos.

## Fase 7. Encender

- Freddy sube el límite de gasto de su cuenta publicitaria personal para reactivar la campaña.
- **Reactivar o duplicar (revisado el 2026-12-15):** el conjunto gastó $154 entre el 9 de agosto y octubre (447 conversaciones a
  $0,34) y está sin entregar desde fines de octubre por el límite de gasto. Según Meta, un conjunto detenido 7 días o más vuelve a
  aprender al reactivarse, igual que con cambios importantes; así que el aprendizaje acumulado ya no se conserva en ninguno de los dos
  casos. Lo que sí se conserva al reutilizar el anuncio: los «me gusta», comentarios y compartidos de la publicación, y el historial.
  **Plan:** reutilizar el mismo conjunto (cambiando el número) y, si en unas horas no empieza a mostrarse (como pasó con AzoShop el
  30 de noviembre), duplicarlo usando la misma publicación para no perder los comentarios.

## Después (no entra en este plan)
Fotos y videos (Freddy), techo de losa y cisterna (Freddy averigua), mensajes de recuperación (I-12), detectar llamadas (I-14),
recordatorio a los «esperando que el cliente confirme» (I-15), instrucciones editables desde la app (I-10).
