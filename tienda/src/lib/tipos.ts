/**
 * Forma de las respuestas de la API pública del backend (`/publico/*`).
 *
 * Es el espejo de `backend/src/routes/publico/schemas.py`: si allá se agrega o
 * quita un campo, se cambia también aquí. El dinero llega SIEMPRE como texto con
 * dos decimales ("12.50"), nunca como número, para no perder centavos.
 */

export type PrecioPorCantidad = {
  cantidad: number
  precioTotal: string
}

export type CategoriaDeTarjeta = {
  slug: string
  nombre: string
}

/** Lo que muestra una tarjeta del catálogo. */
export type Tarjeta = {
  slug: string
  nombre: string
  /** Precio por unidad pagando al recibir. */
  precio: string
  /** Precio por unidad pagando por transferencia, si es más bajo. */
  precioTransferencia: string | null
  porCantidad: PrecioPorCantidad[]
  imagenUrl: string | null
  categoria: CategoriaDeTarjeta | null
  agotado: boolean
  destacado: boolean
  /** El precio ya trae el envío (no se cobra aparte). */
  envioIncluido: boolean
}

export type Imagen = {
  url: string
  /** "imagen" o "video". */
  tipo: string
}

export type Entrega = {
  nombre: string
  /** "envio" (lo llevamos) o "retiro" (lo recoges). */
  tipo: string
  precio: string
  tiempoEntrega: string | null
  provincias: string[]
  cantones: string[]
  restoDelPais: boolean
}

/** La ficha completa de un producto. */
export type Ficha = Tarjeta & {
  descripcion: string
  variantes: string | null
  preguntasFrecuentes: string | null
  tiempoEntrega: string | null
  metodosPago: string[]
  imagenes: Imagen[]
  envioGratisDesdeUnidades: number | null
  envioGratisDesdeMonto: string | null
  entregas: Entrega[]
  /** El texto que el botón deja escrito en WhatsApp (lleva la referencia web). */
  mensajeWhatsapp: string
  actualizadoEn: string | null
}

export type Catalogo = {
  productos: Tarjeta[]
  total: number
  pagina: number
  porPagina: number
}

export type Categoria = {
  slug: string
  nombre: string
  imagenUrl: string | null
  productos: number
}

export type ProductoDeOferta = {
  slug: string
  nombre: string
  cantidad: number
  variante: string | null
  imagenUrl: string | null
}

export type Oferta = {
  id: number
  nombre: string
  descripcion: string | null
  precio: string
  precioTransferencia: string | null
  envioIncluido: boolean
  /** Fecha y hora ISO en que termina, o null si no tiene fecha de fin. */
  hasta: string | null
  productos: ProductoDeOferta[]
}

export type MapaDelSitio = {
  productos: { slug: string; actualizadoEn: string | null }[]
  categorias: { slug: string }[]
}

export const ORDENES = ['destacados', 'nuevos', 'precio_asc', 'precio_desc'] as const
export type Orden = (typeof ORDENES)[number]
