/**
 * Formatos de texto de la tienda: dinero, fechas y métodos de pago.
 */

/** "12.5" o "12.50" → "$12.50" (dólares, como se escribe en Ecuador en los chats). */
export function dinero(valor: string | number | null | undefined): string {
  const numero = typeof valor === 'number' ? valor : Number.parseFloat(valor ?? '')
  if (!Number.isFinite(numero)) return ''
  return `$${numero.toFixed(2)}`
}

/** "2026-12-15T05:00:00+00:00" → "15 de diciembre" (hora de Ecuador). */
export function fechaCorta(iso: string): string {
  const fecha = new Date(iso)
  if (Number.isNaN(fecha.getTime())) return ''
  return new Intl.DateTimeFormat('es-EC', {
    day: 'numeric',
    month: 'long',
    timeZone: 'America/Guayaquil',
  }).format(fecha)
}

/** "2026-12-15T15:30:00+00:00" → "15 de diciembre, 10:30" (hora de Ecuador). */
export function fechaYHora(iso: string): string {
  const fecha = new Date(iso)
  if (Number.isNaN(fecha.getTime())) return ''
  const dia = fechaCorta(iso)
  const hora = new Intl.DateTimeFormat('es-EC', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
    timeZone: 'America/Guayaquil',
  }).format(fecha)
  return `${dia}, ${hora}`
}

/**
 * Métodos de pago que se muestran al cliente. Solo los que existen de verdad:
 * la tienda NUNCA cobra con tarjeta, así que cualquier otro valor se ignora.
 */
const METODOS: Record<string, string> = {
  contraentrega: 'Efectivo al recibir',
  efectivo: 'Efectivo al recibir',
  transferencia: 'Transferencia bancaria',
}

export function metodosDePago(metodos: string[]): string[] {
  const vistos = new Set<string>()
  for (const metodo of metodos) {
    const texto = METODOS[metodo.trim().toLowerCase()]
    if (texto) vistos.add(texto)
  }
  return [...vistos]
}

/** Texto corto de un precio por cantidad: «2 por $22.00». */
export function textoPorCantidad(cantidad: number, precioTotal: string): string {
  return `${cantidad} por ${dinero(precioTotal)}`
}
