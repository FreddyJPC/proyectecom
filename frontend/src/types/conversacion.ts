/** Espejo intencional de backend/src/routes/conversaciones/schemas.py. Si
 * un campo cambia allá, cambia acá. */

export type UltimoMensaje = {
  rol: string;
  contenido: string;
  creadoEn: string | null;
};

export type ConversacionResumen = {
  id: number;
  /** Por dónde habla el cliente: whatsapp | instagram | messenger (ADR-014). */
  canal: string;
  /** Identificador del cliente en ese canal (en WhatsApp, su teléfono). */
  idExterno: string | null;
  /** Puede faltar: un cliente de Instagram o Messenger no tiene teléfono hasta que lo da. */
  telefono: string | null;
  /** Nombre del contacto (perfil del canal o el que dio al comprar). */
  nombre: string | null;
  nombreCliente: string | null;
  origen: string;
  estado: string;
  productoInteres: string | null;
  sinRevisar: boolean;
  ultimoMensaje: UltimoMensaje | null;
  creadaEn: string | null;
  actualizadaEn: string | null;
  /** Módulo «Inmuebles»: «inmuebles» si la atiende el asistente de propiedades. */
  asistente?: "ventas" | "inmuebles";
  /** Fijada arriba en la lista (migración 051). */
  fijada: boolean;
};

export type TotalesPorFiltroRapido = {
  escaladas: number;
  escaladasSinRevisar: number;
  esperandoPago: number;
  /** Conversaciones que el dueño atiende (intención de compra de un producto propio). */
  enGestion: number;
  /** Conversaciones que el dueño tomó a mano: Victoria ya no responde. */
  manual: number;
};

export type ConversacionesListado = {
  items: ConversacionResumen[];
  total: number;
  page: number;
  pageSize: number;
  totalesPorFiltroRapido: TotalesPorFiltroRapido;
};

export type LeadConversacion = {
  nombreCliente: string | null;
  direccion: string | null;
  canton: string | null;
  provincia: string | null;
  productoSku: string | null;
  productoNombre: string | null;
  productoVariante: string | null;
  total: string | null;
  metodoPago: string | null;
  estadoPago: string | null;
  estado: string | null;
  idPedidoLocal: number | null;
  idPedidoRocketfy: number | null;
  /** Entrega en agencia de Servientrega y datos para el repartidor (entrada 0.0.140). */
  id?: number | null;
  tipoEntrega?: "domicilio" | "agencia" | null;
  /** Lo que dijo el cliente sobre la agencia, tal cual (no es una dirección validada). */
  agenciaIndicada?: string | null;
  /** Cuándo el dueño escribió la agencia exacta; sin esto Victoria no cierra la venta. */
  agenciaDefinidaEn?: string | null;
  referencia?: string | null;
  indicacionesEntrega?: string | null;
  /** Enlace al mapa si el cliente compartió su ubicación 📍. */
  ubicacionCompartida?: string | null;
  /** Datos del pedido que Victoria pide en un solo mensaje (entrada 0.0.179). El correo es opcional. */
  cedula?: string | null;
  correo?: string | null;
  telefonoContacto?: string | null;
  /** Entrada 0.0.183: en cuántos pedidos de Rocketfy se separa la venta cotizada (uno por bodega). */
  pedidosRocketfy?: number;
};

export type MensajeConversacion = {
  id: number;
  rol: string;
  contenido: string;
  tipo: string;
  creadoEn: string | null;
  /** El mensaje trae una foto, un audio o un PDF (se baja de Meta al pedirlo). */
  tieneArchivo?: boolean;
  /** Lo que se entendió del archivo: la descripción de la foto o la transcripción del audio. */
  analisis?: string | null;
  /** Enlace público de una foto o video que ENVIAMOS del catálogo (se muestra directo en la burbuja). */
  mediaUrl?: string | null;
  /** Nombre del archivo de un documento (p. ej. «Catalogo.pdf»), para descargarlo con su nombre. */
  nombreArchivo?: string | null;
};

/** La ventana gratuita de Meta para clientes que llegan por anuncio. Es informativa: solo la de 24 h permite texto libre. */
export type VentanaGratuita = {
  estado: "sin_anuncio" | "pendiente" | "abierta" | "cerrada";
  expiraEn: string | null;
  responderAntesDe: string | null;
};

/** El anuncio más reciente por el que llegó el cliente, con lo que Meta mandó de él. */
export type AnuncioDeConversacion = {
  idAnuncio: string | null;
  titulo: string | null;
  texto: string | null;
  urlAnuncio: string | null;
  tipoOrigen: string | null;
  tipoMedia: string | null;
  imagenUrl: string | null;
  miniaturaUrl: string | null;
  producto: { sku: string; nombre: string } | null;
  /** Cuántas veces ha llegado este cliente por un anuncio. */
  llegadas: number;
};

export type LlegadaPorAnuncio = {
  idAnuncio: string | null;
  titulo: string | null;
  creadoEn: string | null;
};

export type ConversacionDetalle = {
  id: number;
  contactoId: number;
  canal: string;
  idExterno: string;
  telefono: string | null;
  nombre: string | null;
  /** Cómo llegó el cliente: «anuncio», «directo» o «tienda_web» (no confundir con el canal). */
  origen: string;
  estado: string;
  idAnuncio: string | null;
  notasInternas: string | null;
  /** Ventana de servicio: 24 h desde el último mensaje del cliente. Solo mientras está abierta se puede escribir texto libre. */
  ventanaAbierta: boolean;
  ventanaExpiraEn: string | null;
  creadaEn: string | null;
  actualizadaEn: string | null;
  ventanaGratuita: VentanaGratuita | null;
  anuncio: AnuncioDeConversacion | null;
  llegadasPorAnuncio: LlegadaPorAnuncio[] | null;
  /** Módulo «Inmuebles»: quién la atiende («ventas» = Victoria) y, si es el asistente de propiedades, de cuál se habla. */
  asistente?: "ventas" | "inmuebles";
  inmuebleId?: number | null;
  inmuebleTitulo?: string | null;
  /** Fijada arriba en la lista (migración 051). */
  fijada: boolean;
};

export type ConversacionDetalleCompleto = {
  conversacion: ConversacionDetalle;
  lead: LeadConversacion | null;
  mensajes: MensajeConversacion[];
};
