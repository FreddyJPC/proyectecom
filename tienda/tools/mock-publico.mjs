/**
 * API pública SIMULADA para probar la tienda sin tocar la base real.
 *
 * Imita /publico/catalogo, /publico/productos/<slug>, /publico/categorias,
 * /publico/ofertas, /publico/mapa, /publico/viejo/<id> y /publico/seguimiento/<código> con datos
 * inventados (sin marcas), y sirve las fotos de prueba de tools/fotos
 * (generadas con generar-fotos.py).
 *
 * Códigos de seguimiento de prueba (24 letras): «a…» en camino, «b…» dos
 * paquetes (uno en agencia), «c…» con novedad, «d…» entregado, «e…» producto
 * propio, «5…» la API falla (503). Cualquier otro: 404.
 *
 * Uso:
 *   python3 tools/generar-fotos.py         (una vez)
 *   node tools/mock-publico.mjs            (queda escuchando en el puerto 5051)
 *   VACIO=1 node tools/mock-publico.mjs    (sin productos: como producción hoy)
 * y la tienda con PUBLICO_API_URL=http://localhost:5051 y TIENDA_FOTOS_LOCALES=1.
 */
import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const PUERTO = Number(process.env.PUERTO || 5051)
const VACIO = process.env.VACIO === '1'
const AQUI = dirname(fileURLToPath(import.meta.url))
const FOTO = (n, v = 1) => `http://localhost:${PUERTO}/fotos/p${n}-${v}.jpg`

const CATEGORIAS = {
  cocina: { slug: 'cocina', nombre: 'Cocina' },
  hogar: { slug: 'hogar', nombre: 'Hogar' },
  tecnologia: { slug: 'tecnologia', nombre: 'Tecnología' },
}

const base = (n, datos) => ({
  precioTransferencia: null,
  porCantidad: [],
  imagenUrl: FOTO(n),
  agotado: false,
  destacado: false,
  envioIncluido: true,
  descripcion: '',
  variantes: null,
  preguntasFrecuentes: null,
  tiempoEntrega: null,
  metodosPago: ['contraentrega', 'transferencia'],
  imagenes: [{ url: FOTO(n, 1), tipo: 'imagen' }, { url: FOTO(n, 2), tipo: 'imagen' }, { url: FOTO(n, 3), tipo: 'imagen' }],
  envioGratisDesdeUnidades: null,
  envioGratisDesdeMonto: null,
  entregas: [],
  actualizadoEn: '2026-12-09T15:00:00+00:00',
  creado: n,
  ...datos,
})

