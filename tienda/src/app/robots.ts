import type { MetadataRoute } from 'next'

import { NEGOCIO } from '@/lib/negocio'

export default function robots(): MetadataRoute.Robots {
  return {
    // /seguimiento/<código> son enlaces privados de cada cliente (también llevan noindex). /seguimiento sí se indexa.
    rules: { userAgent: '*', allow: '/', disallow: ['/api/', '/seguimiento/'] },
    sitemap: `${NEGOCIO.dominio}/sitemap.xml`,
  }
}
