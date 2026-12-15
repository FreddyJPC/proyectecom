import type { Metadata } from 'next'
import Link from 'next/link'
import { notFound } from 'next/navigation'
import { Banknote, Landmark, RotateCcw } from '@/components/iconos'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { Entregas } from '@/components/entregas'
import { Galeria } from '@/components/galeria'
import { Migas } from '@/components/migas'
import { GrillaProductos } from '@/components/tarjeta-producto'
import { dinero, metodosDePago, textoPorCantidad } from '@/lib/formato'
import { NEGOCIO } from '@/lib/negocio'
import { leerCatalogo, leerMapa, leerProducto } from '@/lib/publico'
import type { Ficha } from '@/lib/tipos'

// Cada ficha se guarda ya armada y se rehace como máximo cada 5 minutos (o al
// instante cuando Freddy cambia el producto en el panel).
export const revalidate = 300

/** Al publicar se arman de una vez las fichas que ya están en la web; las nuevas se arman en su primera visita. */
export async function generateStaticParams() {
  try {
    const mapa = await leerMapa()
    return mapa.productos.map((p) => ({ slug: p.slug }))
  } catch {
    return []
  }
}

/** Primeros ~155 caracteres de la descripción, cortados en una palabra completa. */
function resumen(texto: string, largo = 155) {
  const limpio = texto.replace(/\s+/g, ' ').trim()
  if (limpio.length <= largo) return limpio
  return `${limpio.slice(0, limpio.lastIndexOf(' ', largo)).trim()}…`
}

export async function generateMetadata({ params }: PageProps<'/p/[slug]'>): Promise<Metadata> {
  const { slug } = await params
  const producto = await leerProducto(slug)
  if (!producto) return { title: 'Producto no disponible', robots: { index: false } }
  const descripcion =
    resumen(producto.descripcion) ||
    `${producto.nombre} a ${dinero(producto.precio)}. Pide por WhatsApp con envío a todo Ecuador y paga al recibir.`
  const foto = producto.imagenes.find((i) => i.tipo !== 'video')?.url ?? producto.imagenUrl
  return {
    title: producto.nombre,
    description: descripcion,
    alternates: { canonical: `/p/${producto.slug}` },
    openGraph: {
      title: `${producto.nombre} · ${dinero(producto.precio)}`,
      description: descripcion,
      url: `/p/${producto.slug}`,
      images: foto ? [{ url: foto }] : undefined,
    },
  }
}

/** Datos estructurados para Google (precio, disponibilidad y foto del producto). */
function datosParaGoogle(producto: Ficha) {
  const datos = {
    '@context': 'https://schema.org',
    '@type': 'Product',
    name: producto.nombre,
    description: resumen(producto.descripcion, 500) || undefined,
    image: producto.imagenes.filter((i) => i.tipo !== 'video').map((i) => i.url),
    category: producto.categoria?.nombre,
    offers: {
      '@type': 'Offer',
      url: `${NEGOCIO.dominio}/p/${producto.slug}`,
      priceCurrency: 'USD',
      price: producto.precio,
      availability: producto.agotado ? 'https://schema.org/OutOfStock' : 'https://schema.org/InStock',
      seller: { '@type': 'Organization', name: NEGOCIO.marca },
    },
  }
  // «<» escapado para que un texto del panel no pueda cerrar la etiqueta <script>.
  return JSON.stringify(datos).replace(/</g, '\\u003c')
}

