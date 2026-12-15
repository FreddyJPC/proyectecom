'use client'

import { useEffect } from 'react'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { MENSAJE_GENERAL } from '@/lib/negocio'

/** Si la API no responde (caída o demasiadas visitas a la vez), se ofrece reintentar o escribir por WhatsApp. */
export default function ErrorDeLaTienda({ error, retry }: { error: Error & { digest?: string }; retry: () => void }) {
  useEffect(() => {
    console.error(error)
  }, [error])

  return (
    <div className="mx-auto max-w-xl px-4 py-16 text-center">
      <h1 className="text-3xl font-bold tracking-tight">No pudimos cargar la tienda</h1>
      <p className="mt-3 text-suave">Puede ser tu conexión o un problema nuestro. Intenta otra vez en unos segundos.</p>
      <div className="mt-6 flex flex-col items-center justify-center gap-3 sm:flex-row">
        <button
          type="button"
          onClick={() => retry()}
          className="inline-flex min-h-12 items-center rounded-full bg-tinta px-6 font-bold text-white"
        >
          Intentar de nuevo
        </button>
        <BotonWhatsapp mensaje={MENSAJE_GENERAL} variante="borde">
          Escríbenos
        </BotonWhatsapp>
      </div>
    </div>
  )
}
