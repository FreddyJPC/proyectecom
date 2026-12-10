/**
 * Productos de la tienda vieja (azoshopec.com/tienda/<id>) que ya pasaron a la
 * tienda nueva: id viejo → dirección nueva (/p/<slug>).
 *
 * Se llena cuando Freddy elige qué productos viejos se migran (fase F2). Un id
 * que no esté aquí lleva al catálogo, nunca a una página de error.
 */
export const PRODUCTOS_DE_LA_TIENDA_VIEJA: Record<string, string> = {}

const PATRON_UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/
const PATRON_SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/

/** Redirecciones de los productos viejos, listas para next.config (la primera que coincide gana). */
export function redireccionesDeProductosViejos() {
  const conocidas = Object.entries(PRODUCTOS_DE_LA_TIENDA_VIEJA).flatMap(([id, slug]) => {
    if (!PATRON_UUID.test(id) || !PATRON_SLUG.test(slug)) {
      throw new Error(`Redirección inválida en redirecciones.ts: ${id} → ${slug}`)
    }
    // La tienda vieja usó dos formatos: /tienda/<id> y, antes, /product/<id>.
    return [
      { source: `/tienda/${id}`, destination: `/p/${slug}`, permanent: true },
      { source: `/product/${id}`, destination: `/p/${slug}`, permanent: true },
    ]
  })
  return [
    ...conocidas,
    { source: '/tienda/:id', destination: '/tienda', permanent: false },
    { source: '/product/:id', destination: '/tienda', permanent: false },
  ]
}
