import Link from 'next/link'
import { Clock } from '@/components/iconos'

import { BotonWhatsapp } from './boton-whatsapp'
import { CuentaRegresiva } from './cuenta-regresiva'
import { Foto } from './foto'
import { dinero, fechaCorta } from '@/lib/formato'
import { mensajeDeOferta } from '@/lib/negocio'
import type { Oferta } from '@/lib/tipos'

/** Una oferta: qué incluye, su precio, hasta cuándo dura y el botón para pedirla. */
export function TarjetaOferta({
  oferta,
  nivel = 3,
  prioridad = false,
}: {
  oferta: Oferta
  nivel?: 2 | 3
  /** La primera oferta visible carga sus fotos antes que el resto. */
  prioridad?: boolean
}) {
  const Titulo = nivel === 2 ? 'h2' : 'h3'
  const primero = oferta.productos[0]
  return (
    <article className="flex flex-col overflow-hidden rounded-2xl border border-linea bg-white">
      {/* Una foto ancha si es un solo producto; si no, una columna por producto (hasta 3). */}
      <div className={`grid gap-px bg-linea ${oferta.productos.length === 2 ? 'grid-cols-2' : 'grid-cols-3'}`}>
        {oferta.productos.slice(0, 3).map((producto, i) => (
          <div
            key={`${producto.slug}-${i}`}
            className={`relative bg-fondo ${oferta.productos.length === 1 ? 'col-span-3 aspect-[2/1]' : 'aspect-square'}`}
          >
            <Foto
              url={producto.imagenUrl}
              alt={producto.nombre}
              sizes={oferta.productos.length === 1 ? '(min-width: 768px) 400px, 100vw' : '(min-width: 768px) 200px, 50vw'}
              prioridad={prioridad}
            />
          </div>
        ))}
      </div>
      <div className="flex flex-1 flex-col p-4">
        {oferta.hasta && (
          <p className="mb-2 inline-flex items-center gap-1.5 self-start rounded-full bg-orange-50 px-2.5 py-1 text-xs font-bold text-oferta">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            <CuentaRegresiva hasta={oferta.hasta} textoInicial={`Hasta el ${fechaCorta(oferta.hasta)}`} />
          </p>
        )}
        <Titulo className="text-lg font-bold leading-snug">{oferta.nombre}</Titulo>
        {oferta.descripcion && <p className="texto-del-panel mt-1 text-sm text-suave">{oferta.descripcion}</p>}
        <ul className="mt-3 space-y-1 text-sm">
          {oferta.productos.map((producto, i) => (
            <li key={`${producto.slug}-${i}`}>
              <span className="font-medium">{producto.cantidad} ×</span>{' '}
              <Link href={`/p/${producto.slug}`} className="underline decoration-neutral-300 underline-offset-2 hover:decoration-current">
                {producto.nombre}
              </Link>
              {producto.variante && <span className="text-suave"> ({producto.variante})</span>}
            </li>
          ))}
        </ul>
        <div className="mt-4 flex flex-wrap items-baseline gap-x-2">
          <p className="text-2xl font-bold">{dinero(oferta.precio)}</p>
          <p className="text-sm text-suave">pagas al recibir</p>
        </div>
        {oferta.precioTransferencia && (
          <p className="text-sm text-suave">
            <span className="font-bold text-tinta">{dinero(oferta.precioTransferencia)}</span> por transferencia
          </p>
        )}
        <p className="mt-1 text-sm font-medium text-whatsapp">
          {oferta.envioIncluido ? 'Envío incluido' : 'Envío aparte: te lo confirmamos por WhatsApp'}
        </p>
        {primero && (
          <BotonWhatsapp mensaje={mensajeDeOferta(oferta.nombre, primero.slug)} className="mt-4 w-full">
            Pedir esta oferta
          </BotonWhatsapp>
        )}
      </div>
    </article>
  )
}
