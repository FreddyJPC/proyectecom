# Herramientas de prueba de la tienda

Sirven para ver y probar la tienda **sin tocar la base real**. Nada de esto se despliega.

```bash
cd tienda/tools && npm install           # una vez (axe-core y playwright-core)
python3 generar-fotos.py                 # una vez: fotos de prueba (recuadros de color, sin marcas)
node mock-publico.mjs                    # API simulada en :5051 (VACIO=1 para una tienda sin productos)
```

En otra terminal, desde `tienda/`:

```bash
rm -rf .next/cache/fetch-cache           # que no se cuelen respuestas guardadas de otra prueba
PUBLICO_API_URL=http://localhost:5051 TIENDA_FOTOS_LOCALES=1 npx next build
PUBLICO_API_URL=http://localhost:5051 TIENDA_FOTOS_LOCALES=1 TIENDA_WEB_REVALIDAR_SECRETO=prueba-local-0123456789abcdef npx next start -p 3200
```

Y en una tercera: `node tools/revisar.mjs` (con `FOTOS=1` guarda capturas en `tools/capturas/`). Debe terminar en
**TODO OK**. En esta sesión de Claude el Chromium ya está instalado; en otra máquina se indica con `CHROMIUM_PATH`.

La API simulada acepta además `POST /__precio?slug=…&precio=…` para cambiar un precio y comprobar que el aviso
`POST /api/revalidar` refresca la tienda al instante.

**Pedidos de prueba de «Sigue tu pedido»** (F3): `/seguimiento/` + 24 veces la misma letra. `a…` en camino,
`b…` dos paquetes (uno en la agencia), `c…` con novedad, `d…` entregado, `e…` producto propio, `5…` la API falla
(503); cualquier otro código da 404. Ejemplo: `http://localhost:3200/seguimiento/aaaaaaaaaaaaaaaaaaaaaaaa`.
