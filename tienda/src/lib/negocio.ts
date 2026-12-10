/**
 * Datos fijos del negocio que se muestran en la tienda.
 *
 * Es el ÚNICO lugar donde viven el número de WhatsApp, el correo y los datos de
 * identificación que exige la Ley Orgánica de Defensa del Consumidor (quién
 * vende, con qué RUC y desde dónde). Si algo cambia, se cambia aquí.
 */

export const NEGOCIO = {
  marca: 'AzoShop',
  responsable: 'Freddy Javier Paguay',
  ruc: '0931730220',
  ciudad: 'Azogues, Ecuador',
  correo: 'soporte@azoshopec.com',
  instagram: 'azoshop.ec',
  dominio: 'https://azoshopec.com',
} as const

/**
 * Número de WhatsApp del bot (formato de wa.me: 593 + número sin el 0 inicial).
 * NEXT_PUBLIC_WHATSAPP_NUMBER tiene prioridad si se define en Vercel (requiere
 * volver a desplegar: las variables NEXT_PUBLIC_ se fijan al compilar).
 */
export const WHATSAPP_NUMERO = process.env.NEXT_PUBLIC_WHATSAPP_NUMBER || '593963162902'

/** Enlace a WhatsApp con el mensaje ya escrito. */
export function enlaceWhatsapp(mensaje?: string): string {
  const base = `https://wa.me/${WHATSAPP_NUMERO}`
  return mensaje ? `${base}?text=${encodeURIComponent(mensaje)}` : base
}

/** El mensaje general (sin producto) de los botones de ayuda. */
export const MENSAJE_GENERAL = 'Hola, vengo de la tienda web y tengo una consulta.'

/** Para pedir el enlace de seguimiento o preguntar por un pedido ya hecho. */
export const MENSAJE_ESTADO_PEDIDO = 'Hola, quiero saber el estado de mi pedido.'

/**
 * Mensaje para pedir una oferta. Lleva la referencia web del primer producto
 * para que el bot sepa de qué le hablan (el backend la reconoce en cualquier
 * parte del texto con el formato «(ref web: <slug>)»).
 */
export function mensajeDeOferta(nombreOferta: string, slugProducto: string): string {
  return `Hola, me interesa la oferta «${nombreOferta}» (ref web: ${slugProducto})`
}
