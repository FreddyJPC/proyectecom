import Link from 'next/link'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { MENSAJE_GENERAL } from '@/lib/negocio'

export default function NoEncontrado() {
  return (
    <div className="mx-auto max-w-xl px-4 py-16 text-center">
      <p className="text-sm font-bold uppercase tracking-wide text-suave">Página no encontrada</p>
      <h1 className="mt-2 text-3xl font-bold tracking-tight">Esto ya no está disponible</h1>
      <p className="mt-3 text-suave">
        Puede que el producto ya no esté a la venta o que el enlace tenga un error. Mira el catálogo o escríbenos y te
        ayudamos a encontrarlo.
      </p>
      <div className="mt-6 flex flex-col items-center justify-center gap-3 sm:flex-row">
        <Link href="/tienda" className="inline-flex min-h-12 items-center rounded-full bg-tinta px-6 font-bold text-white">
          Ver productos
        </Link>
        <BotonWhatsapp mensaje={MENSAJE_GENERAL} variante="borde">
          Escríbenos
        </BotonWhatsapp>
      </div>
    </div>
  )
}
