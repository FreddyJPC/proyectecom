import Link from 'next/link'

import { Banknote, MessageCircle, ShieldCheck, Truck } from '@/components/iconos'

/** Las cuatro promesas del negocio. Solo lo que de verdad se cumple hoy. */
export const PROMESAS = [
  { icono: MessageCircle, titulo: 'Pides por WhatsApp', texto: 'Sin cuentas ni formularios. Te atendemos y resolvemos tus dudas.' },
  { icono: Truck, titulo: 'Envío a todo Ecuador', texto: 'A tu casa o a la agencia más cercana de tu ciudad.' },
  { icono: Banknote, titulo: 'Pagas al recibir', texto: 'En efectivo cuando el pedido está en tus manos, o por transferencia.' },
  { icono: ShieldCheck, titulo: 'Compra con respaldo', texto: 'Si llega con fallas o no es lo que pediste, lo resolvemos.' },
] as const

export function Promesas() {
  return (
    <ul className="grid grid-cols-2 gap-3 md:grid-cols-4">
      {PROMESAS.map(({ icono: Icono, titulo, texto }) => (
        <li key={titulo} className="rounded-xl border border-linea bg-white p-4">
          <Icono className="h-6 w-6" aria-hidden="true" />
          <p className="mt-2 text-sm font-bold">{titulo}</p>
          <p className="mt-1 text-xs leading-relaxed text-suave">{texto}</p>
        </li>
      ))}
    </ul>
  )
}

const PASOS = [
  { titulo: 'Elige tu producto', texto: 'Mira el catálogo y toca «Pedir por WhatsApp».' },
  { titulo: 'Confirma por WhatsApp', texto: 'Te decimos el precio final, el costo del envío a tu ciudad y cuándo llega.' },
  { titulo: 'Recíbelo y paga', texto: 'Pagas en efectivo al recibirlo, o por transferencia si prefieres.' },
] as const

export function PasosCompra() {
  return (
    <ol className="grid gap-4 md:grid-cols-3">
      {PASOS.map((paso, i) => (
        <li key={paso.titulo} className="flex gap-4 rounded-xl bg-fondo p-4">
          <span
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-tinta text-sm font-bold text-white"
            aria-hidden="true"
          >
            {i + 1}
          </span>
          <div>
            <p className="font-bold">{paso.titulo}</p>
            <p className="mt-1 text-sm leading-relaxed text-suave">{paso.texto}</p>
          </div>
        </li>
      ))}
    </ol>
  )
}

/** Preguntas frecuentes generales (las de cada producto vienen del panel). */
export const PREGUNTAS = [
  {
    pregunta: '¿Cómo compro?',
    respuesta:
      'Elige tu producto y toca «Pedir por WhatsApp». Te escribimos el precio final y el costo del envío a tu ciudad. Cuando confirmas, preparamos tu pedido y te lo enviamos. No necesitas crear una cuenta.',
  },
  {
    pregunta: '¿Envían a todo el Ecuador?',
    respuesta:
      'Sí. Enviamos a todas las provincias, a tu casa o a la agencia más cercana. Antes de enviar te confirmamos por WhatsApp el costo y el tiempo de entrega para tu ciudad.',
  },
  {
    pregunta: '¿Cómo pago?',
    respuesta:
      'En efectivo cuando recibes el pedido, o por transferencia bancaria. Algunos productos tienen un precio más bajo si pagas por transferencia: lo verás en su ficha. No cobramos con tarjeta.',
  },
  {
    pregunta: '¿Puedo cambiar o devolver un producto?',
    respuesta:
      'Sí. Tienes 3 días desde que lo recibes para devolverlo, sin usar y en su empaque, como establece la ley para compras a distancia. Si llega con fallas o no es lo que pediste, lo cambiamos o te devolvemos tu dinero. Escríbenos por WhatsApp.',
  },
  {
    pregunta: '¿Puedo pedir un producto que no está en la tienda?',
    respuesta: 'Escríbenos por WhatsApp y dinos qué buscas. Si podemos conseguirlo, te avisamos con el precio.',
  },
] as const

export type Pregunta = {
  pregunta: string
  respuesta: string
  /** Enlace opcional al final de la respuesta (a otra página de la tienda). */
  enlace?: { href: string; texto: string }
}

/**
 * La página de Ayuda, por temas. Reutiliza las preguntas de la portada (el
 * mismo texto en los dos lugares) y agrega las de pagos, envíos y seguimiento.
 * Regla: nada de plazos fijos ni envíos gratis que no se cumplan; el costo y
 * el tiempo de entrega se confirman por WhatsApp para cada ciudad.
 */
