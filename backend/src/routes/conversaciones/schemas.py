from marshmallow import EXCLUDE, Schema, fields, validate


class UltimoMensajeSchema(Schema):
    rol = fields.Str()
    contenido = fields.Str()
    creado_en = fields.Str(data_key="creadoEn", allow_none=True)


class ConversacionResumenSchema(Schema):
    id = fields.Int()
    canal = fields.Str()
    id_externo = fields.Str(data_key="idExterno", allow_none=True)
    telefono = fields.Str(allow_none=True)
    nombre = fields.Str(allow_none=True)
    nombre_cliente = fields.Str(data_key="nombreCliente", allow_none=True)
    origen = fields.Str()
    estado = fields.Str()
    producto_interes = fields.Str(data_key="productoInteres", allow_none=True)
    sin_revisar = fields.Bool(data_key="sinRevisar")
    ultimo_mensaje = fields.Nested(UltimoMensajeSchema, data_key="ultimoMensaje", allow_none=True)
    creada_en = fields.Str(data_key="creadaEn", allow_none=True)
    actualizada_en = fields.Str(data_key="actualizadaEn", allow_none=True)
    asistente = fields.Str()
    fijada = fields.Bool()


class TotalesPorFiltroRapidoSchema(Schema):
    escaladas = fields.Int()
    escaladas_sin_revisar = fields.Int(data_key="escaladasSinRevisar")
    esperando_pago = fields.Int(data_key="esperandoPago")
    en_gestion = fields.Int(data_key="enGestion")
    manual = fields.Int()


class ListaConversacionesSchema(Schema):
    items = fields.List(fields.Nested(ConversacionResumenSchema))
    total = fields.Int()
    page = fields.Int()
    page_size = fields.Int(data_key="pageSize")
    totales_por_filtro_rapido = fields.Nested(TotalesPorFiltroRapidoSchema, data_key="totalesPorFiltroRapido")


class LeadSchema(Schema):
    nombre_cliente = fields.Str(data_key="nombreCliente", allow_none=True)
    direccion = fields.Str(allow_none=True)
    canton = fields.Str(allow_none=True)
    provincia = fields.Str(allow_none=True)
    producto_sku = fields.Str(data_key="productoSku", allow_none=True)
    producto_nombre = fields.Str(data_key="productoNombre", allow_none=True)
    producto_variante = fields.Str(data_key="productoVariante", allow_none=True)
    # as_string=True: misma convención de moneda que pedidos/schemas.py
    # (nunca float en el wire tampoco, aunque el ejemplo del encargo
    # mostraba un número -- las convenciones obligatorias explícitas
    # pesan más que un ejemplo ilustrativo).
    total = fields.Decimal(places=2, as_string=True, allow_none=True)
    metodo_pago = fields.Str(data_key="metodoPago", allow_none=True)
    estado_pago = fields.Str(data_key="estadoPago", allow_none=True)
    estado = fields.Str(allow_none=True)
    id_pedido_local = fields.Int(data_key="idPedidoLocal", allow_none=True)
    id_pedido_rocketfy = fields.Int(data_key="idPedidoRocketfy", allow_none=True)
    id = fields.Int(allow_none=True)
    tipo_entrega = fields.Str(data_key="tipoEntrega", allow_none=True)
    agencia_indicada = fields.Str(data_key="agenciaIndicada", allow_none=True)
    agencia_definida_en = fields.Str(data_key="agenciaDefinidaEn", allow_none=True)
    referencia = fields.Str(allow_none=True)
    indicaciones_entrega = fields.Str(data_key="indicacionesEntrega", allow_none=True)
    ubicacion_compartida = fields.Str(data_key="ubicacionCompartida", allow_none=True)
    cedula = fields.Str(allow_none=True)
    correo = fields.Str(allow_none=True)
    telefono_contacto = fields.Str(data_key="telefonoContacto", allow_none=True)
    pedidos_rocketfy = fields.Int(data_key="pedidosRocketfy")


class DatosEnvioInputSchema(Schema):
    """Lo que el dueño corrige en «Datos de envío» (entrada 0.0.140). Solo se cambian los campos que vienen."""

    nombre_cliente = fields.Str(data_key="nombreCliente", allow_none=True, validate=validate.Length(max=120))
    direccion = fields.Str(allow_none=True, validate=validate.Length(max=300))
    referencia = fields.Str(allow_none=True, validate=validate.Length(max=300))
    indicaciones_entrega = fields.Str(data_key="indicacionesEntrega", allow_none=True, validate=validate.Length(max=500))
    canton = fields.Str(allow_none=True, validate=validate.Length(max=80))
    provincia = fields.Str(allow_none=True, validate=validate.Length(max=80))
    tipo_entrega = fields.Str(data_key="tipoEntrega", allow_none=True, validate=validate.OneOf(["domicilio", "agencia"]))
    cedula = fields.Str(allow_none=True, validate=validate.Length(max=20))
    correo = fields.Str(allow_none=True, validate=validate.Length(max=120))
    telefono_contacto = fields.Str(data_key="telefonoContacto", allow_none=True, validate=validate.Length(max=20))


class VentanaGratuitaSchema(Schema):
    estado = fields.Str()
    expira_en = fields.Str(data_key="expiraEn", allow_none=True)
    responder_antes_de = fields.Str(data_key="responderAntesDe", allow_none=True)


class ProductoDeAnuncioSchema(Schema):
    sku = fields.Str()
    nombre = fields.Str()


