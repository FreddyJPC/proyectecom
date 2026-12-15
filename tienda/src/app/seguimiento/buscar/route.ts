import { NextResponse, type NextRequest } from 'next/server'

import { extraerCodigo } from '@/lib/publico'

/**
 * Recibe el formulario de «Sigue tu pedido» (funciona sin JavaScript): saca el
 * código de lo que pegó el cliente y lo lleva a su página. Si no hay un código
 * válido, vuelve al formulario con el aviso #codigo-no-valido.
 */
export function GET(request: NextRequest) {
  const codigo = extraerCodigo(request.nextUrl.searchParams.get('codigo'))
  const destino = new URL(codigo ? `/seguimiento/${codigo}` : '/seguimiento#codigo-no-valido', request.url)
  const respuesta = NextResponse.redirect(destino, 303)
  respuesta.headers.set('Cache-Control', 'no-store')
  respuesta.headers.set('Referrer-Policy', 'no-referrer')
  return respuesta
}
