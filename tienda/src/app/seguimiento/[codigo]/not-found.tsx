import Link from 'next/link'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { MENSAJE_ESTADO_PEDIDO } from '@/lib/negocio'

/** Enlace de seguimiento que no existe, mal copiado o vencido: se responde igual en los tres casos. */
export default function PedidoNoEncontrado() {
  return (
    <div className="mx-auto max-w-xl px-4 py-16 text-center">
      <p className="text-sm font-bold uppercase tracking-wide text-suave">Sigue tu pedido</p>
      <h1 className="mt-2 text-3xl font-bold tracking-tight">No encontramos ese pedido</h1>
      <p className="mt-3 text-suave">
        Puede que el enlace esté incompleto o que ya haya vencido (deja de funcionar un tiempo después de la entrega).
        Escríbenos y te contamos en qué va tu pedido.
      </p>
      <div className="mt-6 flex flex-col items-center justify-center gap-3 sm:flex-row">
        <BotonWhatsapp mensaje={MENSAJE_ESTADO_PEDIDO}>Preguntar por WhatsApp</BotonWhatsapp>
        <Link
          href="/seguimiento"
          className="inline-flex min-h-12 items-center rounded-full border border-tinta px-6 font-bold hover:bg-fondo"
        >
          Probar con otro enlace
        </Link>
      </div>
    </div>
  )
}
