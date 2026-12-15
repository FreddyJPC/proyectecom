import Image from 'next/image'
import { Package } from '@/components/iconos'

/**
 * Foto de producto optimizada (AVIF o WebP, del tamaño justo para cada
 * pantalla). Si el producto no tiene foto, muestra un recuadro gris con ícono.
 */
export function Foto({
  url,
  alt,
  sizes,
  prioridad = false,
  className = '',
}: {
  url: string | null
  alt: string
  sizes: string
  prioridad?: boolean
  className?: string
}) {
  if (!url) {
    return (
      <div className={`flex h-full w-full items-center justify-center bg-fondo text-neutral-400 ${className}`}>
        <Package className="h-10 w-10" aria-hidden="true" />
        <span className="sr-only">{alt} (sin foto)</span>
      </div>
    )
  }
  return (
    <Image
      src={url}
      alt={alt}
      fill
      sizes={sizes}
      priority={prioridad}
      className={`object-cover ${className}`}
    />
  )
}
