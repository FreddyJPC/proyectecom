import type { Metadata } from 'next'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { Package } from '@/components/iconos'
import { Preguntas, TEMAS_DE_AYUDA } from '@/components/informacion'
import { Migas } from '@/components/migas'
import { MENSAJE_ESTADO_PEDIDO } from '@/lib/negocio'

export const metadata: Metadata = {
  title: 'Sigue tu pedido',
  description: 'Mira en qué paso va tu pedido de AzoShop, la transportadora y el número de guía con tu enlace de seguimiento.',
  alternates: { canonical: '/seguimiento' },
}

const PREGUNTAS_DE_SEGUIMIENTO = TEMAS_DE_AYUDA.find((t) => t.id === 'seguimiento')?.preguntas ?? []

/**
 * «Sigue tu pedido». El cliente pega su enlace o su código y va a
 * /seguimiento/<código>. El formulario funciona sin JavaScript: lo recibe
 * /seguimiento/buscar, que saca el código y redirige. Si no es válido vuelve
 * aquí con #codigo-no-valido y el aviso se muestra solo con CSS (:target).
 */
export default function SigueTuPedido() {
  return (
    <div className="mx-auto max-w-xl px-4 py-6 md:px-6 md:py-10">
      <Migas migas={[{ nombre: 'Inicio', href: '/' }, { nombre: 'Sigue tu pedido' }]} />
      <h1 className="mt-3 text-3xl font-bold tracking-tight md:text-4xl">Sigue tu pedido</h1>
      <p className="mt-3 leading-relaxed text-suave">
        Con el enlace de seguimiento de tu pedido ves en qué paso va, la transportadora y el número de guía, sin tener
        que preguntar.
      </p>

      <form action="/seguimiento/buscar" method="get" className="mt-6 rounded-2xl border border-linea bg-white p-4 md:p-5">
        <label htmlFor="codigo" className="block font-bold">
          Pega tu enlace o tu código de seguimiento
        </label>
        <p id="ayuda-codigo" className="mt-1 text-sm text-suave">
          Es el enlace que te enviamos por WhatsApp. También sirve el código del final del enlace.
        </p>
        <p
          id="codigo-no-valido"
          className="mt-3 hidden rounded-lg bg-red-50 p-3 text-sm font-medium text-red-800 target:block"
        >
          Ese enlace o código no es válido. Revisa que lo hayas copiado completo.
        </p>
        <input
          id="codigo"
          name="codigo"
          type="text"
          required
          maxLength={200}
          autoComplete="off"
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          aria-describedby="ayuda-codigo"
          placeholder="azoshopec.com/seguimiento/…"
          className="mt-3 block min-h-12 w-full rounded-xl border border-neutral-300 bg-white px-4 text-base outline-none focus:border-tinta focus:ring-2 focus:ring-tinta/20"
        />
        <button
          type="submit"
          className="mt-3 inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-full bg-tinta px-6 font-bold text-white hover:bg-neutral-800"
        >
          <Package className="h-5 w-5" aria-hidden="true" />
          Ver mi pedido
        </button>
      </form>

      <section aria-labelledby="titulo-sin-enlace" className="mt-8 rounded-2xl bg-fondo p-4 md:p-5">
        <h2 id="titulo-sin-enlace" className="text-lg font-bold">
          ¿No tienes el enlace?
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-suave">
          Escríbenos por WhatsApp desde el número con el que hiciste tu pedido y te lo enviamos.
        </p>
        <BotonWhatsapp mensaje={MENSAJE_ESTADO_PEDIDO} className="mt-4 w-full sm:w-auto">
          Pedir mi enlace por WhatsApp
        </BotonWhatsapp>
      </section>

      {PREGUNTAS_DE_SEGUIMIENTO.length > 0 && (
        <section aria-labelledby="titulo-preguntas-seguimiento" className="mt-10">
          <h2 id="titulo-preguntas-seguimiento" className="text-xl font-bold tracking-tight">
            Preguntas sobre el seguimiento
          </h2>
          <div className="mt-4">
            <Preguntas preguntas={PREGUNTAS_DE_SEGUIMIENTO.filter((p) => p.enlace?.href !== '/seguimiento')} />
          </div>
        </section>
      )}
    </div>
  )
}
