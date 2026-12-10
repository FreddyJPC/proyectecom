import { Foto } from './foto'
import type { Imagen } from '@/lib/tipos'

/**
 * Fotos y videos del producto, sin JavaScript:
 * - Celular: se deslizan de lado, una por pantalla (con «1 de 4» encima).
 * - Computadora: la primera grande y el resto en cuadrícula debajo.
 * Los videos no se descargan hasta que el cliente toca «play».
 */
export function Galeria({ nombre, imagenes, agotado }: { nombre: string; imagenes: Imagen[]; agotado: boolean }) {
  const fotos = imagenes.filter((i) => i.tipo !== 'video')
  const videos = imagenes.filter((i) => i.tipo === 'video')
  const elementos = [...fotos, ...videos]

  if (elementos.length === 0) {
    return (
      <div className="relative aspect-square overflow-hidden rounded-2xl">
        <Foto url={null} alt={nombre} sizes="100vw" />
      </div>
    )
  }

  return (
    <div className="relative">
      {/* tabIndex: se puede recorrer con el teclado (flechas) además de deslizar con el dedo. */}
      <ul
        tabIndex={0}
        className="sin-barra -mx-4 flex snap-x snap-mandatory overflow-x-auto outline-offset-2 md:mx-0 md:grid md:grid-cols-2 md:gap-3 md:overflow-visible"
        aria-label={`Fotos de ${nombre}`}
      >
        {elementos.map((elemento, i) => (
          <li
            key={elemento.url}
            className={`relative aspect-square w-full shrink-0 snap-center overflow-hidden bg-fondo md:rounded-2xl ${
              i === 0 ? 'md:col-span-2' : ''
            }`}
          >
            {elemento.tipo === 'video' ? (
              <video
                src={elemento.url}
                controls
                playsInline
                preload="none"
                poster={fotos[0]?.url}
                className="h-full w-full object-cover"
                aria-label={`Video de ${nombre}`}
              />
            ) : (
              <Foto
                url={elemento.url}
                alt={i === 0 ? nombre : `${nombre}, foto ${i + 1}`}
                sizes="(min-width: 1024px) 580px, (min-width: 768px) 50vw, 100vw"
                prioridad={i === 0}
              />
            )}
            {elementos.length > 1 && (
              <span
                className="absolute right-3 top-3 rounded-full bg-black/70 px-2 py-0.5 text-xs font-medium text-white md:hidden"
                aria-hidden="true"
              >
                {i + 1} de {elementos.length}
              </span>
            )}
          </li>
        ))}
      </ul>
      {agotado && (
        <span className="absolute left-3 top-3 rounded-full bg-tinta px-3 py-1 text-sm font-bold text-white">
          Agotado
        </span>
      )}
    </div>
  )
}
