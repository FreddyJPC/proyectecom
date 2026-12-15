import Link from 'next/link'

import { Foto } from './foto'
import { dinero, textoPorCantidad } from '@/lib/formato'
import type { Tarjeta } from '@/lib/tipos'

/** Tarjeta de un producto en las grillas (catálogo, destacados, relacionados). */
export function TarjetaProducto({ producto, prioridad = false }: { producto: Tarjeta; prioridad?: boolean }) {
  const escala = producto.porCantidad[0]
  return (
    <article className="group relative flex flex-col">
      <div className="relative aspect-square overflow-hidden rounded-xl bg-fondo">
        <Foto
          url={producto.imagenUrl}
          alt={producto.nombre}
          sizes="(min-width: 1024px) 270px, (min-width: 768px) 33vw, 50vw"
          prioridad={prioridad}
          className="transition-transform duration-300 group-hover:scale-[1.03]"
        />
        {producto.agotado ? (
          <span className="absolute left-2 top-2 rounded-full bg-tinta px-2.5 py-1 text-xs font-bold text-white">
            Agotado
          </span>
        ) : escala ? (
          <span className="absolute left-2 top-2 rounded-full bg-oferta px-2.5 py-1 text-xs font-bold text-white">
            {textoPorCantidad(escala.cantidad, escala.precioTotal)}
          </span>
        ) : null}
      </div>
      <div className="mt-2.5 flex flex-1 flex-col">
        {producto.categoria && <p className="text-xs text-suave">{producto.categoria.nombre}</p>}
        <h3 className="mt-0.5 line-clamp-2 text-[15px] font-medium leading-snug">
          <Link href={`/p/${producto.slug}`} className="after:absolute after:inset-0 after:content-['']">
            {producto.nombre}
          </Link>
        </h3>
        <p className="mt-1.5 text-base font-bold">{dinero(producto.precio)}</p>
        {producto.precioTransferencia && (
          <p className="text-xs text-suave">{dinero(producto.precioTransferencia)} por transferencia</p>
        )}
        {producto.envioIncluido && <p className="mt-1 text-xs font-medium text-whatsapp">Envío incluido</p>}
      </div>
    </article>
  )
}

/** Grilla de tarjetas: 2 columnas en celular, 3 en tableta y 4 en computadora. */
export function GrillaProductos({ productos, prioridad = 0 }: { productos: Tarjeta[]; prioridad?: number }) {
  return (
    <ul className="grid grid-cols-2 gap-x-3 gap-y-7 md:grid-cols-3 md:gap-x-5 lg:grid-cols-4">
      {productos.map((producto, i) => (
        <li key={producto.slug}>
          <TarjetaProducto producto={producto} prioridad={i < prioridad} />
        </li>
      ))}
    </ul>
  )
}
