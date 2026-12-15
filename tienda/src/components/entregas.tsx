import { Clock, MapPin, Store, Truck } from '@/components/iconos'

import { dinero } from '@/lib/formato'
import type { Entrega } from '@/lib/tipos'

/** «Provincias de Azuay y Cañar, Azogues» o «Todo el país». */
function donde(entrega: Entrega): string {
  const partes = [...entrega.provincias, ...entrega.cantones]
  if (partes.length === 0) return entrega.restoDelPais ? 'Todo el país' : ''
  return entrega.restoDelPais ? `${partes.join(', ')} y el resto del país` : partes.join(', ')
}

/**
 * «¿Cuánto cuesta el envío y cuándo llega?». Muestra solo datos reales del
 * panel; si el producto no tiene opciones cargadas, se dice que se confirma
 * por WhatsApp (nunca se inventa un plazo).
 */
export function Entregas({
  envioIncluido,
  tiempoEntrega,
  entregas,
  envioGratisDesdeUnidades,
  envioGratisDesdeMonto,
}: {
  envioIncluido: boolean
  tiempoEntrega: string | null
  entregas: Entrega[]
  envioGratisDesdeUnidades: number | null
  envioGratisDesdeMonto: string | null
}) {
  return (
    <div className="space-y-3 text-sm">
      {envioIncluido ? (
        <p className="flex gap-3">
          <Truck className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
          <span>
            <span className="font-bold">El envío ya está incluido en el precio.</span> Te lo llevamos a tu ciudad sin costo extra.
          </span>
        </p>
      ) : entregas.length > 0 ? (
        <ul className="divide-y divide-linea rounded-xl border border-linea">
          {entregas.map((entrega, i) => {
            const Icono = entrega.tipo === 'retiro' ? Store : Truck
            const lugar = donde(entrega)
            return (
              <li key={`${entrega.nombre}-${i}`} className="flex gap-3 p-3">
                <Icono className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
                <div className="min-w-0 flex-1">
                  <p className="flex flex-wrap justify-between gap-x-3 font-bold">
                    <span>{entrega.nombre}</span>
                    <span>{Number.parseFloat(entrega.precio) > 0 ? dinero(entrega.precio) : 'Sin costo'}</span>
                  </p>
                  {lugar && (
                    <p className="mt-0.5 flex items-start gap-1 text-suave">
                      <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                      {lugar}
                    </p>
                  )}
                  {entrega.tiempoEntrega && (
                    <p className="mt-0.5 flex items-start gap-1 text-suave">
                      <Clock className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                      {entrega.tiempoEntrega}
                    </p>
                  )}
                </div>
              </li>
            )
          })}
        </ul>
      ) : (
        <p className="flex gap-3">
          <Truck className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
          <span>Enviamos a todo Ecuador. Te confirmamos el costo y el tiempo de entrega a tu ciudad por WhatsApp, antes de enviarlo.</span>
        </p>
      )}
      {tiempoEntrega && (
        <p className="flex gap-3">
          <Clock className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
          <span>
            <span className="font-bold">Tiempo de entrega:</span> {tiempoEntrega}
          </span>
        </p>
      )}
      {!envioIncluido && (envioGratisDesdeUnidades || envioGratisDesdeMonto) && (
        <p className="rounded-lg bg-green-50 p-3 font-medium text-whatsapp-oscuro">
          Envío gratis
          {envioGratisDesdeUnidades ? ` llevando ${envioGratisDesdeUnidades} unidades o más` : ''}
          {envioGratisDesdeUnidades && envioGratisDesdeMonto ? ', o' : ''}
          {envioGratisDesdeMonto ? ` en compras desde ${dinero(envioGratisDesdeMonto)}` : ''}.
        </p>
      )}
    </div>
  )
}
