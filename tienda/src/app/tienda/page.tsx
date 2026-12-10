import type { Metadata } from 'next'
import Link from 'next/link'
import { redirect } from 'next/navigation'
import { Search } from '@/components/iconos'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { CatalogoEnPreparacion } from '@/components/estados'
import { Migas } from '@/components/migas'
import { SelectorOrden } from '@/components/selector-orden'
import { GrillaProductos } from '@/components/tarjeta-producto'
import { MENSAJE_GENERAL } from '@/lib/negocio'
import {
  esSlugValido,
  LARGO_MAXIMO_BUSQUEDA,
  leerCatalogo,
  leerCategorias,
  MAXIMA_PAGINA,
} from '@/lib/publico'
import { ORDENES, type Orden } from '@/lib/tipos'

type Busqueda = Record<string, string | string[] | undefined>

/** Lee y limpia los filtros de la dirección (?categoria=…&q=…&orden=…&pagina=…). */
function leerFiltros(busqueda: Busqueda) {
  const texto = (clave: string) => {
    const valor = busqueda[clave]
    return (Array.isArray(valor) ? valor[0] : valor) ?? ''
  }
  const categoria = texto('categoria')
  const q = texto('q').split(/\s+/).join(' ').trim().slice(0, LARGO_MAXIMO_BUSQUEDA)
  const orden = (ORDENES as readonly string[]).includes(texto('orden')) ? (texto('orden') as Orden) : 'destacados'
  const pagina = Number.parseInt(texto('pagina'), 10)
  return {
    categoria: esSlugValido(categoria) ? categoria : '',
    q,
    orden,
    pagina: Number.isFinite(pagina) && pagina >= 1 && pagina <= MAXIMA_PAGINA ? pagina : 1,
  }
}

/** La dirección del catálogo con los filtros dados (sin los que están en su valor por defecto). */
function enlace(filtros: { categoria?: string; q?: string; orden?: Orden; pagina?: number }) {
  const parametros = new URLSearchParams()
  if (filtros.categoria) parametros.set('categoria', filtros.categoria)
  if (filtros.q) parametros.set('q', filtros.q)
  if (filtros.orden && filtros.orden !== 'destacados') parametros.set('orden', filtros.orden)
  if (filtros.pagina && filtros.pagina > 1) parametros.set('pagina', String(filtros.pagina))
  const texto = parametros.toString()
  return texto ? `/tienda?${texto}` : '/tienda'
}

/** La tienda vieja enlazaba «?category=Nombre»: se convierte al formato nuevo. */
function aSlug(nombre: string) {
  return nombre
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 80)
}

export async function generateMetadata({ searchParams }: PageProps<'/tienda'>): Promise<Metadata> {
  const filtros = leerFiltros(await searchParams)
  const categorias = filtros.categoria ? await leerCategorias() : []
  const categoria = categorias.find((c) => c.slug === filtros.categoria)
  const titulo = categoria ? categoria.nombre : 'Productos'
  return {
    title: titulo,
    description: categoria
      ? `${categoria.nombre}: pide por WhatsApp con envío a todo Ecuador y paga al recibir.`
      : 'Todos los productos de AzoShop. Pide por WhatsApp con envío a todo Ecuador y paga al recibir.',
    alternates: { canonical: categoria ? `/tienda?categoria=${categoria.slug}` : '/tienda' },
    // Las búsquedas y las páginas 2, 3… no se indexan en Google (son copias del catálogo).
    robots: filtros.q || filtros.pagina > 1 || filtros.orden !== 'destacados' ? { index: false, follow: true } : undefined,
  }
}