const PRODUCTOS = [
  base(1, {
    slug: 'set-de-bowls-con-colador',
    nombre: 'Set de 3 bowls con colador y rallador',
    precio: '24.99',
    precioTransferencia: '22.99',
    porCantidad: [{ cantidad: 2, precioTotal: '45.00' }, { cantidad: 3, precioTotal: '63.00' }],
    categoria: CATEGORIAS.cocina,
    destacado: true,
    descripcion:
      'Tres bowls de acero inoxidable que encajan uno dentro de otro.\n\nCada uno trae su tapa con colador y rallador, ideal para lavar verduras, rallar queso y guardar en la refri.\n\n• Medidas: 18, 22 y 26 cm\n• Apto para lavavajillas',
    variantes: 'Colores: gris, verde y rosado.',
    preguntasFrecuentes: '¿Se oxida?\nNo, es acero inoxidable.\n\n¿Sirve para microondas?\nNo, por ser metálico.',
    tiempoEntrega: 'De 1 a 3 días hábiles según tu ciudad',
    imagenes: [
      { url: FOTO(1, 1), tipo: 'imagen' },
      { url: FOTO(1, 2), tipo: 'imagen' },
      { url: FOTO(1, 3), tipo: 'imagen' },
      { url: `http://localhost:${PUERTO}/fotos/video.mp4`, tipo: 'video' },
    ],
  }),
  base(2, {
    slug: 'organizador-giratorio-de-especias',
    nombre: 'Organizador giratorio de especias',
    precio: '18.50',
    categoria: CATEGORIAS.cocina,
    destacado: true,
    envioIncluido: false,
    descripcion: 'Gira 360° y guarda hasta 16 frascos. Plástico resistente, fácil de limpiar.',
    envioGratisDesdeUnidades: 3,
    entregas: [
      { nombre: 'Envío a domicilio', tipo: 'envio', precio: '3.50', tiempoEntrega: '24 a 48 horas', provincias: ['Azuay', 'Cañar'], cantones: [], restoDelPais: false },
      { nombre: 'Envío nacional', tipo: 'envio', precio: '5.00', tiempoEntrega: '2 a 4 días hábiles', provincias: [], cantones: [], restoDelPais: true },
      { nombre: 'Retiro en Azogues', tipo: 'retiro', precio: '0.00', tiempoEntrega: 'El mismo día', provincias: [], cantones: ['Azogues'], restoDelPais: false },
    ],
  }),
  base(3, {
    slug: 'lampara-led-recargable',
    nombre: 'Lámpara LED recargable con 3 tonos de luz',
    precio: '15.00',
    precioTransferencia: '14.00',
    categoria: CATEGORIAS.hogar,
    destacado: true,
    descripcion: 'Batería de hasta 8 horas. Se carga con cable USB (incluido).',
  }),
  base(4, {
    slug: 'botella-termica-1-litro',
    nombre: 'Botella térmica de 1 litro',
    precio: '12.00',
    porCantidad: [{ cantidad: 2, precioTotal: '22.00' }],
    categoria: CATEGORIAS.hogar,
    destacado: true,
    descripcion: 'Mantiene frío 24 horas y caliente 12 horas.',
  }),
  base(5, {
    slug: 'mini-licuadora-portatil',
    nombre: 'Mini licuadora portátil recargable',
    precio: '21.00',
    categoria: CATEGORIAS.cocina,
    agotado: true,
    descripcion: 'Prepara batidos donde estés. Vaso de 380 ml.',
  }),
  base(6, {
    slug: 'juego-de-cuchillos-6-piezas',
    nombre: 'Juego de cuchillos de acero, 6 piezas con base',
    precio: '29.90',
    precioTransferencia: '27.90',
    categoria: CATEGORIAS.cocina,
  }),
  base(7, {
    slug: 'cepillo-electrico-de-limpieza',
    nombre: 'Cepillo eléctrico de limpieza con 4 cabezales',
    precio: '19.99',
    categoria: CATEGORIAS.hogar,
  }),
  base(8, { slug: 'alfombra-de-bano-absorbente', nombre: 'Alfombra de baño absorbente de secado rápido', precio: '9.99', categoria: CATEGORIAS.hogar }),
  base(9, {
    slug: 'audifonos-inalambricos-con-estuche',
    nombre: 'Audífonos inalámbricos con estuche de carga',
    precio: '17.50',
    categoria: CATEGORIAS.tecnologia,
  }),
  base(10, { slug: 'soporte-de-celular-para-auto', nombre: 'Soporte de celular para auto', precio: '8.00', categoria: CATEGORIAS.tecnologia }),
  base(11, { slug: 'cargador-rapido-doble-usb', nombre: 'Cargador rápido doble USB', precio: '11.00', categoria: CATEGORIAS.tecnologia }),
  base(12, { slug: 'producto-sin-foto', nombre: 'Producto de prueba sin foto', precio: '5.00', categoria: null, imagenUrl: null, imagenes: [] }),
].map((p) => ({ ...p, mensajeWhatsapp: `Hola, me interesa ${p.nombre} (ref web: ${p.slug})` }))

const TARJETA = ['slug', 'nombre', 'precio', 'precioTransferencia', 'porCantidad', 'imagenUrl', 'categoria', 'agotado', 'destacado', 'envioIncluido']
const tarjeta = (p) => Object.fromEntries(TARJETA.map((k) => [k, p[k]]))
const ficha = (p) => {
  const { creado: _creado, ...resto } = p
  return resto
}

const ORDEN = {
  destacados: (a, b) => Number(b.destacado) - Number(a.destacado) || a.creado - b.creado,
  nuevos: (a, b) => b.creado - a.creado,
  precio_asc: (a, b) => Number(a.precio) - Number(b.precio),
  precio_desc: (a, b) => Number(b.precio) - Number(a.precio),
}

const en2dias = new Date(Date.now() + 2 * 86400_000 + 5 * 3600_000).toISOString()
const OFERTAS = [
  {
    id: 1,
    nombre: 'Combo cocina: bowls + organizador',
    descripcion: 'Los dos más pedidos juntos.',
    precio: '39.99',
    precioTransferencia: '37.99',
    envioIncluido: true,
    hasta: en2dias,
    productos: [
      { slug: 'set-de-bowls-con-colador', nombre: 'Set de 3 bowls con colador y rallador', cantidad: 1, variante: 'Verde', imagenUrl: FOTO(1) },
      { slug: 'organizador-giratorio-de-especias', nombre: 'Organizador giratorio de especias', cantidad: 1, variante: null, imagenUrl: FOTO(2) },
    ],
  },
  {
    id: 2,
    nombre: '2 lámparas LED',
    descripcion: null,
    precio: '26.00',
    precioTransferencia: null,
    envioIncluido: false,
    hasta: null,
    productos: [{ slug: 'lampara-led-recargable', nombre: 'Lámpara LED recargable con 3 tonos de luz', cantidad: 2, variante: null, imagenUrl: FOTO(3) }],
  },
]

