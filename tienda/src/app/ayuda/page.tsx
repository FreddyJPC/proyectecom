import type { Metadata } from 'next'
import Link from 'next/link'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { PasosCompra, Preguntas, TEMAS_DE_AYUDA } from '@/components/informacion'
import { Migas } from '@/components/migas'
import { MENSAJE_GENERAL, NEGOCIO } from '@/lib/negocio'

export const metadata: Metadata = {
  title: 'Ayuda',
  description:
    'Cómo comprar en AzoShop, cómo pagar (efectivo al recibir o transferencia), envíos a todo Ecuador, seguimiento de tu pedido y devoluciones.',
  alternates: { canonical: '/ayuda' },
}

/** Ayuda: cómo comprar y las preguntas frecuentes por tema, con un índice para saltar a cada tema. */
export default function Ayuda() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-6 md:px-6 md:py-10">
      <Migas migas={[{ nombre: 'Inicio', href: '/' }, { nombre: 'Ayuda' }]} />
      <h1 className="mt-3 text-3xl font-bold tracking-tight md:text-4xl">Ayuda</h1>
      <p className="mt-3 leading-relaxed text-suave">
        Todo lo que necesitas para comprar en {NEGOCIO.marca}. Si no encuentras tu respuesta, escríbenos por WhatsApp.
      </p>

      <nav aria-label="Temas de ayuda" className="mt-6">
        <ul className="flex flex-wrap gap-2">
          {TEMAS_DE_AYUDA.map((tema) => (
            <li key={tema.id}>
              <a
                href={`#${tema.id}`}
                className="inline-flex min-h-11 items-center rounded-full border border-linea bg-white px-4 text-sm font-medium hover:border-tinta"
              >
                {tema.titulo}
              </a>
            </li>
          ))}
        </ul>
      </nav>

      <section aria-labelledby="titulo-como-comprar" className="mt-10">
        <h2 id="titulo-como-comprar" className="text-2xl font-bold tracking-tight">
          Cómo comprar
        </h2>
        <div className="mt-4">
          <PasosCompra />
        </div>
      </section>

      {TEMAS_DE_AYUDA.map((tema) => (
        <section key={tema.id} id={tema.id} aria-labelledby={`titulo-${tema.id}`} className="mt-10 scroll-mt-20">
          <h2 id={`titulo-${tema.id}`} className="text-2xl font-bold tracking-tight">
            {tema.titulo}
          </h2>
          <div className="mt-4">
            <Preguntas preguntas={tema.preguntas} />
          </div>
        </section>
      ))}

      <section aria-labelledby="titulo-contacto" className="mt-12 rounded-2xl bg-tinta p-6 text-white">
        <h2 id="titulo-contacto" className="text-xl font-bold">
          ¿Tienes otra duda?
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-neutral-300">
          Escríbenos por WhatsApp o a{' '}
          <a href={`mailto:${NEGOCIO.correo}`} className="font-medium text-white underline underline-offset-2">
            {NEGOCIO.correo}
          </a>
          . Para tu pedido ya hecho, mira{' '}
          <Link href="/seguimiento" className="font-medium text-white underline underline-offset-2">
            Sigue tu pedido
          </Link>
          .
        </p>
        <BotonWhatsapp mensaje={MENSAJE_GENERAL} className="mt-4 w-full sm:w-auto">
          Escribir por WhatsApp
        </BotonWhatsapp>
      </section>
    </div>
  )
}
