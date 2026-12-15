import { createHash, timingSafeEqual } from 'node:crypto'

import { revalidateTag } from 'next/cache'

import { ETIQUETA_CATALOGO } from '@/lib/publico'

/**
 * Aviso del backend: «cambió el catálogo, borra lo guardado».
 *
 * Lo llama `backend/src/integrations/tienda_web.py` después de cada cambio en
 * productos, categorías o precios:
 *   POST /api/revalidar
 *   Authorization: Bearer <TIENDA_WEB_REVALIDAR_SECRETO>
 *   {"etiquetas": ["catalogo"]}
 *
 * El secreto vive en una variable de entorno con el MISMO nombre en Railway
 * (backend) y en Vercel (tienda). Sin secreto configurado, responde 503 y no
 * borra nada.
 */

const ETIQUETAS_PERMITIDAS = new Set([ETIQUETA_CATALOGO])

/** Compara dos textos sin revelar por el tiempo de respuesta cuántas letras coinciden. */
function iguales(a: string, b: string) {
  const resumenA = createHash('sha256').update(a).digest()
  const resumenB = createHash('sha256').update(b).digest()
  return timingSafeEqual(resumenA, resumenB)
}

export async function POST(request: Request) {
  const secreto = process.env.TIENDA_WEB_REVALIDAR_SECRETO ?? ''
  if (secreto.length < 16) {
    return Response.json({ error: 'La tienda no tiene configurado el secreto de revalidación.' }, { status: 503 })
  }

  const autorizacion = request.headers.get('authorization') ?? ''
  const token = autorizacion.startsWith('Bearer ') ? autorizacion.slice('Bearer '.length).trim() : ''
  if (!token || !iguales(token, secreto)) {
    return Response.json({ error: 'No autorizado.' }, { status: 401 })
  }

  let cuerpo: unknown
  try {
    cuerpo = await request.json()
  } catch {
    return Response.json({ error: 'El cuerpo debe ser JSON.' }, { status: 400 })
  }
  const pedidas = (cuerpo as { etiquetas?: unknown })?.etiquetas
  const etiquetas = Array.isArray(pedidas)
    ? [...new Set(pedidas.filter((e): e is string => typeof e === 'string' && ETIQUETAS_PERMITIDAS.has(e)))]
    : []
  if (etiquetas.length === 0) {
    return Response.json({ error: 'Falta «etiquetas» con al menos una etiqueta conocida.' }, { status: 400 })
  }

  // expire 0: lo guardado se descarta ya; la siguiente visita trae el precio nuevo (no uno viejo).
  for (const etiqueta of etiquetas) revalidateTag(etiqueta, { expire: 0 })
  return Response.json({ revalidadas: etiquetas })
}