// ─── «Seguir mi pedido» (F3): misma forma que backend/src/routes/publico/schemas.py::SeguimientoSchema ───
const hace = (horas) => new Date(Date.now() - horas * 3600_000).toISOString()
const paso = (clave, titulo, hecho, horas) => ({ clave, titulo, hecho, fecha: hecho && horas != null ? hace(horas) : null })
const pasosRocketfy = (hasta, conAgencia = false) => {
  const orden = ['recibido', 'preparando', 'en_camino', ...(conAgencia ? ['en_agencia'] : []), 'entregado']
  const titulos = { recibido: 'Pedido recibido', preparando: 'Preparando tu pedido', en_camino: 'En camino', en_agencia: 'Listo para retirar en la agencia', entregado: 'Entregado' }
  const n = orden.indexOf(hasta)
  return orden.map((clave, i) => paso(clave, titulos[clave], i <= n, 72 - i * 20))
}
const compra = {
  nombre: 'Ana',
  fechaCompra: hace(72),
  canton: 'Cuenca',
  provincia: 'Azuay',
  productos: [{ nombre: 'Set de 3 bowls con colador y rallador', variante: 'Verde', cantidad: 1 }],
  total: '24.99',
  metodoPago: 'contraentrega',
}
const envio = (numero, etapa, titulo, guia, aviso = null) => ({
  numero, etapa, aviso, titulo,
  transportadora: guia ? 'Servientrega' : null,
  guia,
  urlRastreo: guia ? `https://rastreo.example.com/guia/${guia}` : null,
  actualizadoEn: hace(4),
})
const SEGUIMIENTOS = {
  a: { ...compra, etapa: 'en_camino', aviso: null, titulo: 'Tu pedido va en camino', detalle: 'La transportadora lo está llevando a tu ciudad.',
       pasos: pasosRocketfy('en_camino'), pagarAlRecibir: '24.99', envios: [envio(1, 'en_camino', 'En camino', '186328225')] },
  b: { ...compra, etapa: 'en_agencia', aviso: null, titulo: 'Tu pedido llegó a la agencia',
       detalle: 'Retíralo con tu cédula y el número de guía. Si no se retira a tiempo, regresa.',
       productos: [...compra.productos, { nombre: 'Otros productos de tu compra', variante: null, cantidad: null }],
       total: '62.49', pasos: pasosRocketfy('en_agencia', true), pagarAlRecibir: '62.49',
       envios: [envio(1, 'entregado', 'Entregado', '186328225'), envio(2, 'en_agencia', 'Listo para retirar en la agencia', '186328226')] },
  c: { ...compra, etapa: 'en_camino', aviso: 'novedad', titulo: 'Hubo una novedad con la entrega',
       detalle: 'Te vamos a escribir por WhatsApp para resolverla. Si quieres, escríbenos tú primero.',
       pasos: pasosRocketfy('en_camino'), pagarAlRecibir: '24.99', envios: [envio(1, 'en_camino', 'Hubo una novedad con la entrega', '186328225', 'novedad')] },
  d: { ...compra, metodoPago: 'transferencia', etapa: 'entregado', aviso: null, titulo: 'Tu pedido fue entregado', detalle: '¡Gracias por comprar en AzoShop!',
       pasos: pasosRocketfy('entregado'), pagarAlRecibir: null, envios: [envio(1, 'entregado', 'Entregado', '186328225')] },
  e: { ...compra, etapa: 'preparando', aviso: null, titulo: 'Estamos coordinando tu entrega', detalle: 'Te escribimos por WhatsApp con los detalles.',
       pasos: [paso('recibido', 'Pedido recibido', true, 30), paso('preparando', 'Coordinando la entrega', true, 5), paso('entregado', 'Entregado', false)],
       pagarAlRecibir: '24.99', envios: [] },
}

function responder(res, estado, cuerpo, cache = true) {
  res.writeHead(estado, {
    'Content-Type': 'application/json',
    'Cache-Control': estado === 200 && cache ? 'public, max-age=60, stale-while-revalidate=300' : 'no-store',
  })
  res.end(JSON.stringify(cuerpo))
}

const productos = () => (VACIO ? [] : PRODUCTOS)

