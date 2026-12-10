import 'server-only'

import type { Catalogo, Categoria, Ficha, MapaDelSitio, Oferta, Orden } from './tipos'

/**
 * Cliente de la API pública del backend (`api.azoshopec.com/publico/*`).
 *
 * Solo corre en el servidor: la tienda pinta las páginas allá y el navegador
 * recibe HTML ya armado (rápido en celulares con datos lentos).
 *
 * Caché: cada respuesta se guarda con la etiqueta «catalogo» hasta 5 minutos.
 * Cuando Freddy cambia un producto en el panel, el backend avisa a
 * `/api/revalidar` y la etiqueta se borra al instante; los 5 minutos son el
 * respaldo por si ese aviso no llega.
 */

const BASE = (process.env.PUBLICO_API_URL || 'https://api.azoshopec.com').replace(/\/+$/, '')

/** Segundos que una respuesta puede quedarse guardada sin aviso del backend. */
export const SEGUNDOS_EN_CACHE = 300

/** La etiqueta que el backend manda borrar al cambiar productos, categorías u ofertas. */
export const ETIQUETA_CATALOGO = 'catalogo'

/** Error de la API que no es un 404 (caída, 429 por exceso, 5xx). */
export class ErrorDeApi extends Error {
  constructor(
    public readonly estado: number,
    ruta: string,
  ) {
    super(`La API pública respondió ${estado} en ${ruta}`)
    this.name = 'ErrorDeApi'
  }
}

type Parametros = Record<string, string | number | undefined | null>

async function pedir<T>(ruta: string, parametros: Parametros = {}): Promise<T | null> {
  const url = new URL(`${BASE}/publico${ruta}`)
  for (const [clave, valor] of Object.entries(parametros)) {
    if (valor !== undefined && valor !== null && valor !== '') url.searchParams.set(clave, String(valor))
  }
  const respuesta = await fetch(url, {
    headers: { Accept: 'application/json' },
    next: { revalidate: SEGUNDOS_EN_CACHE, tags: [ETIQUETA_CATALOGO] },
  })
  if (respuesta.status === 404) return null
  if (!respuesta.ok) throw new ErrorDeApi(respuesta.status, ruta)
  return (await respuesta.json()) as T
}

// ─── Reglas de los filtros (las mismas que valida el backend) ────────────────

const PATRON_SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/
export const LARGO_MAXIMO_SLUG = 80
export const LARGO_MAXIMO_BUSQUEDA = 60
export const MAXIMA_PAGINA = 500
export const POR_PAGINA = 24

export function esSlugValido(valor: unknown): valor is string {
  return typeof valor === 'string' && valor.length <= LARGO_MAXIMO_SLUG && PATRON_SLUG.test(valor)
}

// ─── Consultas ───────────────────────────────────────────────────────────────

export type FiltrosDelCatalogo = {
  categoria?: string
  q?: string
  orden?: Orden
  pagina?: number
  porPagina?: number
}

export async function leerCatalogo(filtros: FiltrosDelCatalogo = {}): Promise<Catalogo> {
  const datos = await pedir<Catalogo>('/catalogo', {
    categoria: filtros.categoria,
    q: filtros.q,
    orden: filtros.orden,
    pagina: filtros.pagina,
    porPagina: filtros.porPagina ?? POR_PAGINA,
  })
  return datos ?? { productos: [], total: 0, pagina: 1, porPagina: POR_PAGINA }
}

/** La ficha de un producto, o null si no existe o ya no está publicado. */
export async function leerProducto(slug: string): Promise<Ficha | null> {
  if (!esSlugValido(slug)) return null
  return pedir<Ficha>(`/productos/${slug}`)
}

export async function leerCategorias(): Promise<Categoria[]> {
  return (await pedir<Categoria[]>('/categorias')) ?? []
}

export async function leerOfertas(): Promise<Oferta[]> {
  return (await pedir<Oferta[]>('/ofertas')) ?? []
}

export async function leerMapa(): Promise<MapaDelSitio> {
  return (await pedir<MapaDelSitio>('/mapa')) ?? { productos: [], categorias: [] }
}
