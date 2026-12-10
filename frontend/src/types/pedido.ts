/** Espejo intencional de backend/src/routes/pedidos/schemas.py
 * (PedidoResumenSchema / PedidoDetalleSchema). Si un campo cambia allá,
 * cambia acá. */

export type LineaPedido = {
  sku: string;
  nombre: string;
  cantidad: number;
};

export type PedidoResumen = {
  idLocal: number;
  idRocketfy: number | null;
  estadoLocal: string;
  statusIdRocketfy: number | null;
  nombreCliente: string;
  telefono: string;
  canton: string;
  provincia: string;
  total: string;
  creadoEn: string | null;
  actualizadoEn: string | null;
};

export type PedidoDetalle = {
  idLocal: number;
  idRocketfy: number | null;
  estadoLocal: string;
  statusIdRocketfy: number | null;
  mensajeError: string | null;
  nombreCliente: string;
  telefono: string;
  direccion: string;
  direccion2: string;
  canton: string;
  provincia: string;
  codigoPostal: string | null;
  total: string;
  noContraEntrega: boolean;
  observacionesTransportista: string;
  lineas: LineaPedido[];
  creadoEn: string | null;
  confirmadoEn: string | null;
  actualizadoEn: string | null;
  /** Entrada 0.0.181: recorrido del paquete (avisos del webhook de Rocketfy), guía y rastreo. */
  guia: string | null;
  urlRastreo: string | null;
  transportadora: string | null;
  /** Rocketfy solo deja rechazar antes de «Preparado» (desde ahí la guía puede imprimirse). */
  puedeRechazar: boolean;
  historial: EventoEnvio[];
  /** Aviso al cliente «ya está en la agencia»: enviado / fallido / omitido / reservado. */
  avisoAgenciaEstado: string | null;
  avisoAgenciaEn: string | null;
  avisoAgenciaDetalle: string | null;
  ventaEntregadaEn: string | null;
  /** Enlace «Seguir mi pedido» para mandárselo al cliente (F3). Vacío hasta que la tienda nueva tenga su dirección. */
  enlaceSeguimiento?: string | null;
  /** Otros pedidos de Rocketfy de la misma venta (Rocketfy separa los productos de proveedores distintos). */
  pedidosDeLaVenta: PedidoDeLaVenta[];
  /** Entrada 0.0.183: lo que Rocketfy cobró DE VERDAD por despachar este pedido (lo copia el dueño). Null = no anotado. */
  costoLogisticoReal: string | null;
  /** Lo que la app estima por pedido (envío + logística + IVA de los Ajustes). */
  costoLogisticoEstimado: string;
};

export type EventoEnvio = {
  statusId: number | null;
  estado: string | null;
  detalle: string | null;
  fecha: string | null;
};

export type PedidoDeLaVenta = {
  idLocal: number;
  idRocketfy: number | null;
  statusIdRocketfy: number | null;
  total: string | null;
};

export type PedidosListado = {
  items: PedidoResumen[];
  total: number;
  page: number;
  pageSize: number;
};

export type ModificarPedidoInput = Partial<{
  nombreCliente: string;
  email: string;
  telefono: string;
  direccion: string;
  direccion2: string;
  canton: string;
  provincia: string;
  codigoPostal: string;
}>;
