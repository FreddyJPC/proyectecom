import { IconoWhatsapp } from './iconos/whatsapp'
import { enlaceWhatsapp } from '@/lib/negocio'

/**
 * Botón verde que abre WhatsApp con el mensaje ya escrito. Es un enlace normal
 * (no necesita JavaScript): funciona aunque la página no termine de cargar.
 */
export function BotonWhatsapp({
  mensaje,
  children,
  className = '',
  variante = 'lleno',
}: {
  mensaje: string
  children: React.ReactNode
  className?: string
  variante?: 'lleno' | 'borde'
}) {
  const estilo =
    variante === 'lleno'
      ? 'bg-whatsapp text-white hover:bg-whatsapp-oscuro'
      : 'border border-current bg-transparent hover:bg-white/10'
  return (
    <a
      href={enlaceWhatsapp(mensaje)}
      target="_blank"
      rel="noopener noreferrer"
      className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-full px-6 text-base font-bold transition-colors ${estilo} ${className}`}
    >
      <IconoWhatsapp className="h-5 w-5 shrink-0" />
      <span>{children}</span>
      <span className="sr-only"> (se abre WhatsApp)</span>
    </a>
  )
}

/** Botón flotante de WhatsApp para todas las páginas menos la ficha (que ya trae su barra). */
export function BotonFlotante({ mensaje }: { mensaje: string }) {
  return (
    <aside aria-label="Contacto por WhatsApp" data-boton-flotante>
      <a
        href={enlaceWhatsapp(mensaje)}
        target="_blank"
        rel="noopener noreferrer"
        aria-label="Escríbenos por WhatsApp (se abre WhatsApp)"
        className="fixed bottom-5 right-5 z-30 flex h-14 w-14 items-center justify-center rounded-full bg-whatsapp text-white shadow-lg shadow-black/20 transition-transform hover:scale-105 hover:bg-whatsapp-oscuro"
      >
        <IconoWhatsapp className="h-7 w-7" />
      </a>
    </aside>
  )
}
