# CLAUDE.md — directrices para trabajar en PROYECTECOM

> Este archivo lo lee Claude al empezar cada sesión. Es el "manual de
> operación": qué es el proyecto, cómo trabajar con Freddy, qué reglas no se
> rompen y qué puede (y qué no puede) controlar Claude hoy. Si algo cambia,
> se actualiza aquí. Para el detalle técnico e histórico, la fuente de
> verdad es `PROGRESS.md`.

## 1. Qué es el proyecto
**PROYECTECOM** es el sistema operativo de **AzoShop** (dropshipping en
Ecuador, venta por WhatsApp con cobro contra entrega, logística con
Rocketfy). Piezas en un **monorepo** (ADR-008):

| Carpeta | Qué es | Producción |
|---|---|---|
| `backend/` | API Flask + webhooks + jobs + bot Victoria (Claude) | Railway |
| `frontend/` | Dashboard Next.js (pedidos, incidencias, catálogo, métricas, conversaciones) | Vercel |
| `tienda/` | Tienda pública azoshopec.com (Next.js, solo lee `/publico/*`; ADR-020 F2) | Vercel `azoshop-tienda` (proyecto aparte; sin dominio hasta el cambio, #107) |
| `docs/`, `docs_para_claude/` | Documentación del proveedor y del proyecto | — |

Base de datos: **Supabase** (Postgres). Migraciones en `backend/migrations/`.

## 2. Qué leer al retomar el contexto (en este orden)
1. Este archivo.
2. `PROGRESS.md`: sección 5 (pendientes), sección 4 (últimas entradas del
   historial) y la sección de la fase que se esté tocando.
3. `docs/DESPLIEGUE.md` si el tema es producción.
4. `frontend/AGENTS.md` antes de tocar el frontend (esta versión de Next.js
   tiene cambios incompatibles; leer la guía en `node_modules/next/dist/docs/`).
   Lo mismo con `tienda/AGENTS.md` y `tienda/README.md` antes de tocar la tienda.
5. `RESUMEN_FASE1.md` para una visión general en lenguaje llano.

## 3. Cómo trabajar con Freddy
- **Hablar en español.** Freddy retoma el proyecto después de tiempos largos:
  **explicar siempre qué es cada cosa y para qué sirve** antes de proponer
  cambios. Sin jerga sin explicar.
- Ir **paso a paso**, una cosa a la vez, y dar una recomendación clara en
  vez de listas de opciones.
- **Siempre una sección "Hacemos esto para…"** (pedido por Freddy el
  2026-11-01): cada vez que se haga o proponga algo, incluir en la respuesta
  una parte corta que diga **para qué sirve** y qué problema resuelve, antes
  de entrar en los pasos.
- Los conceptos nuevos se anotan en `docs/CONCEPTOS_TECNICOS.md`.
- Las decisiones se anotan en `PROGRESS.md` (ADR en la sección 2, fila nueva
  en el historial de la sección 4, pendientes en la sección 5).
- Ser honesto sobre lo que no se pudo verificar o probar.
- Pronombres: neutros si no están dados.

## 4. Reglas que no se rompen
**Calidad de lo que se construye (pedido por Freddy el 2026-12-11)**
- En cada cosa que se desarrolle, aplicar las **mejores prácticas** en todo:
  URLs limpias y estables, buena forma de servir el contenido (caché,
  rendimiento, SEO), diseño **escalable**, y código **limpio, mantenible y
  modular** (cada pieza con una sola responsabilidad, sin duplicar lógica).
- No construir lo que no aporta: si algo no tiene uso real (por ejemplo, los
  enlaces y productos de la tienda vieja, que nunca tuvo clientes), no se hace,
  y si ya se hizo se quita en vez de mantenerlo.

**Seguridad**
- Nunca escribir valores de secretos en el repo, en commits, en la bitácora
  ni en el chat. Solo nombres de variables. `backend/.env` está ignorado por
  git; la plantilla es `backend/.env.example`.
- Si Freddy pega un secreto en el chat, avisarle y recomendar rotarlo.
- Los secretos de producción viven en Railway/Vercel/Supabase, no en el código.

**Dominio (Rocketfy / pedidos)**
- **Nunca duplicar pedidos reales.** Ante duda sobre si Rocketfy creó un
  pedido, detenerse y pedir revisión manual (idempotencia, ADR-007).
- **El dinero es siempre `Decimal`/string**, nunca `float`.
- **Validar la dirección (ciudad/cantón) antes** de enviar a Rocketfy.
- El webhook de Rocketfy **siempre responde 200** a una petición autenticada
  (más de 10 fallos acumulados y Rocketfy deja de avisar para siempre).
- **Un producto de cierre manual (producto propio, ADR-012) NUNCA crea un pedido en
  Rocketfy:** su venta se guarda en `ventas` y pasa al dueño («Por gestionar»). El
  total (subtotal + envío) y el stock los calcula el código, nunca la IA.
- El webhook de WhatsApp exige la firma `X-Hub-Signature-256`
  (`WHATSAPP_APP_SECRET`); falla cerrado.
- Un solo worker de gunicorn (el bot y los jobs viven en el mismo proceso).
- **Multicanal (ADR-014):** una persona es un `contactos` (único, permanente) y cada canal por el que escribe es una
  `conversaciones` (`canal` + `id_externo`). **Canal** (por dónde conversa: whatsapp/instagram/messenger) **no es
  origen** (cómo llegó: anuncio/directo). Se envía siempre por `integrations/canales.py` (`registro.para(canal)`), nunca
  llamando directo al cliente de WhatsApp. **No borrar conversaciones, leads ni contactos**: la base lo impide; solo
  `mensajes` y la cola son depurables. En las pruebas, limpiar con `tests/helpers_db.py`.
- **Leads (ADR-015):** la temperatura se cambia SIEMPRE por `routes/leads/sql.py::fijar_temperatura` (deja el historial); el dueño
  manda sobre los hechos y estos sobre Victoria; «ganado» lo pone la venta, nunca la IA. **Nunca escribirle a un cliente por
  iniciativa propia sin pasar por el seguimiento (`jobs/seguimiento`)**: respeta «no contactar», un envío de cada tipo por
  contacto de por vida, tope y horario, y viene apagado. No crear ni cambiar plantillas de Meta sin el visto bueno de Freddy al texto.
- **Tienda web (ADR-020):** `/publico/*` es lo único sin login además de `/health` y los webhooks, y solo lectura. Responde con
  **lista blanca de campos** (servicio + esquema): nunca costos, proveedor, márgenes, notas internas ni la foto de Rocketfy. Un campo
  nuevo hacia la web se agrega a propósito en los dos lugares y lo cubre el test de fugas (`tests/unit/routes/publico`). Un producto
  sale en la web solo si el dueño lo marcó, está activo (o agotado) y tiene una foto subida.
- **Multiempresa y permisos (ADR-021, F4):** **toda tabla nueva lleva `empresa_id bigint not null default 1`** con llave a
  `empresas` (lo vigila `tests/unit/test_empresas_en_tablas.py`). Solo entra al panel quien está en `usuarios_empresa` (dueño /
  asesor / solo lectura); los permisos se deciden SOLO en `src/config/acceso.py`: **una ruta nueva que cambia algo queda solo para
  el dueño** salvo que se agregue a propósito a la lista del asesor. El negocio nunca queda sin dueño. **No escribir «AzoShop» en
  textos para el cliente ni en instrucciones de IA**: se usa `negocio.nombre()` (`src/config/negocio.py`) o `{nombre_negocio}` en
  las instrucciones de Victoria. En las pruebas la cuenta es dueña; para probar permisos, `como_rol(...)` o el marcador `acceso_real`.
  **Única excepción aprobada (entrada 0.0.181):** el aviso del envío «ya está en la agencia» (`routes/webhooks/aviso_agencia.py`,
  plantilla `pedido_en_agencia`): una vez por pedido, nunca a «no contactar», con interruptor `entrega.avisar_cliente_en_agencia`.
- **Una venta, varios pedidos (entrada 0.0.181):** Rocketfy separa los productos de proveedores distintos; cada pedido es una fila de
  `pedidos` con `lead_id`. El segundo se une SOLO con «Unir otro pedido de esta venta» (`adicional=true`); la venta queda entregada
  (`ventas.entregada_en`) cuando todos sus pedidos lo están. «Rechazar» solo antes de «Preparado» (estados 1, 2, 11, 12, 14).
- **Costo logístico (entrada 0.0.183):** el costo de despachar un pedido de Rocketfy = (envío + logística) × (1 + IVA), de los
  Ajustes y corregible por producto (`routes/ventas/origen.py::costo_logistico`). Cada **bodega** es un pedido aparte y paga su
  despacho; Victoria **no cierra** una venta con productos de bodegas distintas (pasa al asesor). **La bodega NO se deduce del SKU**
  (entrada 0.0.187): solo cuenta como distinta la que el dueño anota en la ficha. Al cliente nunca se le cobra extra.
- **Victoria (ADR-018):** es parte del equipo; nunca dice que es un bot ni «le paso con un humano»: dice «un asesor» (si el cliente pregunta en
  serio si es una persona o un sistema, no lo niega). Solo habla del negocio. Toda salida a un asesor va por `pasar_a_asesor` (con `tipo` y
  `motivo`) y queda en `victoria_aprendizaje`; anotar nunca frena una venta. Victoria **nunca nombra ni confirma una agencia de Servientrega**:
  la define el dueño en «Datos de envío». **Entrega (entradas 0.0.179 y 0.0.187):** el modo lo decide el parámetro `entrega.modo` (de fábrica «Agencia
  primero»: Victoria pregunta a qué agencia y, si el cliente prefiere su casa, lo acepta sin pasar al asesor y le pide los datos de domicilio; solo
  en «Solo agencia» pasa al asesor con tipo `pide_domicilio`); los datos del pedido se piden con el mensaje FIJO de Parámetros (uno para agencia y
  otro para domicilio, `pedir_datos_pedido`; nunca se repite), la cédula y el celular son obligatorios y el correo opcional; al cliente se le dice
  «ciudad», nunca «cantón».

- **Combo y anuncios (entrada 0.0.187):** si un producto tiene precio por cantidad («2 por $55»), Victoria lo ofrece una vez al
  presentarlo (parámetro `precios.mencionar_por_cantidad`, encendido de fábrica). El trabajo `meta_anuncios` vincula solo un anuncio nuevo al
  producto de su conjunto o campaña (nunca pisa un vínculo existente; ante la duda no vincula) y avisa si los anuncios activos dejan de gastar
  (R10). Las dos cosas solo funcionan con la lectura de anuncios encendida (permisos `ads_read`, F0b).

- **Inmuebles (ADR-019):** las conversaciones de propiedades las atiende un asistente APARTE de Victoria
  (`routes/inmuebles/`): informa y anota visitas, nunca vende, negocia ni confirma una visita (la confirma el dueño en la
  Agenda). Quién atiende lo decide el anuncio o el número (`numeros_whatsapp`); la respuesta sale del mismo número
  (`registro.para_conversacion`). Bitácora propia: `docs/BITACORA_INMUEBLES.md`. **Versión 2 (entrada 0.0.205, casa de Sauces 8):**
  habla en primera persona como la persona del parámetro (Javier, hijo del dueño) pero **nunca dice que es una persona**: si el cliente
  pregunta o insinúa que es un bot, **pasa al dueño en silencio**; todo paso al dueño es en silencio (sin despedida). La bienvenida la manda
  el CÓDIGO tal cual (ficha). Ante cualquier cifra u oferta no opina: pasa el «contacto para ofertas» de la ficha. Los teléfonos de la
  ficha son datos personales: **solo en la base, nunca en el repositorio**. Horario de atención por parámetro (`inmuebles.hora_inicio/fin`). **Entrada 0.0.208:** si alguien escribe al número de Victoria por una propiedad, Victoria usa
  `pasar_a_propiedades` y el asistente responde en el mismo turno; el nombre del perfil de WhatsApp pasa por `nombre_para_saludar`. **Entrada 0.0.214:** recordatorios de la casa (visita «Esperando al cliente» y quien dejó de responder) dentro de `jobs/seguimiento`, con tope propio (`inmuebles.tope_recordatorios`) y apagados de fábrica. **Entrada 0.0.216:** el contacto de quien negocia se da SOLO si el cliente quiere negociar, siempre con el número y presentado como el dueño (`instrucciones_del_contacto`); al cliente nunca se le dicen cuántas fotos son ni «no hay videos».

**Código**
- Cambios con tests. Seguir el patrón de capas existente
  (`dto/schemas/services/controllers/repository`) y el estilo de comentarios
  del código vecino (en español, explicando el *por qué*).
- Migraciones: archivos nuevos y numerados en `backend/migrations/`. **No
  editar nunca una migración ya aplicada.**
- Proveedor del LLM detrás de la interfaz `LLMProvider`; no importar el SDK
  de Anthropic fuera de `src/integrations/llm/` (hay un test que lo vigila).
- **Valores que se ajustan con el negocio (límites, interruptores, intervalos,
  textos al cliente, modelo de IA) = parámetros**, no constantes ni variables
  nuevas: se declaran una vez en `backend/src/config/parametros/catalogo.py`
  (explicación, rango, valor por defecto) y se leen con
  `parametros.valor("clave")` **en cada uso**, nunca al arrancar (ADR-011). Prioridad:
  lo guardado en la app > variable del servidor (respaldo) > valor del código.
  **Nunca** meter ahí secretos, URLs de conexión ni cosas de seguridad. Las
  instrucciones de Victoria se editan desde la app por secciones
  (`backend/src/routes/whatsapp/instrucciones.py`); el archivo
  `victoria_system_prompt.txt` es el texto original y el respaldo.

## 5. Entorno de trabajo (sesión en la nube)
- Desarrollar en la rama que indique la sesión; **commit + push al terminar**
  (el contenedor es efímero). **No crear Pull Requests sin que se pida.**
- Mensajes de commit en español, descriptivos.
- Archivos temporales en el directorio scratchpad de la sesión.

**Correr los tests del backend**
Los tests importan `src.app`, que al crearse se conecta a Postgres (el worker
del bot lee `cola_mensajes`). Hace falta una base real; **nunca apuntar los
tests al Supabase de producción**. En el contenedor hay binarios de
PostgreSQL 16 (`/usr/lib/postgresql/16/bin`):
1. Crear un venv e instalar `backend/requirements.txt`.
2. Levantar un Postgres desechable (no corre como root: usar un usuario
   normal, p. ej. `useradd -m pgtest`, `initdb`, `pg_ctl start -o '-p 5433'`).
3. Variables dummy: `ROCKETFY_BASE_URL`, `ROCKETFY_ACCOUNT_EMAIL`,
   `ROCKETFY_API_TOKEN`, `ROCKETFY_WEBHOOK_TOKEN`, `SUPABASE_URL`,
   `SUPABASE_ANON_KEY`, `WHATSAPP_API_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`,
   `WHATSAPP_WEBHOOK_VERIFY_TOKEN=token-secreto-de-prueba`, y
   `SUPABASE_DB_URL=postgresql://postgres@localhost:5433/postgres`.
4. `python tools/apply_migrations.py` y luego `python -m pytest -q`
   desde `backend/`. Estado actual: **3289 tests pasando**.

**Interfaz (frontend)** — sistema de diseño definido en ADR-009
- Colores y estados **solo con tokens** de `src/app/globals.css` (`bg-primary`,
  `bg-status-*-soft` + `text-status-*-ink`…). Nunca colores a mano. Los estados
  de pedidos/conversaciones salen de `src/lib/estados.ts` y se muestran con
  `StatusBadge`.
- Reutilizar `src/components/app/*` (PageHeader, StatCard, SectionCard,
  EmptyState, FilterChips, PaginationBar, AvatarInitials, ListSkeleton) y el
  hook `useApi` para cargar datos (maneja carga, error, reintento y refresco).
  Formato de dinero, teléfono y fechas: `src/lib/format.ts`.
- **Mobile-first siempre:** toda pantalla nueva debe verse y usarse bien a
  390 px. Listas = tarjetas en móvil y tabla desde `md`; objetivos táctiles
  ≥ 40 px; nada puede quedar fuera de pantalla; respetar la barra inferior
  (`pb-28`) y el área segura.
- Todo texto visible en **español**; dinero siempre como string (nunca `float`).
- **Pantalla limpia, explicación en el botón ⓘ** (`InfoButton`, pedido por Freddy el 2026-11-08): en la pantalla
  solo van títulos, etiquetas cortas, la unidad y el rango, errores y avisos que piden una acción. El «para qué sirve»,
  el «cómo funciona», los ejemplos y los avisos que solo informan van en un cuadro ⓘ (`PageHeader info`,
  `SectionCard info`, `Campo info`). Una descripción visible = una línea. Ver `docs/CONCEPTOS_TECNICOS.md` §42.
- Cada pantalla necesita estados de carga, vacío y error (con "Reintentar").
- Antes de entregar cambios de UI: `npm run lint`, `npx next build` y la
  auditoría de accesibilidad de `frontend/tools/ui-preview/` (`node axe.mjs`)
  debe dar **SIN VIOLACIONES**; revisar capturas en escritorio y móvil, claro y
  oscuro (ver el README de esa carpeta). Antes de tocar Next.js, leer
  `frontend/AGENTS.md`.
- **Tienda (`tienda/`)**: `npm run lint`, `npx next build` y `node tools/revisar.mjs` contra la API simulada
  (`tienda/tools/README.md`) deben terminar en **TODO OK** (axe sin violaciones, sin desborde a 390 px y los recorridos).
  Textos para todo Ecuador, **nunca pago con tarjeta**, plazos y costos de envío solo los que vienen del panel, nada de
  marcas de terceros. Sin login, carrito ni Supabase: la tienda solo lee `/publico/*`.

## 6. Control de producción: qué puedo hacer hoy y qué falta
La meta de Freddy es trabajar desde cualquier lugar y que Claude opere el
ciclo completo (código, GitHub, Railway, Vercel, base de datos). Estado real
(verificado el 2026-10-29):

| Área | Hoy | Para ampliarlo |
|---|---|---|
| **Código y git** | Sí: editar, probar, commit, push a la rama de la sesión | — |
| **GitHub** (ramas, PR, issues, CI) | Sí, con las herramientas de GitHub, solo en este repo y con la app de Claude instalada en la cuenta | Crear PR solo si se pide |
| **Railway** | **Conectado y verificado (2026-10-30).** Puedo crear proyectos y servicios, cambiar su configuración (carpeta raíz, comando de arranque, healthcheck, región), fijar variables, generar dominios, leer logs y estado, y desplegar (`accept-deploy`, `redeploy`). Requiere un plan de pago activo. Los valores de las variables no los puedo leer (el conector entrega solo nombres) | — |
| **Vercel** | **Conectado y verificado (2026-10-29).** Más de 200 herramientas: crear proyectos, variables de entorno, despliegues, logs y errores en producción, dominios, etc. La primera vez pide autorizar el equipo (`authorize_team_access`: genera un enlace que Freddy abre y aprueba). Ojo: `create_git_project` puede devolver una respuesta ambigua aunque haya creado el proyecto: verificar antes de reintentar | — |
| **Base de datos (Supabase)** | **Conectado y verificado (2026-10-29).** Puedo listar proyectos y tablas, ejecutar SQL (`execute_sql`, solo lectura salvo que se pida otra cosa), aplicar migraciones, ver logs y advisors, y pausar/reactivar proyectos. La lista de migraciones del conector no refleja las de `tools/apply_migrations.py` (esas están en `public.schema_migrations`) | Para cambios de esquema: archivo nuevo en `backend/migrations/` y confirmación antes de aplicar |
| **Meta (WhatsApp Business)** | **Conectado y verificado (2026-11-02)**: conector `WhatsApp Business Tools` (MCP oficial de Meta, beta; `https://mcp.facebook.com/whatsapp_business_tools`, OAuth con la cuenta de Freddy). Herramientas `whatsapp_biz_*`: listar negocios, cuentas y números; agregar, verificar y registrar un número; plantillas; enviar mensajes; configurar y suscribir webhooks; pagos; verificación de empresa; estado del alta. **Empezar siempre con `whatsapp_biz_businesses` y dejar que Freddy elija el negocio.** El servidor **no tiene deshacer**: pedir confirmación explícita antes de cada escritura (registrar un número, tocar el webhook, enviar mensajes a terceros). No entrega el App Secret ni el token. Negocio visible: `AzoShop` (id `1152842416600198`, sin verificación de empresa, perfil completo) | Si algo no aparece, reconectar el conector y abrir sesión nueva |
| **Rocketfy** (panel web) | No hay conector. Se configura a mano por Freddy con mi guía | — |

Los tres conectores ya están conectados y la tabla refleja lo comprobado.
Un conector nuevo debe verificarse al conectarlo, mirando las herramientas
que realmente expone. No asumir.

**Cómo conectar (preferido):**
1. claude.ai → Personalizar → Conectores (https://claude.ai/customize/connectors).
2. Agregar Railway, Vercel y Supabase y autorizar cada uno con la cuenta de
   Freddy (normalmente OAuth). Empezar por Railway y Vercel.
3. **Iniciar una sesión nueva**: los conectores se leen al arrancar la sesión.

**Alternativa: token de API como secreto del entorno.** En la sesión, menú
del entorno en la nube → *Edit* → secretos de red / variables de entorno
(nombres previstos: `RAILWAY_API_TOKEN`, `VERCEL_TOKEN`, `SUPABASE_DB_URL`) y
red permitida para los dominios necesarios. Un token nuevo se ve en sesiones
**nuevas**. Menos cómodo que el conector y deja un secreto guardado en el
contenedor.

**Sobre los secretos y el `.env` real:** Claude **no necesita leer** los
valores para gestionarlos.
- Conocer los **nombres** de las variables (`backend/.env.example`) basta
  para programar; los tests usan valores falsos y una base local.
- Con un conector o token de plataforma, Claude puede **actuar** sobre las
  variables guardadas en Railway/Vercel sin ver ni pegar sus valores en el chat.
- **No guardar el `.env` de producción en el contenedor.** Si algún día se
  necesitan datos reales para reproducir un bug: base de **staging** o rol
  de Supabase de solo lectura, nunca el `.env` completo.

**Quién actualiza qué cuando algo cambia:**

| Qué cambia | Quién | Cómo |
|---|---|---|
| Nombres de variables nuevas, rutas del código | Claude, siempre | Editar código y `.env.example`, y documentarlo |
| Valores en Railway/Vercel (rotar un token, cambiar una URL) | Claude, **si hay conector o token de plataforma** y la herramienta lo permite | Cambiar la variable en la plataforma, **pidiendo confirmación antes** (suele implicar redespliegue) |
| Tokens que nacen en paneles de terceros (Meta, Rocketfy, Anthropic, Telegram) | Freddy, a mano | Freddy genera el valor y lo pone **en Railway/Vercel, nunca en el chat**; Claude verifica después que la variable exista y que `/health` responda |

Los valores que solo Freddy puede crear (p. ej. el App Secret de Meta) no
los puede inventar ni descubrir Claude; sí puede avisar cuando falten.

**Nunca pegar tokens en el chat.** Usar tokens con el mínimo alcance
posible y rotarlos.

**Reglas de operación en producción** (cuando exista el acceso):
- "Control total" no significa actuar sin preguntar. Antes de acciones
  difíciles de revertir (borrar datos, cambiar variables de producción,
  redesplegar en horario de ventas, registrar/cambiar URLs de webhooks,
  correr migraciones destructivas) **pedir confirmación**.
- Preferir cambios por git + despliegue automático antes que ediciones
  directas en la plataforma, para que todo quede en el historial.
- Registrar cada cambio de infraestructura en `PROGRESS.md`.

## 7. Estado de producción (actualizar al avanzar)
- Hecho (2026-10-29): código fusionado en `main` (PR #1); proyecto de Vercel
  `proyectecom-dashboard` creado y enlazado (sin desplegar); reactivación de
  Supabase solicitada (el proyecto estaba pausado).
- Los conectores de Railway, Vercel y Supabase están conectados. Vercel pide
  autorizar el equipo la primera vez (herramienta `authorize_team_access`).
- Railway: proyecto `proyectecom` (id `da0b3ffa-fc68-4859-b2e9-0506333e08cb`),
  servicio `backend` (carpeta `/backend`, healthcheck `/health`, región
  `us-west2`), dominio `backend-production-3e43.up.railway.app`. Repositorio
  conectado, **backend desplegado y sano** (2026-10-30; `/health` →
  `scheduler: true`). **Ojo:** el despliegue automático NO se ha podido comprobar (pendiente #48; no se
  disparó en 14 fusiones seguidas hasta el 2026-11-08; en la 15.ª se reconectó la fuente enseguida y no se pudo distinguir). Tras fusionar a `main` algo de `backend/`, reconectar la
  fuente con `connect-service-source` y verificar el despliegue en los logs.
- Vercel: `proyectecom-dashboard` **desplegado en producción**
  (`https://proyectecom-dashboard.vercel.app`, 2026-10-30). Tiene *Vercel
  Authentication* **desactivada** (2026-10-30, a pedido de Freddy): el dashboard
  se protege con su propio login de Supabase.
  Rediseño de UI (PR #2) **en producción** desde 2026-10-30; despliegue anterior
  `dpl_CnBrKTfkEWvBhHVukppr2T11cxnz` disponible para volver atrás.
- Vercel: `azoshop-tienda` (`prj_H1ZXFYCXAyA9JK3H2f1cvJL8tTdS`, *Root Directory* `tienda`) **en producción en
  `https://azoshopec.com` desde 2026-12-11 (0.0.196)**; antes, sin dominio desde 2026-12-10 (0.0.191): `https://azoshop-tienda.vercel.app`, con *Vercel Authentication* (solo la
  abre la cuenta de Vercel de Freddy; los dominios propios quedan públicos). Solo se reconstruye si cambia
  `tienda/` (*Ignored Build Step*). El proxy de la sesión no deja entrar a `*.vercel.app`: revisar con
  `web_fetch_vercel_url`. `TIENDA_WEB_REVALIDAR_SECRETO` ya está en Vercel y Railway; la URL del aviso se
  pone al cambiar el dominio, junto con `TIENDA_WEB_URL` (F3: el enlace «Seguir mi pedido» del panel).
- «Seguir mi pedido» (F3, migración 044, **en producción desde 2026-12-10, 0.0.193**): cada venta tiene `ventas.codigo_seguimiento` (al azar, único) y
  `GET /publico/seguimiento/<código>` arma lo que ve el cliente con lista blanca en
  `routes/publico/seguimiento.py` (nunca dirección, teléfono, cédula ni costos; `private, no-store`).
- **Pantalla «Categorías» (F2c) y retiro de «Traer de la tienda vieja» (migración 047) — 2026-12-11, 0.0.201:** `/catalogo/categorias`
  (nombre, dirección, visible en la web, orden, activa) sobre `PATCH /categorias-producto/<id>`. La herramienta de F2b
  (0.0.198) se quitó por decisión de Freddy (la tienda vieja nunca tuvo clientes; 0.0.200) y la 047 borra su tabla: 47
  migraciones. Las direcciones viejas `/tienda/<id>` y `/product/<id>` van al catálogo (`tienda/next.config.ts`).
- **Archivo de la tienda vieja (F5, migración 048) — 2026-12-11, 0.0.202:** tabla `archivo_tienda_vieja` con la copia
  de pedidos, facturas, perfiles, direcciones y cuentas de la base vieja (una fila por tabla, con huella md5). Ningún código la
  lee; se guarda por los comprobantes (SRI). 48 migraciones.
- **Multiempresa paso 1 y equipo con permisos (F4, ADR-021, migración 045) — en producción desde 2026-12-10, 0.0.195**
  (PR #67; 45 migraciones; Railway `f840e8ea`, panel `dpl_7zoEDjRcGGBKMoDh7GTHCqagVV1h`; reversa: Railway `f6a63405`, panel
  `dpl_EVSnsz2E2Yy25eP8UFWCDZjFMh5h`). Solo entra al panel quien está en `usuarios_empresa`: hoy la cuenta de Freddy, como dueño. Para
  sumar a alguien: su cuenta en Supabase (Authentication → Users → Add user) y el permiso en Parámetros → Tu negocio y tu equipo.
- Dominio `azoshopec.com` (Spaceship, DNS básico): `@` y `www` son la tienda
  pública **nueva** (Vercel `azoshop-tienda` desde 2026-12-11, entrada 0.0.196; `www` redirige a `azoshopec.com`; el proyecto viejo `azo-shop-front-end` queda sin dominio, para volver atrás) y el correo se reenvía por Spaceship: **no
  tocar esos registros**. Para el panel: `app.azoshopec.com` → Vercel y
  `api.azoshopec.com` → Railway (en configuración, ver `PROGRESS.md` 0.0.50).
  **Vence el 2027-11-27** (registrado por 2 años) **sin renovación automática** (pendiente #26; verificado con Spaceship el 2026-11-02: antes figuraba por error 2026-11-27).
- Spaceship: herramientas `dns_records_get/save/delete` y `domains_list`.
  Antes de escribir DNS, leer la zona; solo *agregar*, nunca borrar sin pedirlo.
- El proxy de la sesión de Claude **bloquea `*.up.railway.app`**: desde aquí no
  se puede hacer `curl` al backend; verificar con los logs/estado de Railway.
- Una respuesta ambigua de una herramienta de escritura (p. ej. "outcome
  unknown") **no se reintenta a ciegas**: se verifica el estado real primero.
- **Parámetros del sistema e instrucciones de Victoria editables desde la app
  (ADR-011, desplegado 2026-11-08):** migraciones 018 y 019 aplicadas en Supabase
  (tablas `parametros_sistema`, `parametros_historial`, `victoria_instrucciones_versiones`).
  Pantalla Control → Parámetros (+ Instrucciones de Victoria). Mientras no se guarde nada
  en la app, todo vale lo mismo que antes (variable del servidor o valor del código).
- **Productos propios (ADR-012, desplegado 2026-11-08, PR #19):** migraciones 020
  (proveedores, categorías, envío por producto, ventas, «Por gestionar») y 021 (galería y
  bucket público `productos` de Supabase Storage) aplicadas en Supabase (21 migraciones).
  Menú «Por gestionar»; «Publicar producto propio» en Catálogo → Mis productos.
  Parámetros del sistema: ya son 16 (nuevo `bot.max_fotos_por_envio`). Los 2 productos que
  había siguen siendo de Rocketfy. **Aún no se ha probado una venta propia real** (pendiente
  #61); las fotos por WhatsApp siguen apagadas (pendiente #58). Hay una sola cuenta en
  Supabase Auth: no abrir el registro de usuarios (el #65 se cerró en F4: ahora una cuenta nueva no entra sin permiso del dueño).
- **Cancelar y cobrar ventas propias (ADR-012, desplegado 2026-11-08, PR #21):** migración 022
  (`ventas.cobrada_*`, `cancelada_*`, `ventas_lineas.stock_descontado`) aplicada en Supabase
  (22 migraciones). Botones «Marcar cobrada», «Deshacer cobro» y «Cancelar venta» en cada
  tarjeta de «Por gestionar». **Aún no se ha cancelado ni cobrado una venta real** (no hay
  ventas de productos propios todavía; pendiente #61). Al desplegar una migración: primero la
  migración, después el código.
- **Anuncios (ADR-013, desplegado 2026-11-09, PR #25):** migración 023 aplicada en Supabase (23 migraciones; tabla
  `conversacion_anuncios`). Cada llegada por anuncio se guarda completa; pantalla «Anuncios»; panel «Origen»
  en cada conversación; el texto libre del panel depende solo de las 24 h (la ventana gratuita de anuncio, «hasta 7 días
  desde que respondemos», es informativa). **Aún no ha llegado un anuncio real** (pendiente #66).
- **Cimientos multicanal (ADR-014, migración 024) — desplegado 2026-11-09 (PR #27):** `contactos`, conversación por canal,
  `ventas.canal`→`origen` + `canal` nuevo, `fep`→`anuncio`, claves a `restrict`. Instagram y Messenger **no están
  conectados** (pendiente #71); hoy solo WhatsApp.
- **Leads (CRM) y seguimiento (ADR-015, migraciones 025 y 026) — desplegado 2026-11-09 (PR #28):** temperatura de
  cada lead (caliente/tibio/frío/perdido/ganado) que fijan el dueño, los hechos, Victoria (`clasificar_lead`) y el tiempo (solo
  enfría), historial, un lead abierto por contacto, atribución por lead, «no contactar» en el contacto, Victoria atiende al
  cliente recurrente, pantalla **Leads** y seguimiento automático (`seguimientos`) con **dos interruptores apagados** y la
  plantilla `retomar_conversacion` **creada en Meta y en revisión** (2026-11-09; pendiente #67). Aún no se ha visto la pantalla Leads con el login real ni a
  Victoria clasificando con conversaciones reales (pendiente #69). **Al desplegar una migración: primero la migración, después el código.** Plan: `docs/PLAN_LEADS_CRM.md`.
- **Ráfagas, cola, fotos del bucket, ciudades con sentido común y confirmación de datos — desplegado 2026-11-09 (PR #31 y #32, migración 027,
  27 migraciones):** Victoria junta los mensajes seguidos (`bot.segundos_espera_mensajes`), la cola reintenta y avisa por Telegram, solo envía fotos del
  bucket de Supabase, corrige sin preguntar lo evidente (ciudades y variantes) y pide al cliente confirmar un resumen de sus datos antes de cerrar
  (`bot.confirmar_datos_antes_de_cerrar`). **Aún no se ha visto con la IA real ni con clientes reales** (pendiente #74: lista en `docs/PRUEBAS_CON_ERRORES_HUMANOS.md`).
- **Imágenes, audios y otros tipos de mensaje (pendiente #73, entrada 0.0.122) — desplegado 2026-11-10 (PR #33):** migración **028** (`mensajes.media_id`,
  `media_mime`, `media_nombre`, `analisis`) aplicada en Supabase (28 migraciones); 41 parámetros; Victoria ve fotos/PDF y un comprobante nunca confirma el pago (lo confirma una
  persona); los audios usan `OPENAI_API_KEY` (puesta en Railway) y el interruptor «Que Victoria escuche los audios» (Freddy lo encendió y la primera prueba real funcionó). Estado `manual` («Atiendes tú», PR #34): el dueño saca a Victoria con el botón «Tomar la conversación» o al escribirle al cliente desde el panel. **No se ha probado con la IA real ni con WhatsApp real** (pendiente #75). Plan: `docs/PLAN_IMAGENES_AUDIO.md`. 
- **Cuentas para transferir (pendiente #76, entrada 0.0.126) — desplegado 2026-11-10 (PR #35):** migración **029** (`cuentas_bancarias`) aplicada en Supabase (29 migraciones) y las 4 cuentas de Freddy cargadas en la base; Victoria pregunta el banco y el código arma el mensaje con la cuenta (herramienta `enviar_cuenta_para_transferir`); las cuentas se cargan desde Parámetros → Cuentas para transferir (nunca en el repositorio). 
- **Confirmar pago y «Que Victoria continúe» + Servientrega (entrada 0.0.127) — desplegado 2026-11-10 (PR #35; sin migración nueva; 42 parámetros): el dueño confirma una transferencia con un botón del panel y Victoria sigue cerrando la venta; `rol = 'sistema'` en `mensajes` guarda los avisos internos al bot. **Aún no probados de punta a punta con la IA real ni con un pedido real** (pendiente #76).
- **Recordatorios de chats sin atender (pendiente #76, entrada 0.0.129) — desplegado 2026-11-10 (PR #36):** migración **030** (`conversaciones.pendiente_desde`, `recordatorios_enviados`, `ultimo_recordatorio_en`) aplicada en Supabase (30 migraciones); 49 parámetros; trabajo `jobs/recordatorios` que avisa por Telegram al dueño. **La base de datos se limpió de todo dato de prueba el 2026-11-10** (se conservó la configuración: cuentas, parámetros, ajustes, proveedores) y los contadores de ids NO se reiniciaron a propósito (Rocketfy usa `pedidos.id_local` como identificador).
- **Aviso de ventas a Meta y «Preparar Meta» (ADR-016, entradas 0.0.132 a 0.0.135) — desplegado 2026-11-15 (PR #37):** migraciones **031** (`eventos_meta`) y **032** (`ajustes_negocio.meta_dataset_id`) aplicadas en Supabase (32 migraciones); 54 parámetros; trabajo `jobs/eventos_meta` (cada 15 min) con el interruptor `meta.activo` **APAGADO**; pantalla Parámetros → Conexión con Meta con el botón «Preparar Meta». Meta: cuenta publicitaria nueva **AzoShop** (`1445728047079452`, dueña: portafolio AzoShop), `META_CAPI_TOKEN` ya está en Railway (solo el nombre es visible). **Falta:** pulsar «Preparar Meta» (crea el dataset), probar con un clic real y encender el aviso; nada se ha enviado a Meta. Plan: `docs/PLAN_META_ADS.md`.
- **Precios, regateo, ofertas y anuncios de Meta (ADR-017, entrada 0.0.138) — DESPLEGADO 2026-11-17 (PR #38, entrada 0.0.141):** migraciones **033**
  (reglas por producto, escalas, ofertas, líneas y cotización del lead, descuentos de la venta) y **034** (anuncios y gasto de Meta, alertas, acciones)
  aplicadas en Supabase (35 migraciones en total); **72 parámetros**; trabajo `meta_anuncios` (cada hora, **apagado**). El código calcula todo precio (cotización con
  `Decimal`, piso de margen) y Victoria regatea con `negociar_precio`. **Incluye el arreglo urgente F0a:** una transferencia confirmada va a Rocketfy como
  prepagada (`not_COD=1`), ya en producción. Pantallas: ficha → «Precios y descuentos», «Ofertas y
  combos», tablero en Anuncios. Para leer anuncios falta F0b en Meta (permisos `ads_read`/`ads_management`, caso de uso de Marketing). Pendiente
  #82 (pruebas reales, lista en `docs/PLAN_MODULO_ANUNCIOS.md` §12).
- **Entrega en agencia (versión 1), «Aprendizaje de Victoria» y trato como parte del equipo (ADR-018, entrada 0.0.140) — DESPLEGADO 2026-11-17
  (PR #38, entrada 0.0.141):** migración **035** (datos de entrega en `leads`, tabla `victoria_aprendizaje`) aplicada en Supabase; **76 parámetros**
  (grupo «Entregas», el interruptor de agencia viene apagado); pantalla **Aprendizaje de Victoria** y «Datos de envío» en cada conversación.
  Pendientes #83 (preguntas a Rocketfy antes de encender la agencia), #84 (aviso automático al cliente con plantilla), #85 (pruebas) y #86 (corregir producto, cantidad y pago desde el panel).
  Reversa: Railway `41b95694` (commit `f5cee97`); Vercel `dpl_6g2MC4HaqFrdndaY4VoDQLTV5ogU`.
- **Inmuebles (ADR-019, entradas 0.0.173 y 0.0.174) — DESPLEGADO 2026-11-23 (PR #54, camino B):** migraciones **037** y **038**
  aplicadas en Supabase (**38 migraciones**; la 038 quita el índice viejo de `conversaciones` y se aplicó DESPUÉS del código);
  81 parámetros (`inmuebles.activo` encendido de fábrica, pero sin propiedades publicadas nada cambia). Menú «Inmuebles»
  (Propiedades, Agenda de visitas). **Falta:** cargar la ficha de la casa, vincular el anuncio y probar con la IA real (I-1 a I-11 en
  `docs/BITACORA_INMUEBLES.md`). Reversa: Railway `1fb21c22`; Vercel `dpl_4yCyf96KrqgWHWfjT4dQLPfCYZFt` (si se vuelve atrás el
  código, antes recrear el índice viejo: `create unique index uq_conversaciones_canal_id_externo on conversaciones (canal, id_externo)`).
- **«Ya hice el pedido en Rocketfy» (pendiente #89, entrada 0.0.175) — DESPLEGADO 2026-11-23 (PR #55; Railway `1175f2ef`, Vercel `dpl_78gXScbf…`; reversa: Railway `e9e4fd29`, Vercel `dpl_66Mqskw4…`):** un pedido creado a mano en el panel de Rocketfy se une a la venta desde la conversación (solo lectura a Rocketfy, mismo teléfono, sin duplicar). La API **no** permite elegir transportadora, agencia ni caja: un retiro en agencia hoy se crea a mano. **Costos reales de logística ≈ $10,69 por pedido vs. $5,00 estimado** (pendiente #90, prioritario).
- **Fotos en el chat (entrada 0.0.176) — DESPLEGADO 2026-11-23 (PR #56; migración **039** aplicada antes del código: 39 migraciones; Railway `f7a173ea`, Vercel `dpl_FBKXsDEp…`; reversa: Railway `1175f2ef`, Vercel `dpl_78gXScbf…`, la columna nueva no estorba al código viejo):** `mensajes.media_url`: las fotos y videos del catálogo que se envían se ven en la burbuja; y el dueño puede mandar una foto propia (se sube a WhatsApp y se envía por id, nunca por un enlace público; visible ~30 días).
- **«Enviar un archivo» (entrada 0.0.177) — DESPLEGADO 2026-11-23 (PR #57; Railway `7887e46e`, Vercel `dpl_GuspBfVW…`; reversa: Railway `f7a173ea`, Vercel `dpl_FBKXsDEp…`):** desde la conversación, fotos, PDF, Word, Excel, PowerPoint y videos MP4 (tipo por contenido, límites de WhatsApp; se suben y se envían por id). Ruta `POST /conversaciones/<id>/archivo`.
- **Victoria tras la primera prueba (entrada 0.0.179) — DESPLEGADO 2026-11-29 (PR #58; migración **040** aplicada antes del código: 40 migraciones; Railway `0b1b6d63`, Vercel `dpl_5c5STXmp…`; reversa: Railway `7887e46e`, Vercel `dpl_GuspBfVW…`, las columnas nuevas no estorban al código viejo):** modo de entrega «Solo agencia», mensaje fijo de datos (cédula, celular, correo opcional), precio por transferencia al presentar, «ciudad», sección «Sobre AzoShop» y seguimiento arreglado. **No probado con la IA real** (pendiente #92). Análisis de la prueba: `docs/ANALISIS_PRUEBA_SET3EN1_2026-11-21.md`.
- **Nunca negar un producto y precio «del anuncio» (entrada 0.0.180) — DESPLEGADO 2026-11-30 (PR #59, sin migración; Railway `7752b431`, Vercel `dpl_paKv4fS9…`; reversa: Railway `0b1b6d63`, Vercel `dpl_5c5STXmp…`):** si el cliente pide un producto que no está publicado, Victoria no dice «no lo tenemos»: pasa al asesor (`otros_productos`); un precio que «decía el anuncio» se aclara una vez y, si insiste, pasa al asesor (`fuera_de_reglas`). **No probado con la IA real.**
- **Aviso «ya está en la agencia», recorrido del paquete y una venta con varios pedidos (entrada 0.0.181) — DESPLEGADO 2026-11-30 (PR #60;
  migración **041** aplicada antes del código: 41 migraciones; Railway `aec0d637`, Vercel `dpl_5na1VWcR…`; reversa: Railway `7752b431`, Vercel
  `dpl_paKv4fS9…`, las columnas nuevas no estorban al código viejo):** plantilla `pedido_en_agencia` creada en Meta el 2026-11-30 (en revisión),
  87 parámetros. Falta unir los dos pedidos de Ivan desde el panel.
- **Conversaciones: arreglo del desplazamiento y «Ver detalle» en panel lateral (entrada 0.0.182) — DESPLEGADO 2026-11-30 (PR #61, solo frontend;
  Vercel `dpl_GL3aRdtX…`; reversa: Vercel `dpl_5na1VWcR…`).** Todo contenedor con desplazamiento propio lleva `relative` (CONCEPTOS §65).
- **Costo logístico por partes (entrada 0.0.183) — DESPLEGADO 2026-11-30 (PR #62; migración **042** aplicada antes del código: 42 migraciones;
  Railway `c3278af4`, Vercel `dpl_EfNygkNc…`; reversa: Railway `aec0d637`, Vercel `dpl_GL3aRdtX…`):** envío $7,50 + logística $1,74 + IVA 15 % =
  $10,63 por pedido; bodega por producto; costo real por pedido. **No probado con pedidos reales.**
- **Agencia primero, combo siempre, alerta sin gasto, vínculo automático de anuncios y bodega solo anotada (entrada 0.0.187) — DESPLEGADO
  2026-12-04 (PR #63, sin migración; 89 parámetros; Railway `0085e541`, Vercel `dpl_61sPDLEe…`; reversa: Railway `c3278af4`, Vercel
  `dpl_EfNygkNc…`).** La alerta y el vínculo automático necesitan encender `meta_anuncios` con los permisos `ads_read` (F0b). **No probado con
  la IA real.**
- **Asistente de la casa de Sauces 8, versión 2 (entradas 0.0.205 y 0.0.206) — DESPLEGADO 2026-12-15 (PR #71; migración **049** aplicada antes del código: 49 migraciones; Railway `eba817f6`, Vercel `dpl_EGHxLiGn…`; reversa: Railway `b487747b`, Vercel `dpl_Ao6NhBv5…`, las columnas nuevas no estorban al código viejo):** ficha `CASA-GYE-01` cargada y activa (los teléfonos solo en la base) y parámetros de la persona y de la confirmación de visita guardados. Camino B: el anuncio de la casa ya está vinculado a la ficha y apunta al número de Victoria (entrada 0.0.207), pero está **pausado** y la cuenta en su límite de gasto. Anuncio **activo** desde 2026-12-16 (0.0.212) y primeros interesados reales atendidos; recordatorios de la casa en producción (migración **050**, 50 migraciones) y **encendidos** el 2026-12-16 (0.0.215). **Entrada 0.0.216 (desplegada 2026-12-18, PR #76; migración **051**: 51 migraciones; Railway `4060e847`, Vercel `dpl_EzTUqHEo…`; reversa: Railway `44340025`, Vercel `dpl_6fX5YQUY…`):** correcciones tras revisar los chats («negociable», «le mandé las fotos», papá «el dueño de la casa» solo ante intención de negociar, sin aviso de Telegram por recordatorio) y «Fijar arriba» en Conversaciones.
- Código listo para desplegar: firma del webhook de WhatsApp, jobs bajo
  gunicorn (`ENABLE_SCHEDULER`), `gunicorn.conf.py`, `/health`.
- **Pendiente:** crear el servicio en Railway y cargar variables, desplegar el
  frontend con sus variables, registrar webhooks definitivos en Meta y
  Rocketfy, rotar credenciales, plan de Supabase que no se pause, prueba de
  punta a punta con un número real. Ver `docs/DESPLIEGUE.md`.
