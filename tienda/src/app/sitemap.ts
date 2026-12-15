import type { MetadataRoute } from 'next'

import { NEGOCIO } from '@/lib/negocio'
import { leerMapa } from '@/lib/publico'

export const revalidate = 3600

/** Mapa del sitio para Google: páginas fijas, categorías y cada producto publicado. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const fijas: MetadataRoute.Sitemap = ['', '/tienda', '/ofertas', '/ayuda', '/seguimiento', '/devoluciones', '/terminos', '/privacidad'].map(
    (ruta) => ({ url: `${NEGOCIO.dominio}${ruta}` }),
  )
  let mapa: Awaited<ReturnType<typeof leerMapa>> = { productos: [], categorias: [] }
  try {
    mapa = await leerMapa()
  } catch {
    // Si la API no responde, el mapa sale solo con las páginas fijas.
  }
  return [
    ...fijas,
    ...mapa.categorias.map((c) => ({ url: `${NEGOCIO.dominio}/tienda?categoria=${c.slug}` })),
    ...mapa.productos.map((p) => ({
      url: `${NEGOCIO.dominio}/p/${p.slug}`,
      lastModified: p.actualizadoEn ?? undefined,
    })),
  ]
}
