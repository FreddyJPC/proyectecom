/**
 * Revisión completa de la tienda en el navegador, a 390 px (celular) y 1280 px (computadora):
 *   1. auditoría de accesibilidad axe (debe dar 0 violaciones),
 *   2. que nada se salga de la pantalla de lado,
 *   3. recorridos: ordenar, buscar, elegir categoría, botón de WhatsApp, producto agotado,
 *      y «Sigue tu pedido» (F3): formulario, enlace privado, cabeceras y estados.
 *
 * Requiere la tienda corriendo en :3200 contra la API simulada (ver README.md).
 *   node tools/revisar.mjs                       (todo)
 *   FOTOS=1 node tools/revisar.mjs               (además guarda capturas en tools/capturas/)
 *   VACIO=1 node tools/revisar.mjs               (tienda sin productos: solo axe y desborde)
 */
import fs from 'node:fs'
import { createRequire } from 'node:module'
import { chromium } from 'playwright-core'

const require = createRequire(import.meta.url)
const axeSrc = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8')
const BASE = process.env.BASE || 'http://localhost:3200'
const VACIO = process.env.VACIO === '1'
const CAPTURAS = new URL('./capturas/', import.meta.url).pathname
const COD = (letra) => letra.repeat(24)
const RUTAS = VACIO
  ? ['/', '/tienda', '/ofertas', '/ayuda', '/seguimiento']
  : ['/', '/tienda', '/tienda?categoria=cocina', '/tienda?q=zzz', '/p/set-de-bowls-con-colador', '/p/organizador-giratorio-de-especias',
     '/p/mini-licuadora-portatil', '/p/producto-sin-foto', '/ofertas', '/privacidad', '/terminos', '/devoluciones', '/p/no-existe',
     '/ayuda', '/seguimiento', '/seguimiento#codigo-no-valido', `/seguimiento/${COD('a')}`, `/seguimiento/${COD('b')}`,
     `/seguimiento/${COD('c')}`, `/seguimiento/${COD('d')}`, `/seguimiento/${COD('e')}`, `/seguimiento/${COD('5')}`,
     `/seguimiento/${COD('0')}`]

/** El Chromium preinstalado en las sesiones de Claude (/opt/pw-browsers/chromium-*), si no se indica otro. */
function buscarChromium() {
  if (process.env.CHROMIUM_PATH) return process.env.CHROMIUM_PATH
  try {
    const carpeta = fs.readdirSync('/opt/pw-browsers').find((n) => /^chromium-\d+$/.test(n))
    for (const sub of ['chrome-linux64', 'chrome-linux']) {
      const ruta = `/opt/pw-browsers/${carpeta}/${sub}/chrome`
      if (carpeta && fs.existsSync(ruta)) return ruta
    }
  } catch {
    // sin carpeta: playwright-core usa su propio navegador
  }
  return undefined
}

const browser = await chromium.launch({ executablePath: buscarChromium(), args: ['--no-sandbox'] })
let fallas = 0
const ok = (cumple, texto) => {
  if (!cumple) fallas++
  console.log(`${cumple ? 'OK   ' : 'FALLA'} ${texto}`)
}
if (process.env.FOTOS) fs.mkdirSync(CAPTURAS, { recursive: true })

for (const [nombre, viewport] of [['movil', { width: 390, height: 844 }], ['pc', { width: 1280, height: 900 }]]) {
  const contexto = await browser.newContext({ viewport })
  const page = await contexto.newPage()
  for (const ruta of RUTAS) {
    await page.goto(BASE + ruta, { waitUntil: 'networkidle' })
    const desborde = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    await page.addScriptTag({ content: axeSrc })
    const violaciones = await page.evaluate(async () => {
      const r = await window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] } })
      return r.violations.map((v) => `${v.id} (${v.nodes.map((n) => n.target.join(' ')).slice(0, 2).join(' | ')})`)
    })
    ok(desborde <= 0 && violaciones.length === 0, `[${nombre}] ${ruta}${desborde > 0 ? ` desborde ${desborde}px` : ''}${violaciones.length ? ` axe: ${violaciones.join('; ')}` : ''}`)
    if (process.env.FOTOS) await page.screenshot({ path: `${CAPTURAS}${nombre}-${ruta.replace(/[^a-z0-9]+/gi, '_') || 'inicio'}.png`, fullPage: true })
  }
  await contexto.close()
}

