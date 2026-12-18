# ui-preview — ver y auditar la interfaz sin backend real

Herramientas **solo de desarrollo** (no se despliegan: Vercel construye únicamente
lo que está en `frontend/` según su `package.json` y esta carpeta tiene el suyo).
Sirven para mirar cada pantalla en un navegador real, en escritorio, tablet y
móvil, en claro y oscuro, y para auditar accesibilidad, **sin tocar Supabase,
Rocketfy ni WhatsApp**.

## Qué hay
| Archivo | Para qué |
|---|---|
| `server.mjs` | Servidor falso que simula el login de Supabase y la API del backend con datos realistas (pedidos, conversaciones, alertas, catálogo, métricas). |
| `shots.mjs` | Inicia sesión y saca capturas de cada pantalla (escritorio 1440 px y móvil 390 px). |
| `interact.mjs` | Capturas de interacciones: menú "Más", diálogos, panel de datos, estados de error y vacío, tablet. |
| `interact-leads.mjs` | Capturas de Leads: lista, filtros, detalle de un lead, cambiar la temperatura, «no contactar» y el chat de prueba con «cliente recurrente» (móvil y escritorio; `THEME=dark` para oscuro). |
| `axe.mjs` | Auditoría de accesibilidad (WCAG 2.1 AA + buenas prácticas) en todas las pantallas y en los cuadros abiertos, claro y oscuro, **y comprobación de desborde horizontal** (nada fuera de pantalla en el móvil). **Abre cada botón ⓘ** (`InfoButton`) de cada pantalla —y los que hay dentro de otros cuadros— y audita su cuadro (`SIN_INFOS=1` los salta para ir más rápido). Debe dar `SIN VIOLACIONES`. |

## Cómo usarlas
```bash
# 1) una sola vez
cd frontend/tools/ui-preview && npm install

# 2) servidor falso (puerto 5050)
node server.mjs &

# 3) el frontend apuntando al servidor falso (en otra terminal, desde frontend/)
NEXT_PUBLIC_SUPABASE_URL=http://127.0.0.1:5050 \
NEXT_PUBLIC_SUPABASE_ANON_KEY=mock \
NEXT_PUBLIC_API_URL=http://127.0.0.1:5050 \
npx next dev -p 3100

# 4) capturas / auditoría (desde frontend/tools/ui-preview)
node shots.mjs                    # -> shots/*.png  (OUT=carpeta, ONLY=resumen,pedidos, THEME=dark, FULL=0)
node interact.mjs                 # -> shots/*.png
node axe.mjs                      # -> lista de problemas, o SIN VIOLACIONES (ONLY=/gestion,/catalogo/propio para auditar solo algunas rutas; SIN_INFOS=1 para no abrir los cuadros ⓘ; la auditoría completa tarda ~10 min)
```

Si Playwright no encuentra el navegador, indica uno con `CHROMIUM_PATH=/ruta/a/chrome`
(en las sesiones en la nube de Claude hay uno en `/opt/pw-browsers/`).

Notas:
- El login del servidor falso acepta cualquier correo y contraseña.
- Si cambias la forma de un endpoint del backend, actualiza también `server.mjs`.
- Negocio y equipo (F4, migración 045): `GET /sesion`, `GET/PUT /empresa`, `GET /equipo` y `PUT/DELETE /equipo/<id>` (con el 409 de «el negocio no puede quedarse sin dueño»). `ROL=asesor`, `ROL=lectura` o `ROL=sin-acceso` al arrancar `server.mjs` simula esa cuenta (por defecto, dueño): el aviso de solo lectura, la pantalla «Tu cuenta aún no tiene acceso» y los 403 del servidor.
- Productos propios (ADR-012): el servidor falso trae `PROP-0001` (zapatos, activo, 3 opciones de entrega, 2 fotos) y `PROP-0002`
  (camiseta, borrador, sin control de stock), categorías, «Por gestionar» (`/gestion`) y imita Supabase Storage
  (`/storage/v1/object/...`): las fotos «subidas» se sirven como imágenes de relleno. «Por gestionar» trae ventas por cobrar, cobradas y canceladas, y `/ventas/<id>/cobrar|deshacer-cobro|cancelar` cambian su estado en memoria (reinicia el servidor para volver a los datos originales).