class AnuncioSchema(Schema):
    id_anuncio = fields.Str(data_key="idAnuncio", allow_none=True)
    titulo = fields.Str(allow_none=True)
    texto = fields.Str(allow_none=True)
    url_anuncio = fields.Str(data_key="urlAnuncio", allow_none=True)
    tipo_origen = fields.Str(data_key="tipoOrigen", allow_none=True)
    tipo_media = fields.Str(data_key="tipoMedia", allow_none=True)
    imagen_url = fields.Str(data_key="imagenUrl", allow_none=True)
    miniatura_url = fields.Str(data_key="miniaturaUrl", allow_none=True)
    producto = fields.Nested(ProductoDeAnuncioSchema, allow_none=True)
    llegadas = fields.Int()


class LlegadaPorAnuncioSchema(Schema):
    id_anuncio = fields.Str(data_key="idAnuncio", allow_none=True)
    titulo = fields.Str(allow_none=True)
    creado_en = fields.Str(data_key="creadoEn", allow_none=True)


class ConversacionDetalleSchema(Schema):
    id = fields.Int()
    contacto_id = fields.Int(data_key="contactoId")
    canal = fields.Str()
    id_externo = fields.Str(data_key="idExterno")
    telefono = fields.Str(allow_none=True)
    nombre = fields.Str(allow_none=True)
    origen = fields.Str()
    estado = fields.Str()
    id_anuncio = fields.Str(data_key="idAnuncio", allow_none=True)
    notas_internas = fields.Str(data_key="notasInternas", allow_none=True)
    ventana_abierta = fields.Bool(data_key="ventanaAbierta")
    ventana_expira_en = fields.Str(data_key="ventanaExpiraEn", allow_none=True)
    creada_en = fields.Str(data_key="creadaEn", allow_none=True)
    actualizada_en = fields.Str(data_key="actualizadaEn", allow_none=True)
    ventana_gratuita = fields.Nested(VentanaGratuitaSchema, data_key="ventanaGratuita", allow_none=True)
    anuncio = fields.Nested(AnuncioSchema, allow_none=True)
    llegadas_por_anuncio = fields.List(fields.Nested(LlegadaPorAnuncioSchema), data_key="llegadasPorAnuncio", allow_none=True)
    asistente = fields.Str()
    inmueble_id = fields.Int(data_key="inmuebleId", allow_none=True)
    inmueble_titulo = fields.Str(data_key="inmuebleTitulo", allow_none=True)
    fijada = fields.Bool()


class MensajeSchema(Schema):
    id = fields.Int()
    rol = fields.Str()
    contenido = fields.Str()
    tipo = fields.Str()
    creado_en = fields.Str(data_key="creadoEn", allow_none=True)
    tiene_archivo = fields.Bool(data_key="tieneArchivo")
    analisis = fields.Str(allow_none=True)
    media_url = fields.Str(data_key="mediaUrl", allow_none=True)
    nombre_archivo = fields.Str(data_key="nombreArchivo", allow_none=True)


class DetalleCompletoSchema(Schema):
    conversacion = fields.Nested(ConversacionDetalleSchema)
    lead = fields.Nested(LeadSchema, allow_none=True)
    mensajes = fields.List(fields.Nested(MensajeSchema))


class EnviarMensajeInputSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    contenido = fields.Str(required=True, validate=validate.Length(min=1))


class EnviarMaterialInputSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    sku = fields.Str(required=True, validate=validate.Length(min=1, max=120))
    # Los archivos de la galería que eligió el dueño; vacío = todos.
    imagen_ids = fields.List(fields.Int(strict=True), data_key="imagenIds", load_default=list, validate=validate.Length(max=50))


class FijarInputSchema(Schema):
    """Fijar arriba (true) o soltar (false) una conversación en la lista del panel (migración 051)."""

    class Meta:
        unknown = EXCLUDE

    fijada = fields.Bool(required=True)


class NotasInputSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    notas_internas = fields.Str(data_key="notasInternas", allow_none=True, load_default=None)


class ContinuarInputSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    pago_confirmado = fields.Bool(data_key="pagoConfirmado", load_default=False)
    nota = fields.Str(allow_none=True, load_default=None, validate=validate.Length(max=500))


conversacion_lista_schema = ListaConversacionesSchema()
conversacion_detalle_schema = DetalleCompletoSchema()
mensaje_schema = MensajeSchema()
enviar_mensaje_input_schema = EnviarMensajeInputSchema()
enviar_material_input_schema = EnviarMaterialInputSchema()


class PedidoRocketfyInputSchema(Schema):
    """«Ya hice el pedido en Rocketfy»: el número del pedido en Rocketfy (el que muestra su panel y sus avisos)."""

    class Meta:
        unknown = EXCLUDE

    id_rocketfy = fields.Int(required=True, strict=True, data_key="idRocketfy", validate=validate.Range(min=1, max=10**12))
    # Entrada 0.0.181: «Unir otro pedido de esta venta» (Rocketfy separó la venta en varios pedidos).
    adicional = fields.Bool(load_default=False)


pedido_rocketfy_input_schema = PedidoRocketfyInputSchema()
notas_input_schema = NotasInputSchema()
fijar_input_schema = FijarInputSchema()
continuar_input_schema = ContinuarInputSchema()
datos_envio_input_schema = DatosEnvioInputSchema(unknown=EXCLUDE)
