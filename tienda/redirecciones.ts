/**
 * Productos de la tienda vieja (azoshopec.com/tienda/<id>) que ya pasaron a la
 * tienda nueva: id viejo → dirección nueva (/p/<slug>).
 *
 * Desde la fase F2c esto ya no hace falta llenarlo a mano: los productos que se
 * traen con «Traer de la tienda vieja» los resuelven solas las rutas
 * `src/app/tienda/[id]` y `src/app/product/[id]` (preguntan a la API). Esta
 * lista queda solo para casos especiales (un id que deba ir a otra ficha) y
 * gana sobre lo que diga la API. Un id desconocido lleva al catálogo.
 */
export const PRODUCTOS_DE_LA_TIENDA_VIEJA: Record<string, string> = {}

const PATRON_UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/
const PATRON_SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/

/** Redirecciones a mano de productos viejos, listas para next.config. El resto lo resuelven las rutas de F2c. */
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
  return conocidas
}
