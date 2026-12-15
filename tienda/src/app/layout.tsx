import type { Metadata, Viewport } from 'next'
import localFont from 'next/font/local'

import './globals.css'
import { Encabezado } from '@/components/encabezado'
import { Pie } from '@/components/pie'
import { BotonFlotante } from '@/components/boton-whatsapp'
import { MENSAJE_GENERAL, NEGOCIO } from '@/lib/negocio'

// Fuente Satoshi guardada dentro del proyecto (no se descarga de otro sitio).
const satoshi = localFont({
  src: [
    { path: './fonts/Satoshi-Regular.woff2', weight: '400', style: 'normal' },
    { path: './fonts/Satoshi-Medium.woff2', weight: '500', style: 'normal' },
    { path: './fonts/Satoshi-Bold.woff2', weight: '700', style: 'normal' },
  ],
  variable: '--font-satoshi',
  display: 'swap',
})

const DESCRIPCION =
  'Compra por WhatsApp con envío a todo Ecuador. Pagas en efectivo cuando recibes tu pedido o por transferencia.'

export const metadata: Metadata = {
  metadataBase: new URL(NEGOCIO.dominio),
  title: { default: 'AzoShop · Envíos a todo Ecuador, pagas al recibir', template: '%s · AzoShop' },
  description: DESCRIPCION,
  applicationName: NEGOCIO.marca,
  openGraph: {
    siteName: NEGOCIO.marca,
    locale: 'es_EC',
    type: 'website',
    description: DESCRIPCION,
  },
  formatDetection: { telephone: false },
}

export const viewport: Viewport = {
  themeColor: '#0a0a0a',
}

export default function RootLayout({ children }: LayoutProps<'/'>) {
  return (
    <html lang="es-EC" className={satoshi.variable}>
      <body className="flex min-h-dvh flex-col bg-white font-sans text-tinta antialiased">
        <Encabezado />
        <main id="contenido" className="flex-1">
          {children}
        </main>
        <Pie />
        <BotonFlotante mensaje={MENSAJE_GENERAL} />
      </body>
    </html>
  )
}
