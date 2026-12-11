/** Un producto de la copia del catálogo de la tienda vieja (fase F2, migración 046; `GET /tienda-vieja`). */
export type ProductoTiendaVieja = {
  id: number;
  nombre: string;
  descripcion: string;
  categorias: string[];
  /** «S, M, L» (null si tenía una sola variante). */
  variantes: string | null;
  /** El precio más bajo de sus variantes, como texto «18.00». */
  precio: string | null;
  /** Direcciones de sus fotos en la tienda vieja, la principal primero. */
  fotos: string[];
  estado: "pendiente" | "importado" | "descartado";
  /** «bloqueado»: marca de terceros o réplica, no se puede traer. «revisar»: marca que se revende original, hay que confirmarlo. */
  marca: "bloqueado" | "revisar" | null;
  motivo: string | null;
  productoSku: string | null;
  productoNombre: string | null;
  productoEstado: string | null;
  actualizadoEn: string | null;
  actualizadoPor: string | null;
};

/** Respuesta de `POST /tienda-vieja/<id>/importar`: el producto creado y las fotos que el panel copia al bucket. */
export type ResultadoImportar = {
  sku: string;
  fotos: string[];
  fila: ProductoTiendaVieja;
};
