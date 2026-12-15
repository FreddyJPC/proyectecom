import type { Metadata } from 'next'
import Link from 'next/link'
import { notFound } from 'next/navigation'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { Banknote, MapPin, Package, Truck } from '@/components/iconos'
import { Migas } from '@/components/migas'
import { dinero, fechaCorta, fechaYHora } from '@/lib/formato'
import { MENSAJE_ESTADO_PEDIDO } from '@/lib/negocio'
import { ErrorDeApi, leerSeguimiento } from '@/lib/publico'
import type { AvisoDePedido, EnvioDeSeguimiento, PasoDeSeguimiento, Seguimiento } from '@/lib/tipos'

// Datos de un cliente: se arman en cada visita y nunca se guardan en la caché de la tienda ni de Vercel.
export const dynamic = 'force-dynamic'

// El enlace es privado: los buscadores no lo indexan (también lo dice la cabecera X-Robots-Tag en next.config.ts).
export const metadata: Metadata = {
  title: 'Tu pedido',
  robots: { index: false, follow: false },
}

const ESTILO_AVISO: Record<AvisoDePedido, string> = {
  novedad: 'border-orange-200 bg-orange-50 text-orange-900',
  reprogramado: 'border-orange-200 bg-orange-50 text-orange-900',
  devuelto: 'border-red-200 bg-red-50 text-red-900',
  cancelado: 'border-red-200 bg-red-50 text-red-900',
}

const METODO: Record<string, string> = {
  contraentrega: 'Efectivo al recibir',
  transferencia: 'Transferencia bancaria',
}

function Pasos({ pasos, aviso }: { pasos: PasoDeSeguimiento[]; aviso: AvisoDePedido | null }) {
  const actual = pasos.findLastIndex((p) => p.hecho)
  return (
    <ol aria-label="Pasos de tu pedido" className="relative space-y-5">
      {pasos.map((paso, i) => {
        const esActual = i === actual
        return (
          <li key={paso.clave} className="relative flex gap-3" aria-current={esActual ? 'step' : undefined}>
            {i < pasos.length - 1 && (
              <span
                aria-hidden="true"
                className={`absolute top-7 bottom-[-1.25rem] left-[0.6875rem] w-0.5 ${paso.hecho && pasos[i + 1]?.hecho ? 'bg-whatsapp' : 'bg-linea'}`}
              />
            )}
            <span
              aria-hidden="true"
              className={`relative z-10 mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                paso.hecho
                  ? esActual && aviso
                    ? 'bg-oferta text-white'
                    : 'bg-whatsapp text-white'
                  : 'border-2 border-linea bg-white text-suave'
              }`}
            >
              {paso.hecho ? '✓' : i + 1}
            </span>
            <div className="min-w-0">
              <p className={`font-medium ${paso.hecho ? '' : 'text-suave'}`}>
                {paso.titulo}
                <span className="sr-only">{paso.hecho ? ' (listo)' : ' (pendiente)'}</span>
              </p>
              {paso.fecha && <p className="text-sm text-suave">{fechaYHora(paso.fecha)}</p>}
            </div>
          </li>
        )
      })}
    </ol>
  )
}