createServer(async (req, res) => {
  const url = new URL(req.url, `http://localhost:${PUERTO}`)
  const ruta = url.pathname
  console.log(new Date().toISOString().slice(11, 19), req.method, req.url)

  if (ruta.startsWith('/fotos/')) {
    try {
      const nombre = ruta.slice('/fotos/'.length).replace(/[^a-z0-9.-]/gi, '')
      const datos = await readFile(join(AQUI, 'fotos', nombre))
      res.writeHead(200, { 'Content-Type': nombre.endsWith('.mp4') ? 'video/mp4' : 'image/jpeg', 'Cache-Control': 'public, max-age=3600' })
      return res.end(datos)
    } catch {
      res.writeHead(404)
      return res.end()
    }
  }

  // Solo pruebas: POST /__precio?slug=…&precio=… cambia un precio, para comprobar que /api/revalidar refresca la tienda.
  if (ruta === '/__precio' && req.method === 'POST') {
    const p = PRODUCTOS.find((x) => x.slug === url.searchParams.get('slug'))
    if (!p) return responder(res, 404, { error: 'No encontrado' }, false)
    p.precio = url.searchParams.get('precio')
    return responder(res, 200, { slug: p.slug, precio: p.precio }, false)
  }

  if (ruta === '/publico/catalogo') {
    const orden = url.searchParams.get('orden') || 'destacados'
    if (!ORDEN[orden]) return responder(res, 422, { error: 'Orden desconocido' })
    const categoria = url.searchParams.get('categoria')
    // Igual que el backend: sin tildes y palabra por palabra.
    const plano = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
    const palabras = plano(url.searchParams.get('q') || '').split(/\s+/).filter(Boolean)
    const coincide = (p) => palabras.every((w) => plano(`${p.nombre} ${p.descripcion}`).includes(w))
    const pagina = Number(url.searchParams.get('pagina') || 1)
    const porPagina = Number(url.searchParams.get('porPagina') || 24)
    let lista = productos().filter((p) => (!categoria || p.categoria?.slug === categoria) && coincide(p))
    lista = [...lista].sort(ORDEN[orden])
    const desde = (pagina - 1) * porPagina
    return responder(res, 200, { productos: lista.slice(desde, desde + porPagina).map(tarjeta), total: lista.length, pagina, porPagina })
  }
  if (ruta.startsWith('/publico/productos/')) {
    const p = productos().find((x) => x.slug === ruta.slice('/publico/productos/'.length))
    return p ? responder(res, 200, ficha(p)) : responder(res, 404, { error: 'No encontrado' }, false)
  }
  if (ruta === '/publico/categorias') {
    const cuenta = {}
    for (const p of productos()) if (p.categoria) cuenta[p.categoria.slug] = (cuenta[p.categoria.slug] || 0) + 1
    return responder(
      res,
      200,
      Object.values(CATEGORIAS)
        .filter((c) => cuenta[c.slug])
        .map((c, i) => ({ ...c, imagenUrl: i === 0 ? FOTO(1) : null, productos: cuenta[c.slug] })),
    )
  }
  if (ruta === '/publico/ofertas') return responder(res, 200, VACIO ? [] : OFERTAS)
  if (ruta.startsWith('/publico/seguimiento/')) {
    const codigo = ruta.slice('/publico/seguimiento/'.length).toLowerCase()
    const valido = /^([a-z0-9])\1{23}$/.exec(codigo)
    if (valido?.[1] === '5') return responder(res, 503, { error: 'Caída simulada' }, false)
    const datos = valido ? SEGUIMIENTOS[valido[1]] : null
    if (!datos) return responder(res, 404, { error: 'No encontramos ese pedido o el enlace ya venció.' }, false)
    res.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'private, no-store', 'X-Robots-Tag': 'noindex' })
    return res.end(JSON.stringify(datos))
  }
  if (ruta.startsWith('/publico/viejo/')) {
    // F2c: el id viejo 11111111-1111-4111-8111-111111111111 se trajo y lleva al primer producto; cualquier otro, 404.
    const id = ruta.slice('/publico/viejo/'.length).toLowerCase()
    const primero = productos()[0]
    if (id === '11111111-1111-4111-8111-111111111111' && primero) return responder(res, 200, { slug: primero.slug })
    return responder(res, 404, { error: 'Producto no encontrado.' }, false)
  }
  if (ruta === '/publico/mapa') {
    return responder(res, 200, {
      productos: productos().map((p) => ({ slug: p.slug, actualizadoEn: p.actualizadoEn })),
      categorias: Object.values(CATEGORIAS).map((c) => ({ slug: c.slug })),
    })
  }
  responder(res, 404, { error: 'No encontrado' }, false)
}).listen(PUERTO, () => console.log(`API simulada en http://localhost:${PUERTO}${VACIO ? ' (sin productos)' : ''}`))