const [COMO_COMPRO, ENVIAN_A_TODO, COMO_PAGO, CAMBIOS, OTRO_PRODUCTO] = PREGUNTAS

export const TEMAS_DE_AYUDA: readonly { id: string; titulo: string; preguntas: readonly Pregunta[] }[] = [
  {
    id: 'comprar',
    titulo: 'Comprar',
    preguntas: [
      COMO_COMPRO,
      {
        pregunta: '¿Tengo que crear una cuenta?',
        respuesta: 'No. Todo se hace por WhatsApp: no hay usuario, contraseña ni carrito.',
      },
      OTRO_PRODUCTO,
    ],
  },
  {
    id: 'pagos',
    titulo: 'Pagos',
    preguntas: [
      COMO_PAGO,
      {
        pregunta: '¿Puedo pagar con tarjeta?',
        respuesta:
          'No. Solo recibimos efectivo al recibir el pedido o transferencia bancaria. Nunca te vamos a pedir los datos de una tarjeta.',
      },
      {
        pregunta: 'Si pago por transferencia, ¿a qué cuenta deposito?',
        respuesta:
          'Te enviamos los datos de la cuenta por WhatsApp cuando confirmas tu pedido. Transfiere solo a la cuenta que te demos por ese chat y envíanos la foto del comprobante.',
      },
    ],
  },
  {
    id: 'envios',
    titulo: 'Envíos',
    preguntas: [
      ENVIAN_A_TODO,
      {
        pregunta: '¿Cuánto cuesta el envío?',
        respuesta:
          'Depende del producto y de tu ciudad. Algunos productos ya incluyen el envío en su precio: lo verás en su ficha. Si no lo incluye, te decimos el costo exacto por WhatsApp antes de confirmar.',
      },
      {
        pregunta: '¿Cuánto tarda en llegar?',
        respuesta:
          'Depende de tu ciudad y de la transportadora. Te confirmamos el tiempo estimado por WhatsApp antes de enviar tu pedido.',
      },
      {
        pregunta: '¿Y si mi pedido va a una agencia?',
        respuesta:
          'Cuando llegue, te avisamos por WhatsApp. Retíralo con tu cédula y el número de guía. Si no se retira a tiempo, el paquete regresa.',
      },
    ],
  },
  {
    id: 'seguimiento',
    titulo: 'Seguir mi pedido',
    preguntas: [
      {
        pregunta: '¿Cómo sé dónde está mi pedido?',
        respuesta:
          'Pídenos por WhatsApp el enlace de seguimiento de tu pedido. Con él ves en qué paso va, la transportadora y el número de guía, sin tener que preguntar.',
        enlace: { href: '/seguimiento', texto: 'Ir a «Sigue tu pedido»' },
      },
      {
        pregunta: '¿Mi enlace de seguimiento es privado?',
        respuesta:
          'Sí. Solo lo tiene quien lo recibe y no muestra tu dirección, tu teléfono ni tu cédula. No lo publiques en redes. Cuando pasa un tiempo después de la entrega, deja de funcionar.',
      },
      {
        pregunta: 'Mi pedido tiene una novedad, ¿qué hago?',
        respuesta:
          'Escríbenos por WhatsApp. Revisamos con la transportadora qué pasó y coordinamos contigo una nueva entrega.',
      },
    ],
  },
  {
    id: 'cambios',
    titulo: 'Cambios y devoluciones',
    preguntas: [{ ...CAMBIOS, enlace: { href: '/devoluciones', texto: 'Ver cómo funcionan los cambios y devoluciones' } }],
  },
]

/** Lista de preguntas desplegables. Usa <details>, que funciona sin JavaScript. */
export function Preguntas({ preguntas }: { preguntas: readonly Pregunta[] }) {
  return (
    <div className="divide-y divide-linea rounded-xl border border-linea bg-white">
      {preguntas.map(({ pregunta, respuesta, enlace }) => (
        <details key={pregunta} className="group px-4">
          <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-3 py-3 font-medium [&::-webkit-details-marker]:hidden">
            {pregunta}
            <span
              aria-hidden="true"
              className="text-xl leading-none text-suave transition-transform group-open:rotate-45"
            >
              +
            </span>
          </summary>
          <p className="texto-del-panel pb-4 text-sm leading-relaxed text-suave">
            {respuesta}
            {enlace ? (
              <>
                {' '}
                <Link href={enlace.href} className="font-medium text-tinta underline underline-offset-2">
                  {enlace.texto}
                </Link>
              </>
            ) : null}
          </p>
        </details>
      ))}
    </div>
  )
}