- Anuncios (ADR-013): el servidor falso trae 4 anuncios (uno sin vincular, dos vinculados con rendimiento y uno vinculado de antemano sin clientes), el resumen por origen, `PUT/DELETE /anuncios/<id>/producto` (con el 409 de «ya está vinculado a otro producto») y, en las conversaciones de anuncio (origen `anuncio`), el panel de origen con el anuncio, su historial y la ventana gratuita.
- `parametros-catalogo.json` e `instrucciones-secciones.json` salen del backend (catálogo de Parámetros y secciones de las instrucciones de Victoria) en la forma que devuelve la API
  (así la pantalla se ve con las explicaciones y rangos reales). Si cambias `backend/src/config/parametros/catalogo.py`,
  regénéralo desde `backend/` con el entorno de pruebas activo: `python tools/exportar_para_preview.py`.
- No uses `pkill -f server.mjs` desde un comando que contenga ese mismo texto: se mata a sí mismo.
- Multicanal (ADR-014): el servidor falso trae dos conversaciones de otros canales sin teléfono (Instagram y Messenger), el filtro `?canal=` y una solicitud de «Por gestionar» de un cliente de Instagram. En las pantallas se ve el canal y «Aún sin teléfono».
- Leads (docs/PLAN_LEADS_CRM.md, F3): el servidor falso trae 26 leads de todas las temperaturas (también de Instagram y Messenger, uno «no contactar», uno de un cliente recurrente), `GET /leads`, `/leads/resumen`, `/leads/<id>`, `PATCH /leads/<id>` (cambia la temperatura y anota el historial) y `PUT /contactos/<id>/no-contactar`; los cambios viven en memoria (reinicia el servidor para volver a los datos originales). En el chat de prueba de Victoria, cada turno trae la herramienta `clasificar_lead` con su temperatura.
- Precios, ofertas y anuncios de Meta (ADR-017): el servidor falso trae reglas de precio por producto (`GET/PUT /precios/productos/<sku>`; AUD-BT-001 con
  precio por transferencia y regateo, PROP-0001 con «2 por $80» y envío gratis; un precio por transferencia menor a $15 devuelve el 409 de «bajo tu margen»),
  el descuento del negocio (`/precios/negocio`), tres ofertas (a la venta, terminada y programada) con `POST/PUT /precios/ofertas[/<id>]` y
  `PUT /precios/ofertas/<id>/anuncios/<id>` (409 si el anuncio ya vende otra cosa), la cuenta publicitaria (`/meta/cuenta`) y el tablero
  (`GET /meta/anuncios`, con un anuncio sin vincular, alertas y pausas; `POST /meta/anuncios/leer` y `/meta/anuncios/<id>/pausar`). Todo en memoria.
- Entrega en agencia y Aprendizaje (ADR-018): la conversación 294 (Santiago) tiene la agencia por definir (aviso y botón «Definir la agencia»;
  `PUT /conversaciones/<id>/datos-envio`, con un 422 y sugerencia si la ciudad contiene «inventad»); las demás muestran entrega a domicilio
  con referencia, y la 301 una ubicación compartida. `/aprendizaje` trae 6 casos de ejemplo (3 por revisar), `/aprendizaje/resumen` y
  `PATCH /aprendizaje/<id>` (en memoria).
- Costo logístico (entrada 0.0.183): los Ajustes traen envío $7,50 + logística $1,74 + IVA 15 % (`costoLogisticoPedido` $10,63); cada producto trae
  `bodegaEfectiva` y `costoLogistico`; el pedido 1030 tiene un costo real anotado ($10,69) y `PUT /pedidos/<id>/logistica-real` lo cambia en memoria;
  la conversación 299 (Lucía) tiene una cotización de 2 bodegas (aviso «Salen de 2 bodegas distintas»).
- Fijar chats (entrada 0.0.216, migración 051): la conversación de la casa (288) viene fijada (ícono en la lista) y `PATCH /conversaciones/<id>/fijada` fija o suelta en memoria; las fijadas salen primero. Con `ROL=asesor` responde 403 (el botón no se muestra).
