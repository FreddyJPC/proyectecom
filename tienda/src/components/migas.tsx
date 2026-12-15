import Link from 'next/link'
import { ChevronRight } from '@/components/iconos'

export type Miga = { nombre: string; href?: string }

/** Ruta de navegación («Inicio › Productos › Cocina»). La última miga es la página actual. */
export function Migas({ migas }: { migas: Miga[] }) {
  return (
    <nav aria-label="Ruta de navegación" className="text-sm text-suave">
      <ol className="flex flex-wrap items-center gap-1">
        {migas.map((miga, i) => (
          <li key={`${miga.nombre}-${i}`} className="flex min-w-0 items-center gap-1">
            {i > 0 && <ChevronRight className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
            {miga.href ? (
              <Link href={miga.href} className="rounded hover:text-tinta hover:underline">
                {miga.nombre}
              </Link>
            ) : (
              <span aria-current="page" className="line-clamp-1 text-tinta">
                {miga.nombre}
              </span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  )
}
