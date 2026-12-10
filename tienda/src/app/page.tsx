import Link from 'next/link'
import { ArrowRight } from '@/components/iconos'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { CatalogoEnPreparacion } from '@/components/estados'
import { Foto } from '@/components/foto'
import { PasosCompra, Preguntas, PREGUNTAS, Promesas } from '@/components/informacion'
import { GrillaProductos } from '@/components/tarjeta-producto'
import { TarjetaOferta } from '@/components/tarjeta-oferta'
import { MENSAJE_GENERAL } from '@/lib/negocio'
import { leerCatalogo, leerCategorias, leerOfertas } from '@/lib/publico'

// Portada guardada y rehecha como máximo cada 5 minutos (o al instante si el backend avisa).
export const revalidate = 300

export default async function Portada() {
  const [destacados, categorias, ofertas] = await Promise.all([
    leerCatalogo({ orden: 'destacados', porPagina: 8 }),
    leerCategorias(),
    leerOfertas(),
  ])
  const hayProductos = destacados.total > 0
  const hayDestacados = destacados.productos.some((p) => p.destacado)

  return (
    <>
      {/* ── Portada ── */}
      <section className="bg-tinta text-white">
        <div className="mx-auto grid max-w-6xl items-center gap-8 px-4 py-10 md:grid-cols-2 md:px-6 md:py-16">
          <div>
            <p className="inline-block rounded-full border border-white/25 px-3 py-1 text-xs font-medium uppercase tracking-wide">
              Envío a todo Ecuador · Pagas al recibir
            </p>
            <h1 className="mt-4 text-4xl font-bold leading-[1.05] tracking-tight md:text-6xl">
              Lo pides por WhatsApp. Lo pagas cuando llega.
            </h1>
            <p className="mt-4 max-w-md text-base leading-relaxed text-neutral-300 md:text-lg">
              Elige tu producto, escríbenos y te lo llevamos a tu ciudad. Pagas en efectivo al recibirlo o por
              transferencia.
            </p>
            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <Link
                href="/tienda"
                className="inline-flex min-h-12 items-center justify-center gap-2 rounded-full bg-white px-6 text-base font-bold text-tinta hover:bg-neutral-200"
              >
                Ver productos <ArrowRight className="h-5 w-5" aria-hidden="true" />
              </Link>
              <BotonWhatsapp mensaje={MENSAJE_GENERAL} variante="borde">
                Escríbenos
              </BotonWhatsapp>
            </div>
          </div>
          {hayProductos && (
            <ul className="hidden grid-cols-2 gap-3 md:grid" aria-label="Algunos de nuestros productos">
              {destacados.productos.slice(0, 4).map((producto, i) => (
                <li key={producto.slug} className="relative aspect-square overflow-hidden rounded-2xl bg-neutral-800">
                  <Link href={`/p/${producto.slug}`} className="block h-full w-full">
                    <Foto url={producto.imagenUrl} alt={producto.nombre} sizes="270px" prioridad={i < 2} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>

      <div className="mx-auto max-w-6xl px-4 md:px-6">
        {/* ── Promesas ── */}
        <section aria-label="Por qué comprar en AzoShop" className="-mt-px pt-6">
          <Promesas />
        </section>

        {/* ── Destacados ── */}
        <section aria-labelledby="titulo-destacados" className="mt-12">
          <div className="flex items-end justify-between gap-4">
            <h2 id="titulo-destacados" className="text-2xl font-bold tracking-tight">
              {hayDestacados ? 'Destacados' : 'Nuestros productos'}
            </h2>
            {hayProductos && (
              <Link href="/tienda" className="shrink-0 py-2 text-sm font-medium underline underline-offset-4">
                Ver todos
              </Link>
            )}
          </div>
          <div className="mt-5">
            {hayProductos ? (
              <GrillaProductos productos={destacados.productos} prioridad={2} />
            ) : (
              <CatalogoEnPreparacion />
            )}
          </div>
        </section>

        {/* ── Categorías ── */}
        {categorias.length > 0 && (
          <section aria-labelledby="titulo-categorias" className="mt-12">
            <h2 id="titulo-categorias" className="text-2xl font-bold tracking-tight">
              Categorías
            </h2>
            <ul className="mt-5 grid grid-cols-2 gap-3 md:grid-cols-4">
              {categorias.map((categoria) => (
                <li key={categoria.slug}>
                  <Link
                    href={`/tienda?categoria=${categoria.slug}`}
                    className="group flex items-center gap-2.5 rounded-xl border border-linea p-2.5 hover:border-tinta"
                  >
                    <span className="relative h-12 w-12 shrink-0 overflow-hidden rounded-lg bg-fondo">
                      <Foto url={categoria.imagenUrl} alt="" sizes="48px" />
                    </span>
                    <span className="min-w-0">
                      <span className="line-clamp-2 font-bold leading-snug [overflow-wrap:anywhere]">{categoria.nombre}</span>
                      <span className="block text-xs text-suave">
                        {categoria.productos} {categoria.productos === 1 ? 'producto' : 'productos'}
                      </span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* ── Ofertas ── */}
        {ofertas.length > 0 && (
          <section aria-labelledby="titulo-ofertas" className="mt-12">
            <div className="flex items-end justify-between gap-4">
              <h2 id="titulo-ofertas" className="text-2xl font-bold tracking-tight">
                Ofertas
              </h2>
              <Link href="/ofertas" className="shrink-0 py-2 text-sm font-medium underline underline-offset-4">
                Ver todas
              </Link>
            </div>
            <ul className="mt-5 grid gap-4 md:grid-cols-3">
              {ofertas.slice(0, 3).map((oferta) => (
                <li key={oferta.id} className="flex">
                  <TarjetaOferta oferta={oferta} />
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* ── Cómo comprar ── */}
        <section aria-labelledby="titulo-como-comprar" className="mt-12">
          <h2 id="titulo-como-comprar" className="text-2xl font-bold tracking-tight">
            Cómo comprar
          </h2>
          <div className="mt-5">
            <PasosCompra />
          </div>
        </section>

        {/* ── Preguntas ── */}
        <section aria-labelledby="titulo-preguntas" className="mt-12">
          <h2 id="titulo-preguntas" className="text-2xl font-bold tracking-tight">
            Preguntas frecuentes
          </h2>
          <div className="mt-5">
            <Preguntas preguntas={PREGUNTAS} />
          </div>
          <p className="mt-4 text-sm leading-relaxed text-suave">
            ¿Tienes otra duda? Mira{' '}
            <Link href="/ayuda" className="font-medium text-tinta underline underline-offset-2">
              todas las preguntas de ayuda
            </Link>{' '}
            o escríbenos por WhatsApp. ¿Ya hiciste tu pedido?{' '}
            <Link href="/seguimiento" className="font-medium text-tinta underline underline-offset-2">
              Síguelo aquí
            </Link>
            .
          </p>
        </section>
      </div>
    </>
  )
}
