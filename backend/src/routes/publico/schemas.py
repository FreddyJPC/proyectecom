"""
Forma de las respuestas de la API pública (segunda lista blanca: un campo que no esté declarado aquí NO sale, aunque el
servicio lo agregara por error). Dinero siempre como texto con dos decimales, nunca como número con decimales flotantes.
"""
from marshmallow import Schema, fields


class CategoriaDeTarjetaSchema(Schema):
    slug = fields.Str()
    nombre = fields.Str()


class PrecioPorCantidadSchema(Schema):
    cantidad = fields.Int()
    precio_total = fields.Str(data_key="precioTotal")


class TarjetaSchema(Schema):
    slug = fields.Str()
    nombre = fields.Str()
    precio = fields.Str()
    precio_transferencia = fields.Str(data_key="precioTransferencia", allow_none=True)
    por_cantidad = fields.List(fields.Nested(PrecioPorCantidadSchema), data_key="porCantidad")
    imagen_url = fields.Str(data_key="imagenUrl", allow_none=True)
    categoria = fields.Nested(CategoriaDeTarjetaSchema, allow_none=True)
    agotado = fields.Bool()
    destacado = fields.Bool()
    envio_incluido = fields.Bool(data_key="envioIncluido")


class ImagenSchema(Schema):
    url = fields.Str()
    tipo = fields.Str()


class EntregaSchema(Schema):
    nombre = fields.Str()
    tipo = fields.Str()
    precio = fields.Str()
    tiempo_entrega = fields.Str(data_key="tiempoEntrega", allow_none=True)
    provincias = fields.List(fields.Str())
    cantones = fields.List(fields.Str())
    resto_del_pais = fields.Bool(data_key="restoDelPais")


class FichaSchema(TarjetaSchema):
    descripcion = fields.Str()
    variantes = fields.Str(allow_none=True)
    preguntas_frecuentes = fields.Str(data_key="preguntasFrecuentes", allow_none=True)
    tiempo_entrega = fields.Str(data_key="tiempoEntrega", allow_none=True)
    metodos_pago = fields.List(fields.Str(), data_key="metodosPago")
    imagenes = fields.List(fields.Nested(ImagenSchema))
    envio_gratis_desde_unidades = fields.Int(data_key="envioGratisDesdeUnidades", allow_none=True)
    envio_gratis_desde_monto = fields.Str(data_key="envioGratisDesdeMonto", allow_none=True)
    entregas = fields.List(fields.Nested(EntregaSchema))
    mensaje_whatsapp = fields.Str(data_key="mensajeWhatsapp")
    actualizado_en = fields.Str(data_key="actualizadoEn", allow_none=True)


class CatalogoSchema(Schema):
    productos = fields.List(fields.Nested(TarjetaSchema))
    total = fields.Int()
    pagina = fields.Int()
    por_pagina = fields.Int(data_key="porPagina")


class CategoriaSchema(Schema):
    slug = fields.Str()
    nombre = fields.Str()
    imagen_url = fields.Str(data_key="imagenUrl", allow_none=True)
    productos = fields.Int()


class ProductoDeOfertaSchema(Schema):
    slug = fields.Str()
    nombre = fields.Str()
    cantidad = fields.Int()
    variante = fields.Str(allow_none=True)
    imagen_url = fields.Str(data_key="imagenUrl", allow_none=True)


class OfertaSchema(Schema):
    id = fields.Int()
    nombre = fields.Str()
    descripcion = fields.Str(allow_none=True)
    precio = fields.Str()
    precio_transferencia = fields.Str(data_key="precioTransferencia", allow_none=True)
    envio_incluido = fields.Bool(data_key="envioIncluido")
    hasta = fields.Str(allow_none=True)
    productos = fields.List(fields.Nested(ProductoDeOfertaSchema))


class DireccionSchema(Schema):
    slug = fields.Str()
    actualizado_en = fields.Str(data_key="actualizadoEn", allow_none=True)


class CategoriaDelMapaSchema(Schema):
    slug = fields.Str()


class MapaDelSitioSchema(Schema):
    productos = fields.List(fields.Nested(DireccionSchema))
    categorias = fields.List(fields.Nested(CategoriaDelMapaSchema))


catalogo_schema = CatalogoSchema()
ficha_schema = FichaSchema()
categorias_schema = CategoriaSchema(many=True)
ofertas_schema = OfertaSchema(many=True)
mapa_schema = MapaDelSitioSchema()


# ---------------------------------------------------------------------------
# «Seguir mi pedido» (fase F3). Lista blanca: nada de dirección, teléfono, cédula ni costos.
# ---------------------------------------------------------------------------
class PasoDeSeguimientoSchema(Schema):
    clave = fields.Str()
    titulo = fields.Str()
    hecho = fields.Bool()
    fecha = fields.Str(allow_none=True)


class ProductoDeSeguimientoSchema(Schema):
    nombre = fields.Str()
    variante = fields.Str(allow_none=True)
    cantidad = fields.Int(allow_none=True)  # vacío en «Otros productos de tu compra»


class EnvioDeSeguimientoSchema(Schema):
    numero = fields.Int()
    etapa = fields.Str()
    aviso = fields.Str(allow_none=True)
    titulo = fields.Str()
    transportadora = fields.Str(allow_none=True)
    guia = fields.Str(allow_none=True)
    url_rastreo = fields.Str(data_key="urlRastreo", allow_none=True)
    actualizado_en = fields.Str(data_key="actualizadoEn", allow_none=True)


class SeguimientoSchema(Schema):
    etapa = fields.Str()
    aviso = fields.Str(allow_none=True)
    titulo = fields.Str()
    detalle = fields.Str()
    pasos = fields.List(fields.Nested(PasoDeSeguimientoSchema))
    nombre = fields.Str(allow_none=True)
    fecha_compra = fields.Str(data_key="fechaCompra", allow_none=True)
    canton = fields.Str(allow_none=True)
    provincia = fields.Str(allow_none=True)
    productos = fields.List(fields.Nested(ProductoDeSeguimientoSchema))
    total = fields.Str(allow_none=True)
    metodo_pago = fields.Str(data_key="metodoPago", allow_none=True)
    pagar_al_recibir = fields.Str(data_key="pagarAlRecibir", allow_none=True)
    envios = fields.List(fields.Nested(EnvioDeSeguimientoSchema))


seguimiento_schema = SeguimientoSchema()
