import type { NextRequest } from 'next/server'

import { redirigirProductoViejo } from '@/lib/enlace-viejo'

/** Ficha de la tienda vieja (`/product/<id>`): a su ficha nueva o al catálogo. Ver `lib/enlace-viejo.ts`. */
export async function GET(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  return redirigirProductoViejo(request, id)
}