export default async function Catalogo({ searchParams }: PageProps<'/tienda'>) {
  const busqueda = await searchParams
  const antigua = typeof busqueda.category === 'string' ? aSlug(busqueda.category) : ''
  if (antigua && !busqueda.categoria) redirect(enlace({ categoria: antigua }))

  const filtros = leerFiltros(busqueda)
  const [catalogo, categorias] = await Promise.all([
    leerCatalogo({
      categoria: filtros.categoria || undefined,
      q: filtros.q || undefined,
      orden: filtros.orden,
      pagina: filtros.pagina,
    }),
    leerCategorias(),
  ])
  const categoria = categorias.find((c) => c.slug === filtros.categoria)
  const totalPaginas = Math.max(1, Math.ceil(catalogo.total / catalogo.porPagina))
  const hayFiltros = Boolean(filtros.categoria || filtros.q)
  const base: Record<string, string> = {}
  if (filtros.categoria) base.categoria = filtros.categoria
  if (filtros.q) base.q = filtros.q

  return (
    <div className="mx-auto max-w-6xl px-4 py-6 md:px-6 md:py-8">
      <Migas
        migas={
          categoria
            ? [{ nombre: 'Inicio', href: '/' }, { nombre: 'Productos', href: '/tienda' }, { nombre: categoria.nombre }]
            : [{ nombre: 'Inicio', href: '/' }, { nombre: 'Productos' }]
        }
      />
      <h1 className="mt-3 text-3xl font-bold tracking-tight">{categoria ? categoria.nombre : 'Productos'}</h1>

      {/* Buscar: es un formulario normal, funciona aunque el JavaScript no cargue. */}
      <form action="/tienda" method="get" role="search" className="mt-4 flex gap-2" id="buscar">
        {filtros.categoria && <input type="hidden" name="categoria" value={filtros.categoria} />}
        {filtros.orden !== 'destacados' && <input type="hidden" name="orden" value={filtros.orden} />}
        <label htmlFor="q" className="sr-only">
          Buscar productos
        </label>
        <input
          id="q"
          name="q"
          type="search"
          defaultValue={filtros.q}
          maxLength={LARGO_MAXIMO_BUSQUEDA}
          placeholder="¿Qué estás buscando?"
          enterKeyHint="search"
          className="min-h-12 w-full min-w-0 flex-1 rounded-full border border-linea bg-white px-4 text-base outline-offset-2"
        />
        <button
          type="submit"
          className="flex min-h-12 shrink-0 items-center gap-2 rounded-full bg-tinta px-5 font-bold text-white hover:bg-neutral-800"
        >
          <Search className="h-5 w-5" aria-hidden="true" />
          <span className="sr-only sm:not-sr-only">Buscar</span>
        </button>
      </form>

      {/* Categorías: fila que se desliza de lado en el celular. */}
      {categorias.length > 0 && (
        <nav aria-label="Categorías" className="-mx-4 mt-4 md:mx-0">
          <ul className="sin-barra flex gap-2 overflow-x-auto px-4 pb-1 md:flex-wrap md:px-0">
            <li className="shrink-0">
              <Chip href={enlace({ q: filtros.q, orden: filtros.orden })} activo={!filtros.categoria}>
                Todos
              </Chip>
            </li>
            {categorias.map((c) => (
              <li key={c.slug} className="shrink-0">
                <Chip href={enlace({ categoria: c.slug, q: filtros.q, orden: filtros.orden })} activo={c.slug === filtros.categoria}>
                  {c.nombre}
                </Chip>
              </li>
            ))}
          </ul>
        </nav>
      )}

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-suave" aria-live="polite">
          {filtros.q ? (
            <>
              {catalogo.total} {catalogo.total === 1 ? 'resultado' : 'resultados'} para «
              <span className="font-medium text-tinta">{filtros.q}</span>»
            </>
          ) : (
            <>
              {catalogo.total} {catalogo.total === 1 ? 'producto' : 'productos'}
            </>
          )}
        </p>
        {catalogo.total > 1 && <SelectorOrden orden={filtros.orden} base={base} />}
      </div>

      <div className="mt-5">
        <h2 className="sr-only">Lista de productos</h2>
        {catalogo.productos.length > 0 ? (
          <GrillaProductos productos={catalogo.productos} prioridad={2} />
        ) : hayFiltros ? (
          <div className="rounded-2xl bg-fondo p-6 text-center">
            <p className="text-lg font-bold">No encontramos productos con esos filtros</p>
            <p className="mx-auto mt-2 max-w-md text-sm text-suave">
              Prueba con otra palabra o mira todo el catálogo. Si buscas algo que no está, escríbenos y te ayudamos.
            </p>
            <div className="mt-4 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Link href="/tienda" className="inline-flex min-h-12 items-center rounded-full border border-tinta px-6 font-bold">
                Ver todos los productos
              </Link>
              <BotonWhatsapp mensaje={MENSAJE_GENERAL}>Escríbenos</BotonWhatsapp>
            </div>
          </div>
        ) : (
          <CatalogoEnPreparacion />
        )}
      </div>

      {totalPaginas > 1 && (
        <nav aria-label="Páginas del catálogo" className="mt-10 flex items-center justify-between gap-3">
          {filtros.pagina > 1 ? (
            <Link
              href={enlace({ ...filtros, pagina: filtros.pagina - 1 })}
              className="inline-flex min-h-12 items-center rounded-full border border-linea px-5 font-medium hover:border-tinta"
            >
              ← Anterior
            </Link>
          ) : (
            <span />
          )}
          <p className="text-sm text-suave">
            Página {Math.min(filtros.pagina, totalPaginas)} de {totalPaginas}
          </p>
          {filtros.pagina < totalPaginas ? (
            <Link
              href={enlace({ ...filtros, pagina: filtros.pagina + 1 })}
              className="inline-flex min-h-12 items-center rounded-full border border-linea px-5 font-medium hover:border-tinta"
            >
              Siguiente →
            </Link>
          ) : (
            <span />
          )}
        </nav>
      )}
    </div>
  )
}

function Chip({ href, activo, children }: { href: string; activo: boolean; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      aria-current={activo ? 'page' : undefined}
      className={`inline-flex min-h-10 items-center rounded-full border px-4 text-sm font-medium whitespace-nowrap ${
        activo ? 'border-tinta bg-tinta text-white' : 'border-linea bg-white hover:border-tinta'
      }`}
    >
      {children}
    </Link>
  )
}
