import 'server-only'

import { NextResponse, type NextRequest } from 'next/server'

import { direccionDeProductoViejo } from './publico'

/**
 * Enlaces de la tienda vieja (fase F2c): `/tienda/<id>` y `/product/<id>`.
 *
 * Si el producto se trajo al panel y está en la web, lleva a su ficha nueva
 * para siempre (308: los buscadores pasan la posición a la dirección nueva).
 * Si no, al catálogo, pero solo por ahora (307): el producto puede llegar
 * después. Nunca termina en una página de error.
 */
export async function redirigirProductoViejo(request: NextRequest, id: string) {
  const destino = await direccionDeProductoViejo(id)
  const respuesta = NextResponse.redirect(new URL(destino ?? '/tienda', request.url), destino ? 308 : 307)
  respuesta.headers.set('Cache-Control', destino ? 'public, max-age=3600' : 'public, max-age=300')
  return respuesta
}