export default async function FichaDeProducto({ params }: PageProps<'/p/[slug]'>) {
  const { slug } = await params
  const producto = await leerProducto(slug)
  if (!producto) notFound()

  const relacionados = producto.categoria
    ? (await leerCatalogo({ categoria: producto.categoria.slug, porPagina: 5 })).productos
        .filter((p) => p.slug !== producto.slug)
        .slice(0, 4)
    : []
  const metodos = metodosDePago(producto.metodosPago)
  const textoBoton = producto.agotado ? 'Preguntar cuándo vuelve' : 'Pedir por WhatsApp'

  return (
    <div className="mx-auto max-w-6xl px-4 pb-28 pt-4 md:px-6 md:pb-12 md:pt-6">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: datosParaGoogle(producto) }} />
      <Migas
        migas={[
          { nombre: 'Inicio', href: '/' },
          producto.categoria
            ? { nombre: producto.categoria.nombre, href: `/tienda?categoria=${producto.categoria.slug}` }
            : { nombre: 'Productos', href: '/tienda' },
          { nombre: producto.nombre },
        ]}
      />

      <div className="mt-4 grid gap-6 md:grid-cols-[minmax(0,1fr)_minmax(0,26rem)] md:gap-10">
        <Galeria nombre={producto.nombre} imagenes={producto.imagenes} agotado={producto.agotado} />

        <div className="md:sticky md:top-24 md:self-start">
          <h1 className="text-2xl font-bold leading-tight tracking-tight md:text-3xl">{producto.nombre}</h1>

          {/* ── Precio ── */}
          <div className="mt-4 rounded-2xl bg-fondo p-4">
            <p className="flex flex-wrap items-baseline gap-x-2">
              <span className="text-3xl font-bold">{dinero(producto.precio)}</span>
              <span className="text-sm text-suave">pagas al recibir</span>
            </p>
            {producto.precioTransferencia && (
              <p className="mt-1 text-sm">
                <span className="font-bold">{dinero(producto.precioTransferencia)}</span>{' '}
                <span className="text-suave">si pagas por transferencia</span>
              </p>
            )}
            {producto.porCantidad.length > 0 && (
              <div className="mt-3">
                <p className="text-xs font-bold uppercase tracking-wide text-suave">Más unidades, mejor precio</p>
                <ul className="mt-2 flex flex-wrap gap-2">
                  {producto.porCantidad.map((escala) => (
                    <li
                      key={escala.cantidad}
                      className="rounded-full border border-oferta bg-white px-3 py-1.5 text-sm font-bold text-oferta"
                    >
                      {textoPorCantidad(escala.cantidad, escala.precioTotal)}
                    </li>
                  ))}
                </ul>
                <p className="mt-2 text-xs text-suave">Dinos cuántas quieres al escribirnos.</p>
              </div>
            )}
            {producto.envioIncluido && <p className="mt-3 text-sm font-bold text-whatsapp">Envío incluido</p>}
          </div>

          {producto.agotado && (
            <p className="mt-4 rounded-xl border border-linea p-3 text-sm">
              <span className="font-bold">Por ahora está agotado.</span> Escríbenos y te avisamos cuando vuelva.
            </p>
          )}

          {/* En computadora el botón va aquí; en el celular está en la barra fija de abajo. */}
          <div className="mt-4 hidden md:block">
            <BotonWhatsapp mensaje={producto.mensajeWhatsapp} className="w-full">
              {textoBoton}
            </BotonWhatsapp>
            <p className="mt-2 text-center text-xs text-suave">Te respondemos por WhatsApp. No necesitas crear una cuenta.</p>
          </div>

          {/* ── Pago ── */}
          <ul className="mt-5 space-y-2 text-sm">
            {(metodos.length > 0 ? metodos : ['Efectivo al recibir', 'Transferencia bancaria']).map((metodo) => (
              <li key={metodo} className="flex items-center gap-3">
                {metodo.startsWith('Efectivo') ? (
                  <Banknote className="h-5 w-5 shrink-0" aria-hidden="true" />
                ) : (
                  <Landmark className="h-5 w-5 shrink-0" aria-hidden="true" />
                )}
                {metodo}
              </li>
            ))}
            <li className="flex items-center gap-3">
              <RotateCcw className="h-5 w-5 shrink-0" aria-hidden="true" />
              <span>
                3 días para devolverlo ·{' '}
                <Link href="/devoluciones" className="underline underline-offset-2">
                  cómo funciona
                </Link>
              </span>
            </li>
          </ul>

          <Seccion titulo="¿Cuánto cuesta el envío y cuándo llega?">
            <Entregas
              envioIncluido={producto.envioIncluido}
              tiempoEntrega={producto.tiempoEntrega}
              entregas={producto.entregas}
              envioGratisDesdeUnidades={producto.envioGratisDesdeUnidades}
              envioGratisDesdeMonto={producto.envioGratisDesdeMonto}
            />
          </Seccion>

          {producto.descripcion && (
            <Seccion titulo="Descripción">
              <p className="texto-del-panel text-sm leading-relaxed text-neutral-700">{producto.descripcion}</p>
            </Seccion>
          )}

          {producto.variantes && (
            <Seccion titulo="Opciones disponibles">
              <p className="texto-del-panel text-sm leading-relaxed text-neutral-700">{producto.variantes}</p>
            </Seccion>
          )}

          {producto.preguntasFrecuentes && (
            <Seccion titulo="Preguntas frecuentes">
              <p className="texto-del-panel text-sm leading-relaxed text-neutral-700">{producto.preguntasFrecuentes}</p>
            </Seccion>
          )}
        </div>
      </div>

      {relacionados.length > 0 && (
        <section aria-labelledby="titulo-relacionados" className="mt-14 border-t border-linea pt-8">
          <h2 id="titulo-relacionados" className="text-xl font-bold">
            También te puede interesar
          </h2>
          <div className="mt-5">
            <GrillaProductos productos={relacionados} />
          </div>
        </section>
      )}

      {/* Barra fija del celular: el precio y el botón siempre a mano. */}
      <div
        data-barra-pedido
        className="fixed inset-x-0 bottom-0 z-30 border-t border-linea bg-white/95 px-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3 backdrop-blur md:hidden"
      >
        <div className="flex items-center gap-3">
          <div className="min-w-0">
            <p className="text-lg font-bold leading-none">{dinero(producto.precio)}</p>
            <p className="mt-1 truncate text-xs text-suave">
              {producto.envioIncluido ? 'Envío incluido' : 'Pagas al recibir'}
            </p>
          </div>
          <BotonWhatsapp mensaje={producto.mensajeWhatsapp} className="flex-1">
            {textoBoton}
          </BotonWhatsapp>
        </div>
      </div>
    </div>
  )
}

function Seccion({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return (
    <section className="mt-6 border-t border-linea pt-5">
      <h2 className="mb-3 text-base font-bold">{titulo}</h2>
      {children}
    </section>
  )
}
