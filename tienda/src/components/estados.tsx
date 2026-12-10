import { BotonWhatsapp } from './boton-whatsapp'
import { MENSAJE_GENERAL } from '@/lib/negocio'

/** Mientras no haya productos publicados en la web. */
export function CatalogoEnPreparacion() {
  return (
    <div className="rounded-2xl border border-dashed border-neutral-300 bg-fondo p-6 text-center">
      <p className="text-lg font-bold">Estamos subiendo nuestros productos</p>
      <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-suave">
        Muy pronto los verás aquí. Mientras tanto, escríbenos por WhatsApp y te ayudamos a encontrar lo que buscas.
      </p>
      <BotonWhatsapp mensaje={MENSAJE_GENERAL} className="mt-4">
        Escríbenos por WhatsApp
      </BotonWhatsapp>
    </div>
  )
}
