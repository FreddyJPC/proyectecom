import Image from 'next/image'
import Link from 'next/link'
import { Search } from '@/components/iconos'

import { IconoWhatsapp } from './iconos/whatsapp'
import { enlaceWhatsapp, MENSAJE_GENERAL } from '@/lib/negocio'

/** Barra superior: logo, enlaces a Productos y Ofertas, buscar y WhatsApp. Sin cuenta ni carrito. */
export function Encabezado() {
  return (
    <header className="sticky top-0 z-40 border-b border-linea bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/80">
      <a
        href="#contenido"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-tinta focus:px-3 focus:py-2 focus:text-white"
      >
        Saltar al contenido
      </a>
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-2 px-4 md:h-16 md:px-6">
        <Link href="/" className="flex shrink-0 items-center rounded-md" aria-label="AzoShop, ir al inicio">
          <Image src="/AzoShopLogo.svg" alt="" width={40} height={40} className="h-10 w-10" priority />
        </Link>

        <nav aria-label="Principal" className="ml-auto flex items-center">
          <Link href="/tienda" className="rounded-md px-3 py-2 text-[15px] font-medium hover:bg-fondo">
            Productos
          </Link>
          <Link href="/ofertas" className="rounded-md px-3 py-2 text-[15px] font-medium hover:bg-fondo">
            Ofertas
          </Link>
          <Link
            href="/tienda#buscar"
            className="flex h-10 w-10 items-center justify-center rounded-full hover:bg-fondo"
            aria-label="Buscar productos"
          >
            <Search className="h-5 w-5" aria-hidden="true" />
          </Link>
          <a
            href={enlaceWhatsapp(MENSAJE_GENERAL)}
            target="_blank"
            rel="noopener noreferrer"
            className="ml-1 flex h-10 w-10 items-center justify-center rounded-full bg-whatsapp text-white hover:bg-whatsapp-oscuro"
            aria-label="Escríbenos por WhatsApp (se abre en otra pestaña)"
          >
            <IconoWhatsapp className="h-5 w-5" />
          </a>
        </nav>
      </div>
    </header>
  )
}
