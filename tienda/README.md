# Tienda pública de AzoShop (azoshopec.com)

Next.js 16 (App Router) que **solo lee** la API pública del backend (`/publico/*`). No tiene inicio de sesión, ni
carrito, ni base de datos propia: el cliente elige un producto y pide por WhatsApp; Victoria atiende desde ahí.

| Ruta | Qué es |
|---|---|
| `/` | Portada: promesas, destacados, categorías, ofertas, cómo comprar, preguntas |
| `/tienda` | Catálogo: buscar (sin tildes), categorías, ordenar, páginas de 24 |
| `/p/<direccion>` | Ficha: fotos y video, precio al recibir y por transferencia, precio por cantidad, envío, botón de WhatsApp |
| `/ofertas` | Ofertas vigentes con cuenta regresiva |
| `/ayuda` | Cómo comprar y preguntas por tema (comprar, pagos, envíos, seguimiento, cambios) |
| `/seguimiento` | «Sigue tu pedido»: pegar el enlace o el código (funciona sin JavaScript vía `/seguimiento/buscar`) |
| `/seguimiento/<código>` | El pedido de un cliente: pasos, paquetes con guía, qué pagar. Privado: sin caché, `noindex`, `no-referrer` |
| `/privacidad`, `/terminos`, `/devoluciones` | Textos legales (la de privacidad está registrada en Meta: no moverla) |
| `/api/revalidar` | Aviso del backend para borrar lo guardado al cambiar un producto |

Las direcciones de la tienda vieja (`/store`, `/product/…`, `/tienda/<id>`, `/cart`, `/checkout`, `/login`,
`/account/…`, `/admin/…`) redirigen a su equivalente: ver `next.config.ts` y `redirecciones.ts`.

## Cómo se mantiene al día

Cada respuesta de la API se guarda hasta **5 minutos** con la etiqueta `catalogo` (salvo el seguimiento de un pedido,
que se lee en cada visita y nunca se guarda). Cuando Freddy cambia un producto,
una categoría o un precio en el panel, el backend llama a `POST /api/revalidar` con el secreto compartido y la
siguiente visita ya trae el dato nuevo. Si el aviso falla, a los 5 minutos se actualiza igual.

## Comandos

```bash
npm install
npm run lint
npx next build      # contra la API real; para probar sin ella, ver tools/README.md
```

Antes de entregar cambios: lint, build y `node tools/revisar.mjs` (accesibilidad, desborde a 390 px y recorridos)
con **TODO OK**. Leer `AGENTS.md` antes de tocar Next.js.

## Despliegue (Vercel)

Proyecto de Vercel **`azoshop-tienda`**, aparte del panel, con **Root Directory = `tienda`** (en producción sin dominio desde
2026-12-10: `https://azoshop-tienda.vercel.app`, solo con la cuenta de Vercel). Solo se reconstruye si cambia `tienda/`.
Variables: ver `.env.example`; paso a paso en `docs/DESPLIEGUE.md` §2.1. El dominio
`azoshopec.com` se pasa a este proyecto solo con confirmación de Freddy (el proyecto viejo queda para volver atrás).
