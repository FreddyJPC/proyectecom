import type { NextConfig } from 'next'

const FOTOS_LOCALES = process.env.TIENDA_FOTOS_LOCALES === '1'

/**
 * Configuración de la tienda pública (azoshopec.com).
 *
 * - Fotos: solo se optimizan las que vienen del almacenamiento de PROYECTECOM
 *   (Supabase), en AVIF o WebP según el navegador.
 * - Redirecciones: las direcciones viejas de la tienda anterior (carrito,
 *   checkout, cuentas, /store, /product/…) llevan a su equivalente nuevo para
 *   que ningún enlace compartido termine en un error.
 */
const config: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  images: {
    formats: ['image/avif', 'image/webp'],
    remotePatterns: [
      {
        protocol: 'https',
        hostname: 'xugulrtvulrqkpcaldwf.supabase.co',
        pathname: '/storage/v1/object/public/**',
      },
      // Solo para probar en local con la API simulada (tools/mock-publico.mjs).
      ...(FOTOS_LOCALES ? [{ protocol: 'http' as const, hostname: 'localhost', port: '5051', pathname: '/fotos/**' }] : []),
    ],
    dangerouslyAllowLocalIP: FOTOS_LOCALES,
  },
  async redirects() {
    return [
      // Flujo viejo de compra (ya no hay carrito ni checkout: se pide por WhatsApp).
      { source: '/store', destination: '/tienda', permanent: true },
      // Fichas de la tienda anterior (/tienda/<id> y /product/<id>): al catálogo. Esos productos no se migran.
      { source: '/tienda/:id', destination: '/tienda', permanent: true },
      { source: '/product/:id', destination: '/tienda', permanent: true },
      { source: '/cart', destination: '/tienda', permanent: true },
      { source: '/checkout', destination: '/tienda', permanent: true },
      { source: '/order/:ruta*', destination: '/tienda', permanent: true },
      // Cuentas de cliente (la tienda nueva no tiene inicio de sesión).
      { source: '/login', destination: '/', permanent: true },
      { source: '/register', destination: '/', permanent: true },
      { source: '/forgot-password', destination: '/', permanent: true },
      { source: '/reset-password', destination: '/', permanent: true },
      { source: '/account/:ruta*', destination: '/', permanent: true },
      // Paneles de la tienda vieja: la gestión vive ahora en app.azoshopec.com.
      { source: '/admin/:ruta*', destination: 'https://app.azoshopec.com', permanent: false },
      { source: '/business/:ruta*', destination: 'https://app.azoshopec.com', permanent: false },
      { source: '/delivery/:ruta*', destination: 'https://app.azoshopec.com', permanent: false },
    ]
  },
  async headers() {
    return [
      {
        source: '/:ruta*',
        headers: [
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
          { key: 'X-Frame-Options', value: 'DENY' },
          { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
        ],
      },
      {
        // «Sigue tu pedido» (F3): el enlace de cada cliente es privado. Al abrir el rastreo de la transportadora no se
        // le pasa la dirección de la página (no-referrer) y ningún buscador la indexa. Va DESPUÉS de la regla general
        // para que su Referrer-Policy la reemplace.
        source: '/seguimiento/:codigo',
        headers: [
          { key: 'Referrer-Policy', value: 'no-referrer' },
          { key: 'X-Robots-Tag', value: 'noindex, nofollow' },
        ],
      },
    ]
  },
}

export default config