if (!VACIO) {
  const page = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage()
  await page.goto(BASE + '/tienda', { waitUntil: 'networkidle' })
  await page.selectOption('select[name=orden]', 'precio_asc')
  await page.waitForURL(/orden=precio_asc/)
  await page.waitForLoadState('networkidle')
  ok((await page.locator('main ul li h3').first().innerText()).includes('sin foto'), 'ordenar de menor a mayor precio')
  await page.fill('#q', 'lampara')
  await page.click('form[role=search] button[type=submit]')
  await page.waitForURL(/q=lampara/)
  ok(page.url().includes('orden=precio_asc'), 'buscar conserva el orden elegido')
  ok((await page.locator('main ul li h3').count()) === 1, 'buscar «lampara» (sin tilde) encuentra «Lámpara»')
  await page.click('nav[aria-label=Categorías] >> text=Hogar')
  await page.waitForURL(/categoria=hogar/)
  ok(page.url().includes('q=lampara'), 'elegir categoría conserva la búsqueda')

  await page.goto(BASE + '/p/set-de-bowls-con-colador', { waitUntil: 'networkidle' })
  const href = await page.locator('[data-barra-pedido] a').getAttribute('href')
  ok(href.startsWith('https://wa.me/593963162902?text='), 'el botón abre WhatsApp con el número del bot')
  ok(
    new URL(href).searchParams.get('text') === 'Hola, me interesa Set de 3 bowls con colador y rallador (ref web: set-de-bowls-con-colador)',
    'el mensaje lleva la referencia web que reconoce Victoria',
  )
  ok((await page.locator('[data-boton-flotante]').evaluate((e) => getComputedStyle(e).display)) === 'none', 'en la ficha no se ve el botón flotante')
  ok(await page.locator('[data-barra-pedido]').isVisible(), 'en la ficha se ve la barra fija del celular')
  ok((await page.locator('video').getAttribute('preload')) === 'none', 'el video no se descarga hasta tocar play')
  await page.goto(BASE + '/', { waitUntil: 'networkidle' })
  ok((await page.locator('text=/Termina en \\d+ d \\d+ h/').count()) > 0, 'la oferta muestra la cuenta regresiva')
  await page.goto(BASE + '/p/mini-licuadora-portatil', { waitUntil: 'networkidle' })
  ok((await page.locator('[data-barra-pedido] a').innerText()).includes('Preguntar cuándo vuelve'), 'producto agotado: «Preguntar cuándo vuelve»')

  // ── «Sigue tu pedido» (F3) ──
  await page.goto(BASE + '/seguimiento', { waitUntil: 'networkidle' })
  ok(!(await page.locator('#codigo-no-valido').isVisible()), 'seguimiento: el aviso de código no válido empieza oculto')
  await page.fill('#codigo', `  https://azoshopec.com/seguimiento/${COD('a').toUpperCase()}?x=1 `)
  await page.click('form[action="/seguimiento/buscar"] button[type=submit]')
  await page.waitForURL(new RegExp(`/seguimiento/${COD('a')}$`))
  ok((await page.locator('h1').innerText()) === 'Tu pedido va en camino', 'seguimiento: pegar el enlace completo lleva al pedido')
  ok((await page.locator('text=Ten listos').innerText()).includes('$24.99'), 'seguimiento: recuerda cuánto pagar al recibir')
  const rastreo = page.locator('a:has-text("Ver en Servientrega")')
  ok((await rastreo.getAttribute('rel'))?.includes('noopener') && (await rastreo.getAttribute('referrerpolicy')) === 'no-referrer',
     'seguimiento: el rastreo se abre sin pasar la dirección privada')
  await page.goto(BASE + '/seguimiento', { waitUntil: 'networkidle' })
  await page.fill('#codigo', 'esto no es un código')
  await page.click('form[action="/seguimiento/buscar"] button[type=submit]')
  await page.waitForURL(/\/seguimiento#codigo-no-valido$/)
  ok(await page.locator('#codigo-no-valido').isVisible(), 'seguimiento: un código no válido vuelve con el aviso')

  const privada = await page.request.get(`${BASE}/seguimiento/${COD('a')}`)
  const cab = privada.headers()
  ok(cab['referrer-policy'] === 'no-referrer' && (cab['x-robots-tag'] || '').includes('noindex') && (cab['cache-control'] || '').includes('no-store'),
     `seguimiento: cabeceras privadas (${cab['referrer-policy']} · ${cab['x-robots-tag']} · ${cab['cache-control']})`)
  ok((await page.request.get(`${BASE}/seguimiento/${COD('0')}`)).status() === 404, 'seguimiento: código inexistente da 404')
  await page.goto(`${BASE}/seguimiento/${COD('5')}`, { waitUntil: 'networkidle' })
  ok((await page.locator('h1').innerText()).includes('No pudimos cargar'), 'seguimiento: si la API falla, se ofrece WhatsApp')
  await page.goto(`${BASE}/seguimiento/${COD('b')}`, { waitUntil: 'networkidle' })
  ok((await page.locator('text=Tu compra llega en 2 paquetes').count()) === 1 && (await page.locator('text=Otros productos de tu compra').count()) === 1,
     'seguimiento: dos paquetes y la línea de otros productos')
  ok((await page.locator('ol[aria-label="Pasos de tu pedido"] li').count()) === 5, 'seguimiento: el paso «en la agencia» aparece cuando corresponde')
  const robots = await (await page.request.get(`${BASE}/robots.txt`)).text()
  ok(robots.includes('Disallow: /seguimiento/'), 'robots.txt no rastrea los enlaces privados')
}

await browser.close()
console.log(fallas ? `\n${fallas} FALLA(S)` : '\nTODO OK')
process.exit(fallas ? 1 : 0)
