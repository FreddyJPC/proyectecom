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

// ─── «Seguir mi pedido» (fase F3) ────────────────────────────────────────────

/** Las etapas de un pedido, en orden. «enAgencia» solo aparece si el paquete pasó por una agencia. */
export type EtapaDePedido = 'recibido' | 'preparando' | 'en_camino' | 'en_agencia' | 'entregado'
/** Algo que el cliente tiene que saber además de la etapa. */
export type AvisoDePedido = 'novedad' | 'reprogramado' | 'devuelto' | 'cancelado'

export type PasoDeSeguimiento = {
  clave: EtapaDePedido
  titulo: string
  hecho: boolean
  /** Fecha ISO en que llegó a este paso (solo si ya llegó y se sabe). */
  fecha: string | null
}

export type EnvioDeSeguimiento = {
  numero: number
  etapa: EtapaDePedido
  aviso: AvisoDePedido | null
  titulo: string
  transportadora: string | null
  guia: string | null
  /** Enlace https al rastreo de la transportadora. */
  urlRastreo: string | null
  actualizadoEn: string | null
}

/** Lo que ve el cliente en /seguimiento/<código>. Nunca trae dirección, teléfono ni cédula. */
export type Seguimiento = {
  etapa: EtapaDePedido
  aviso: AvisoDePedido | null
  titulo: string
  detalle: string
  pasos: PasoDeSeguimiento[]
  /** Solo el nombre de pila. */
  nombre: string | null
  fechaCompra: string | null
  canton: string | null
  provincia: string | null
  /** `cantidad` es null en «Otros productos de tu compra». */
  productos: { nombre: string; variante: string | null; cantidad: number | null }[]
  total: string | null
  metodoPago: 'contraentrega' | 'transferencia' | null
  /** Cuánto tener listo en efectivo; null si no aplica (transferencia, entregado o cancelado). */
  pagarAlRecibir: string | null
  envios: EnvioDeSeguimiento[]
}
