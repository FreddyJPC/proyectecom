import Link from 'next/link'
import { Mail } from '@/components/iconos'

import { IconoInstagram, IconoWhatsapp } from './iconos/whatsapp'
import { enlaceWhatsapp, MENSAJE_GENERAL, NEGOCIO } from '@/lib/negocio'

/**
 * Pie de página con la identificación del vendedor que pide la Ley Orgánica de
 * Defensa del Consumidor para ventas a distancia: nombre, RUC, ciudad y contacto.
 */
export function Pie() {
  return (
    <footer className="mt-16 border-t border-linea bg-fondo">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 text-sm md:grid-cols-3 md:px-6">
        <div>
          <p className="text-base font-bold">{NEGOCIO.marca}</p>
          <p className="mt-2 leading-relaxed text-suave">
            Envíos a todo Ecuador. Pagas en efectivo cuando recibes tu pedido o por transferencia. No cobramos con
            tarjeta.
          </p>
        </div>

        <nav aria-label="Páginas de la tienda">
          <p className="font-bold">Tienda</p>
          <ul className="mt-2 space-y-1">
            <li><Link className="inline-block py-1 text-suave hover:text-tinta hover:underline" href="/tienda">Productos</Link></li>
            <li><Link className="inline-block py-1 text-suave hover:text-tinta hover:underline" href="/ofertas">Ofertas</Link></li>
            <li><Link className="inline-block py-1 text-suave hover:text-tinta hover:underline" href="/seguimiento">Sigue tu pedido</Link></li>
            <li><Link className="inline-block py-1 text-suave hover:text-tinta hover:underline" href="/ayuda">Ayuda</Link></li>
            <li><Link className="inline-block py-1 text-suave hover:text-tinta hover:underline" href="/devoluciones">Cambios y devoluciones</Link></li>
            <li><Link className="inline-block py-1 text-suave hover:text-tinta hover:underline" href="/terminos">Términos y condiciones</Link></li>
            <li><Link className="inline-block py-1 text-suave hover:text-tinta hover:underline" href="/privacidad">Política de privacidad</Link></li>
          </ul>
        </nav>

        <div>
          <p className="font-bold">Contacto</p>
          <ul className="mt-2 space-y-1">
            <li>
              <a
                className="inline-flex items-center gap-2 py-1 text-suave hover:text-tinta hover:underline"
                href={enlaceWhatsapp(MENSAJE_GENERAL)}
                target="_blank"
                rel="noopener noreferrer"
              >
                <IconoWhatsapp className="h-4 w-4" /> WhatsApp
              </a>
            </li>
            <li>
              <a className="inline-flex items-center gap-2 py-1 text-suave hover:text-tinta hover:underline" href={`mailto:${NEGOCIO.correo}`}>
                <Mail className="h-4 w-4" aria-hidden="true" /> {NEGOCIO.correo}
              </a>
            </li>
            <li>
              <a
                className="inline-flex items-center gap-2 py-1 text-suave hover:text-tinta hover:underline"
                href={`https://www.instagram.com/${NEGOCIO.instagram}`}
                target="_blank"
                rel="noopener noreferrer"
              >
                <IconoInstagram className="h-4 w-4" /> Instagram @{NEGOCIO.instagram}
              </a>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-linea">
        <p className="mx-auto max-w-6xl px-4 py-4 text-xs leading-relaxed text-suave md:px-6">
          © {new Date().getFullYear()} {NEGOCIO.marca} · {NEGOCIO.responsable} · RUC {NEGOCIO.ruc} · {NEGOCIO.ciudad}
        </p>
      </div>
    </footer>
  )
}
