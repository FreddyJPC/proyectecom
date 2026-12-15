import type { Metadata } from 'next'
import Link from 'next/link'

import { Migas } from '@/components/migas'
import { TarjetaOferta } from '@/components/tarjeta-oferta'
import { leerOfertas } from '@/lib/publico'

export const revalidate = 300

export const metadata: Metadata = {
  title: 'Ofertas',
  description: 'Ofertas de AzoShop por tiempo limitado. Pide por WhatsApp con envío a todo Ecuador y paga al recibir.',
  alternates: { canonical: '/ofertas' },
}

export default async function Ofertas() {
  const ofertas = await leerOfertas()
  return (
    <div className="mx-auto max-w-6xl px-4 py-6 md:px-6 md:py-8">
      <Migas migas={[{ nombre: 'Inicio', href: '/' }, { nombre: 'Ofertas' }]} />
      <h1 className="mt-3 text-3xl font-bold tracking-tight">Ofertas</h1>
      <p className="mt-2 max-w-xl text-suave">
        Precios especiales por tiempo limitado o hasta agotar el cupo. El precio se respeta al pedir por WhatsApp
        mientras la oferta esté vigente.
      </p>

      {ofertas.length > 0 ? (
        <ul className="mt-6 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {ofertas.map((oferta, i) => (
            <li key={oferta.id} className="flex">
              <TarjetaOferta oferta={oferta} nivel={2} prioridad={i === 0} />
            </li>
          ))}
        </ul>
      ) : (
        <div className="mt-6 rounded-2xl bg-fondo p-6 text-center">
          <p className="text-lg font-bold">Por ahora no hay ofertas activas</p>
          <p className="mx-auto mt-2 max-w-md text-sm text-suave">
            Vuelve pronto o mira todo el catálogo: varios productos tienen mejor precio llevando más unidades o pagando
            por transferencia.
          </p>
          <Link href="/tienda" className="mt-4 inline-flex min-h-12 items-center rounded-full bg-tinta px-6 font-bold text-white">
            Ver productos
          </Link>
        </div>
      )}
    </div>
  )
}