function Envio({ envio, varios }: { envio: EnvioDeSeguimiento; varios: boolean }) {
  return (
    <li className="rounded-xl border border-linea bg-white p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="font-bold">{varios ? `Paquete ${envio.numero}` : 'Tu paquete'}</p>
        <p className={`text-sm font-medium ${envio.aviso ? 'text-oferta' : 'text-whatsapp'}`}>{envio.titulo}</p>
      </div>
      {envio.guia ? (
        <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
          <div>
            <dt className="text-suave">Transportadora</dt>
            <dd className="font-medium">{envio.transportadora ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-suave">Número de guía</dt>
            <dd className="font-medium tabular-nums select-all">{envio.guia}</dd>
          </div>
        </dl>
      ) : (
        <p className="mt-2 text-sm text-suave">La guía aparece aquí cuando el paquete sale hacia tu ciudad.</p>
      )}
      {envio.urlRastreo && (
        <a
          href={envio.urlRastreo}
          target="_blank"
          rel="noopener noreferrer"
          referrerPolicy="no-referrer"
          className="mt-3 inline-flex min-h-11 items-center gap-2 rounded-full border border-tinta px-4 text-sm font-bold hover:bg-fondo"
        >
          <Truck className="h-4 w-4" aria-hidden="true" />
          Ver en {envio.transportadora ?? 'la transportadora'}
          <span className="sr-only"> (se abre en otra página)</span>
        </a>
      )}
      {envio.actualizadoEn && <p className="mt-3 text-xs text-suave">Último movimiento: {fechaYHora(envio.actualizadoEn)}</p>}
    </li>
  )
}

function NoSePudoCargar() {
  return (
    <div className="mx-auto max-w-xl px-4 py-16 text-center">
      <h1 className="text-2xl font-bold tracking-tight">No pudimos cargar tu pedido ahora</h1>
      <p className="mt-3 text-suave">Intenta de nuevo en un minuto. Si sigue sin cargar, escríbenos y te contamos en qué va.</p>
      <div className="mt-6 flex flex-col items-center justify-center gap-3 sm:flex-row">
        <BotonWhatsapp mensaje={MENSAJE_ESTADO_PEDIDO}>Preguntar por WhatsApp</BotonWhatsapp>
      </div>
    </div>
  )
}

export default async function TuPedido({ params }: PageProps<'/seguimiento/[codigo]'>) {
  const { codigo } = await params
  let pedido: Seguimiento | null
  try {
    pedido = await leerSeguimiento(codigo)
  } catch (error) {
    if (error instanceof ErrorDeApi || error instanceof TypeError) return <NoSePudoCargar />
    throw error
  }
  if (!pedido) notFound()

  const varios = pedido.envios.length > 1
  const destino = [pedido.canton, pedido.provincia].filter(Boolean).join(', ')

  return (
    <div className="mx-auto max-w-xl px-4 py-6 md:px-6 md:py-10">
      <Migas migas={[{ nombre: 'Inicio', href: '/' }, { nombre: 'Sigue tu pedido', href: '/seguimiento' }, { nombre: 'Tu pedido' }]} />

      <header className="mt-4">
        {pedido.nombre && <p className="text-sm font-medium text-suave">Hola, {pedido.nombre}</p>}
        <h1 className="mt-1 text-3xl font-bold tracking-tight">{pedido.titulo}</h1>
        {!pedido.aviso && <p className="mt-2 leading-relaxed text-suave">{pedido.detalle}</p>}
      </header>

      {pedido.aviso && (
        <div className={`mt-4 rounded-xl border p-4 ${ESTILO_AVISO[pedido.aviso]}`}>
          <p className="leading-relaxed">{pedido.detalle}</p>
          <BotonWhatsapp mensaje={MENSAJE_ESTADO_PEDIDO} className="mt-3 w-full sm:w-auto">
            Escribir por WhatsApp
          </BotonWhatsapp>
        </div>
      )}

      {pedido.pagarAlRecibir && (
        <div className="mt-5 flex gap-3 rounded-xl bg-fondo p-4">
          <Banknote className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
          <p className="text-sm leading-relaxed">
            Ten listos <strong className="tabular-nums">{dinero(pedido.pagarAlRecibir)}</strong> en efectivo para pagar al
            recibir.{varios ? ' Llega en varios paquetes: pagas cada uno cuando lo recibes.' : ''}
          </p>
        </div>
      )}

      <section aria-labelledby="titulo-pasos" className="mt-8">
        <h2 id="titulo-pasos" className="sr-only">
          En qué paso va
        </h2>
        <Pasos pasos={pedido.pasos} aviso={pedido.aviso} />
      </section>

      {pedido.envios.length > 0 && (
        <section aria-labelledby="titulo-envios" className="mt-10">
          <h2 id="titulo-envios" className="text-xl font-bold tracking-tight">
            {varios ? `Tu compra llega en ${pedido.envios.length} paquetes` : 'Envío'}
          </h2>
          <ul className="mt-4 space-y-3">
            {pedido.envios.map((envio) => (
              <Envio key={envio.numero} envio={envio} varios={varios} />
            ))}
          </ul>
        </section>
      )}

      <section aria-labelledby="titulo-resumen" className="mt-10">
        <h2 id="titulo-resumen" className="text-xl font-bold tracking-tight">
          Tu compra
        </h2>
        <div className="mt-4 rounded-xl border border-linea bg-white p-4">
          {pedido.productos.length > 0 && (
            <ul className="divide-y divide-linea">
              {pedido.productos.map((producto, i) => (
                <li key={`${producto.nombre}-${i}`} className="flex items-start gap-3 py-2.5 first:pt-0">
                  <Package className="mt-0.5 h-4 w-4 shrink-0 text-suave" aria-hidden="true" />
                  <p className="text-sm">
                    {producto.cantidad ? <span className="font-bold tabular-nums">{producto.cantidad} × </span> : null}
                    {producto.nombre}
                    {producto.variante ? <span className="text-suave"> · {producto.variante}</span> : null}
                  </p>
                </li>
              ))}
            </ul>
          )}
          <dl className="mt-3 grid grid-cols-2 gap-3 border-t border-linea pt-3 text-sm">
            {pedido.total && (
              <div>
                <dt className="text-suave">Total</dt>
                <dd className="font-bold tabular-nums">{dinero(pedido.total)}</dd>
              </div>
            )}
            {pedido.metodoPago && (
              <div>
                <dt className="text-suave">Pago</dt>
                <dd className="font-medium">{METODO[pedido.metodoPago]}</dd>
              </div>
            )}
            {pedido.fechaCompra && (
              <div>
                <dt className="text-suave">Fecha de compra</dt>
                <dd className="font-medium">{fechaCorta(pedido.fechaCompra)}</dd>
              </div>
            )}
            {destino && (
              <div>
                <dt className="text-suave">Entrega en</dt>
                <dd className="flex items-center gap-1 font-medium">
                  <MapPin className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  {destino}
                </dd>
              </div>
            )}
          </dl>
        </div>
      </section>

      <section aria-labelledby="titulo-ayuda-pedido" className="mt-10 rounded-2xl bg-fondo p-4 md:p-5">
        <h2 id="titulo-ayuda-pedido" className="text-lg font-bold">
          ¿Algo no cuadra?
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-suave">
          Escríbenos por WhatsApp y lo revisamos. Si quieres devolver o cambiar algo, mira{' '}
          <Link href="/devoluciones" className="font-medium text-tinta underline underline-offset-2">
            cómo funcionan los cambios y devoluciones
          </Link>
          .
        </p>
        <BotonWhatsapp mensaje={MENSAJE_ESTADO_PEDIDO} variante="borde" className="mt-4 w-full text-tinta sm:w-auto">
          Escribir por WhatsApp
        </BotonWhatsapp>
      </section>

      <p className="mt-6 text-xs leading-relaxed text-suave">
        Este enlace es privado: no lo compartas en redes. No muestra tu dirección, tu teléfono ni tu cédula.
      </p>
    </div>
  )
}
