'use client'

import { useRouter } from 'next/navigation'
import { useTransition } from 'react'

import type { Orden } from '@/lib/tipos'

const OPCIONES: { valor: Orden; texto: string }[] = [
  { valor: 'destacados', texto: 'Destacados' },
  { valor: 'nuevos', texto: 'Más nuevos' },
  { valor: 'precio_asc', texto: 'Precio: menor a mayor' },
  { valor: 'precio_desc', texto: 'Precio: mayor a menor' },
]

/**
 * Lista para ordenar el catálogo. Al elegir una opción cambia la dirección
 * (?orden=…) conservando la categoría y la búsqueda, y vuelve a la página 1.
 */
export function SelectorOrden({ orden, base }: { orden: Orden; base: Record<string, string> }) {
  const router = useRouter()
  const [cargando, iniciar] = useTransition()

  return (
    <label className="flex items-center gap-2 text-sm">
      <span className="text-suave">Ordenar</span>
      <select
        name="orden"
        value={orden}
        aria-busy={cargando}
        onChange={(evento) => {
          const parametros = new URLSearchParams(base)
          const valor = evento.target.value
          if (valor === 'destacados') parametros.delete('orden')
          else parametros.set('orden', valor)
          const texto = parametros.toString()
          iniciar(() => router.push(texto ? `/tienda?${texto}` : '/tienda', { scroll: false }))
        }}
        className="min-h-10 rounded-lg border border-linea bg-white px-2 font-medium"
      >
        {OPCIONES.map((opcion) => (
          <option key={opcion.valor} value={opcion.valor}>
            {opcion.texto}
          </option>
        ))}
      </select>
    </label>
  )
}
