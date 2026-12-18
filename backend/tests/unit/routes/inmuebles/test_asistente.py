"""
El asistente de inmuebles con una IA falsa y repositorios en memoria: qué herramientas usa, qué manda al cliente (siempre datos
de la ficha, nunca de la IA) y que no toca nada de la tienda (leads, pedidos).
"""
from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock

from src.integrations.llm.contratos import LlamadaHerramienta, LLMProvider, RespuestaLLM, texto_del_system
from src.routes.inmuebles.asistente import AsistenteInmueblesService, presentacion
from src.routes.inmuebles.herramientas import HerramientasInmuebles

CASA = {
    "id": 7, "codigo": "CASA-GYE-01", "titulo": "Casa en Guayaquil", "tipo": "casa", "operacion": "venta", "estado": "activo",
    "precio": Decimal("85000.00"), "mostrar_precio": False, "precio_negociable": None, "ciudad": "Guayaquil", "sector": "Norte",
    "direccion": "Av. Principal", "referencia_llegada": "Frente al parque", "latitud": Decimal("-2.170998"),
    "longitud": Decimal("-79.922359"), "habitaciones": 3, "banos": Decimal("2"), "descripcion": "Casa amplia.",
    "horarios_visita": "Sábados de 9 a 13",
}


class LLMFalso(LLMProvider):
    def __init__(self, respuestas):
        self._respuestas = list(respuestas)
        self.systems = []

    def generar_respuesta(self, system, mensajes, herramientas, max_tokens=1024):
        self.systems.append(texto_del_system(system))
        self.herramientas = [h.nombre for h in herramientas]
        return self._respuestas.pop(0)


def _texto(texto):
    return RespuestaLLM(texto=texto, llamadas_herramientas=[], razon_de_parada="fin")


def _usa(nombre, entrada, texto=""):
    return RespuestaLLM(texto=texto, llamadas_herramientas=[LlamadaHerramienta(id=f"t-{nombre}", nombre=nombre, entrada=entrada)], razon_de_parada="necesita_herramientas")


class Conversaciones:
    def __init__(self, conversacion):
        self.c = dict(conversacion)
        self.escaladas = []

    def obtener_por_id(self, _id):
        return dict(self.c)

    def fijar_asistente(self, _id, asistente, inmueble_id=None):
        self.c["asistente"], self.c["inmueble_id"] = asistente, inmueble_id

    def marcar_escalada(self, _id):
        self.escaladas.append(_id)
        self.c["estado"] = "escalada"


class Mensajes:
    def __init__(self, filas):
        self.filas = list(filas)

    def obtener_por_conversacion(self, _id):
        return list(self.filas)

    def crear(self, conversacion_id, rol, contenido, tipo="texto", wamid=None, creado_en=None, **_):
        fila = {"id": len(self.filas) + 1, "conversacion_id": conversacion_id, "rol": rol, "contenido": contenido, "tipo": tipo, "creado_en": None}
        self.filas.append(fila)
        return fila

    def contar_fotos(self, conversacion_id, codigo):
        return sum(1 for f in self.filas if f["tipo"] in ("imagen", "video") and f"({codigo})" in f["contenido"])


class Inmuebles:
    def __init__(self, *activos):
        self.activos = list(activos)

    def obtener(self, inmueble_id):
        return next((i for i in self.activos if i["id"] == inmueble_id), None)

    def obtener_por_codigo(self, codigo):
        return next((i for i in self.activos if i["codigo"].lower() == codigo.lower()), None)

    def listar_activos(self):
        return [i for i in self.activos if i["estado"] == "activo"]


class Material:
    def __init__(self, archivos=()):
        self.archivos = list(archivos)

    def listar(self, inmueble_id):
        return list(self.archivos)


class Visitas:
    def __init__(self):
        self.filas = []

    def de_conversacion(self, _id):
        return list(self.filas)

    def abierta_de(self, conversacion_id, inmueble_id):
        return next((v for v in self.filas if v["estado"] in ("por_definir", "solicitada", "confirmada")), None)

    def crear(self, datos):
        fila = {"id": len(self.filas) + 1, "inmueble_codigo": "CASA-GYE-01", **datos}
        self.filas.append(fila)
        return fila

    def actualizar(self, visita_id, cambios):
        fila = next(v for v in self.filas if v["id"] == visita_id)
        fila.update(cambios)
        return fila


CONVERSACION = {
    "id": 1, "contacto_id": 10, "canal": "whatsapp", "id_externo": "593990001101", "telefono": "593990001101",
    "nombre_perfil": "María", "estado": "activa", "asistente": "inmuebles", "inmueble_id": None, "numero_negocio": "880000000001",
}


def _armar(respuestas, *inmuebles, material=(), historial=None):
    conversaciones = Conversaciones(CONVERSACION)
    mensajes = Mensajes(historial or [{"id": 1, "rol": "cliente", "contenido": "Hola, info de la casa", "tipo": "texto", "creado_en": None}])
    canal = MagicMock()
    canales = MagicMock()
    canales.para_conversacion.return_value = canal
    telegram = MagicMock()
    inmuebles_repo = Inmuebles(*(inmuebles or (CASA,)))
    visitas = Visitas()
    herramientas = HerramientasInmuebles(
        inmuebles=inmuebles_repo, material=Material(material), visitas=visitas, conversaciones=conversaciones,
        mensajes=mensajes, canales=canales, telegram=telegram,
    )
    llm = LLMFalso(respuestas)
    servicio = AsistenteInmueblesService(
        llm_client=llm, conversacion_repo=conversaciones, mensaje_repo=mensajes, ejecutor=herramientas,
        inmuebles=inmuebles_repo, material=Material(material), visitas=visitas, max_turnos_herramientas=4,
        max_mensajes_historial=20,
    )
    return servicio, llm, conversaciones, mensajes, canal, telegram, visitas


def test_presentacion_sin_nombre_y_con_nombre():
    assert "No te presentas con un nombre" in presentacion("Sin nombre", "el propietario")
    assert "Eres Sofía" in presentacion("Sofía", "el propietario")
    # Asistente de la casa (entrada 0.0.205): habla como Javier, el hijo del dueño.
    texto = presentacion("Javier Paguay", "mi papá", "el hijo del dueño")
    assert "Eres Javier Paguay, el hijo del dueño" in texto and "primera persona" in texto
    assert "Eres Javier Paguay y" not in presentacion("Javier Paguay", "mi papá", "Ninguna")


def test_una_sola_propiedad_activa_queda_asignada_y_su_ficha_va_en_las_instrucciones():
    servicio, llm, conversaciones, mensajes, *_ = _armar([_texto("Hola, con gusto. ¿Qué le gustaría saber?")])
    assert servicio.procesar_turno(1) == "Hola, con gusto. ¿Qué le gustaría saber?"
    assert conversaciones.c["inmueble_id"] == 7
    system = llm.systems[0]
    assert "CASA-GYE-01" in system and "Frente al parque" in system
    assert "NO lo digas" in system  # el precio está oculto en esta ficha
    assert "Victoria" not in system and "AzoShop" not in system
    # Entrada 0.0.216: el saludo lo calcula el código con la hora de Ecuador (aunque el cliente salude distinto).
    from src.routes.inmuebles.logica import ZONA_ECUADOR, saludo_segun_hora
    assert f"con «{saludo_segun_hora(datetime.now(ZONA_ECUADOR))}», que es el saludo" in system
    assert llm.herramientas == [
        "enviar_ubicacion", "enviar_material", "solicitar_visita", "cancelar_visita", "avisar_llegada",
        "pasar_contacto_para_ofertas", "anotar_interes", "dar_telefono_para_llamar", "pasar_al_dueno",
    ]
    assert mensajes.filas[-1]["rol"] == "bot"


def test_con_varias_propiedades_pregunta_cual():
    local = {**CASA, "id": 8, "codigo": "LOCAL-01", "titulo": "Local comercial", "tipo": "local"}
    servicio, llm, conversaciones, *_ = _armar([_texto("¿Por cuál propiedad nos escribe?")], CASA, local)
    servicio.procesar_turno(1)
    assert conversaciones.c["inmueble_id"] is None
    assert "Pregúntale con amabilidad cuál le interesa" in llm.systems[0] and "LOCAL-01" in llm.systems[0]


def test_la_ubicacion_sale_de_la_ficha_como_pin():
    servicio, _, _, mensajes, canal, *_ = _armar([
        _usa("enviar_ubicacion", {"codigo": "casa-gye-01"}),
        _texto("Le envié la ubicación. Queda frente al parque."),
    ])
    assert servicio.procesar_turno(1) == "Le envié la ubicación. Queda frente al parque."
    canal.enviar_ubicacion.assert_called_once_with("593990001101", -2.170998, -79.922359, "Casa en Guayaquil", "Av. Principal")
    assert any(f["tipo"] == "ubicacion" and "maps.google.com/?q=-2.170998,-79.922359" in f["contenido"] for f in mensajes.filas)


def test_solo_fotos_no_habla_de_videos_ni_de_cuantas():
    material = [{"url": f"https://x.supabase.co/{i}.jpg", "storage_path": f"i7/{i}.jpg"} for i in range(3)]
    servicio, *_ = _armar([_texto("ok")], material=material)
    resultado = servicio._herramientas.ejecutar("enviar_material", 1, {"codigo": "CASA-GYE-01"}, "x").contenido
    assert "«Le mandé las fotos»" in resultado and "video" not in resultado and "3" not in resultado


def test_fotos_sin_repetir():
    material = [{"url": "https://x.supabase.co/a.jpg", "storage_path": "i7/a.jpg"}, {"url": "https://x.supabase.co/b.mp4", "storage_path": "i7/b.mp4"}]
    servicio, _, _, mensajes, canal, *_ = _armar([
        _usa("enviar_material", {"codigo": "CASA-GYE-01"}), _texto("Listo, le mandé las fotos."),
    ], material=material)
    servicio.procesar_turno(1)
    canal.enviar_imagen.assert_called_once()
    canal.enviar_video.assert_called_once()
    herramientas = servicio._herramientas
    assert "Ya le enviaste antes las fotos y videos" in herramientas.ejecutar("enviar_material", 1, {"codigo": "CASA-GYE-01"}, "x").contenido


def test_manda_todo_el_material_de_una_vez_aunque_pase_el_tope_de_victoria():
    # Entrada 0.0.210: en una propiedad no hay tandas (el tope de «Material por envío», 12, es solo para los productos).
    material = [{"url": f"https://x.supabase.co/{i}.jpg", "storage_path": f"i7/{i}.jpg"} for i in range(30)]
    servicio, *_, canal, _, _ = _armar([
        _usa("enviar_material", {"codigo": "CASA-GYE-01"}), _texto("Listo, le mandé las fotos."),
    ], material=material)
    servicio.procesar_turno(1)
    assert canal.enviar_imagen.call_count == 30


def test_pedido_de_visita_no_confirma_y_avisa_por_telegram():
    servicio, _, _, _, _, telegram, visitas = _armar([
        _usa("solicitar_visita", {"codigo": "CASA-GYE-01", "preferencia": "el sábado a las 10", "nombre_cliente": "María", "personas": 2}),
        _texto("Perfecto, el propietario le confirma el horario en breve."),
    ])
    servicio.procesar_turno(1)
    assert visitas.filas[0]["estado"] == "solicitada" and visitas.filas[0]["preferencia_cliente"] == "el sábado a las 10"
    assert visitas.filas[0]["personas"] == 2 and visitas.filas[0]["creada_por"] == "asistente"
    titulo, detalle = telegram.notificar_aviso.call_args.args
    assert "Pedido de visita nuevo" in titulo and "el sábado a las 10" in detalle
    # Si cambia de idea, se actualiza la misma visita (no se crea otra).
    resultado = servicio._herramientas.ejecutar("solicitar_visita", 1, {"codigo": "CASA-GYE-01", "preferencia": "mejor el domingo"}, "y")
    assert len(visitas.filas) == 1 and visitas.filas[0]["preferencia_cliente"] == "mejor el domingo"
    assert "NO le des la hora como segura" in resultado.contenido and "sin prometer un tiempo" in resultado.contenido


def test_una_visita_confirmada_que_cambia_vuelve_a_por_confirmar():
    servicio, *_, visitas = _armar([_texto("ok")])
    visitas.filas.append({"id": 1, "estado": "confirmada", "fecha_hora": "x", "inmueble_codigo": "CASA-GYE-01"})
    servicio._herramientas.ejecutar("solicitar_visita", 1, {"codigo": "CASA-GYE-01", "preferencia": "el lunes"}, "z")
    assert visitas.filas[0]["estado"] == "solicitada" and visitas.filas[0]["fecha_hora"] is None


def test_una_propiedad_vendida_no_agenda():
    servicio, *_, visitas = _armar([_texto("ok")], {**CASA, "estado": "vendido"})
    resultado = servicio._herramientas.ejecutar("solicitar_visita", 1, {"codigo": "CASA-GYE-01", "preferencia": "hoy"}, "z")
    assert "no está disponible" in resultado.contenido and visitas.filas == []


def test_pasar_al_dueno_escala_en_silencio():
    # Pedido de Javier (2026-12-15): nada de «le paso con alguien»; el cliente no recibe despedida y la IA no vuelve a escribir.
    servicio, llm, conversaciones, mensajes, _, telegram, _ = _armar([
        _usa("pasar_al_dueno", {"motivo": "Pregunta si es un bot"}), _texto("Le escribe el propietario."),
    ])
    assert servicio.procesar_turno(1) == ""
    assert conversaciones.escaladas == [1] and len(llm.systems) == 1
    assert telegram.notificar_escalado.call_args.args[2] == "Pregunta si es un bot"
    assert all(f["rol"] != "bot" for f in mensajes.filas)


def test_codigo_inventado():
    servicio, *_ = _armar([_texto("ok")])
    assert "No encontré" in servicio._herramientas.ejecutar("enviar_ubicacion", 1, {"codigo": "NO-EXISTE"}, "z").contenido


def test_sin_texto_pasa_al_dueno_en_silencio():
    servicio, _, conversaciones, *_ = _armar([_texto("")])
    assert servicio.procesar_turno(1) == ""
    assert conversaciones.escaladas == [1]


def test_nada_sin_responder_no_hace_nada():
    servicio, llm, *_ = _armar([], historial=[
        {"id": 1, "rol": "cliente", "contenido": "Hola", "tipo": "texto", "creado_en": None},
        {"id": 2, "rol": "bot", "contenido": "Hola", "tipo": "texto", "creado_en": None},
    ])
    assert servicio.procesar_turno(1) == ""
    assert llm.systems == []


# -- Asistente de la casa (migración 049, entrada 0.0.205) ------------------------------------------------------------------

CASA_SAUCES = {
    **CASA, "mostrar_precio": True, "precio": Decimal("98000.00"), "precio_negociable": True,
    "mensaje_bienvenida": "{saludo}, estimado. La casa está en $98.000. Ubicación: {enlace}",
    "enlace_mapa": "https://maps.app.goo.gl/ejemplo", "contacto_ofertas": "mi papá, al 0990000000 (contesta pasado las 8 p. m.)",
    "telefono_llamadas": "0990000001",
}


class Interesados:
    def __init__(self):
        self.filas = []

    def registrar(self, inmueble_id, conversacion_id, contacto_id, tipo, detalle):
        self.filas.append((inmueble_id, conversacion_id, tipo, detalle))


def _armar_casa(respuestas, historial=None):
    servicio, llm, conversaciones, mensajes, canal, telegram, visitas = _armar(respuestas, CASA_SAUCES, historial=historial)
    servicio._herramientas._interesados = Interesados()
    return servicio, llm, conversaciones, mensajes, canal, telegram, visitas


def test_primer_contacto_manda_la_bienvenida_tal_cual_y_la_ia_no_agrega_nada():
    servicio, llm, _, mensajes, canal, *_ = _armar_casa([_texto("(nada)")])
    assert servicio.procesar_turno(1) == ""
    enviado = canal.enviar_texto.call_args.args[1]
    assert enviado.endswith(", estimado. La casa está en $98.000. Ubicación: https://maps.app.goo.gl/ejemplo")
    assert enviado.split(",")[0] in ("Buenos días", "Buenas tardes", "Buenas noches")
    assert [f["rol"] for f in mensajes.filas] == ["cliente", "bot"] and mensajes.filas[-1]["contenido"] == enviado


def test_primer_contacto_con_una_pregunta_extra_responde_aparte():
    servicio, _, _, mensajes, canal, *_ = _armar_casa([_texto("No incluye parqueo, pero hay parqueos privados cerca.")])
    assert servicio.procesar_turno(1) == "No incluye parqueo, pero hay parqueos privados cerca."
    assert canal.enviar_texto.call_count == 1  # la bienvenida; la respuesta la envía el worker
    assert [f["rol"] for f in mensajes.filas] == ["cliente", "bot", "bot"]


def test_despues_del_primer_mensaje_no_vuelve_a_mandar_la_bienvenida():
    historial = [
        {"id": 1, "rol": "cliente", "contenido": "Hola", "tipo": "texto", "creado_en": None},
        {"id": 2, "rol": "bot", "contenido": "bienvenida", "tipo": "texto", "creado_en": None},
        {"id": 3, "rol": "cliente", "contenido": "¿Tiene patio?", "tipo": "texto", "creado_en": None},
    ]
    servicio, _, _, _, canal, *_ = _armar_casa([_texto("Sí, el departamento de abajo tiene patio.")], historial=historial)
    servicio.procesar_turno(1)
    canal.enviar_texto.assert_not_called()


def test_la_regla_del_precio_lleva_las_ofertas_al_contacto():
    from src.routes.inmuebles.logica import precio_para_el_asistente

    texto = precio_para_el_asistente(CASA_SAUCES)
    assert "98,000" in texto
    assert "sí es negociable" in texto and "pasar_contacto_para_ofertas" in texto and "no opines sobre la cifra" in texto
    # Entrada 0.0.216: el contacto solo cuando quiere negociar, nunca si solo preguntó el precio.
    assert "NO ofrezcas ningún contacto" in texto


def test_el_contacto_se_presenta_como_el_dueno_y_sin_enumerar_temas():
    from src.routes.inmuebles.herramientas import instrucciones_del_contacto

    texto = instrucciones_del_contacto("mi papá, al 0990000000", CASA_SAUCES, "mi papá")
    assert "mi papá, el dueño de la casa" in texto and "CON su número" in texto
    assert "sí es negociable" in texto and "98,000" in texto
    assert "nunca «condiciones», «formas de pago»" in texto
    # Si el parámetro ya dice «el propietario», no se repite: «al dueño de la casa».
    assert "puede contactar al dueño de la casa" in instrucciones_del_contacto("x", CASA_SAUCES, "el propietario")
    # Precio oculto: el ejemplo no lo menciona.
    assert "98,000" not in instrucciones_del_contacto("x", {**CASA_SAUCES, "mostrar_precio": False}, "mi papá")


def test_una_oferta_pasa_el_contacto_anota_y_avisa():
    servicio, _, conversaciones, _, _, telegram, _ = _armar_casa([_texto("ok")])
    resultado = servicio._herramientas.ejecutar("pasar_contacto_para_ofertas", 1, {"codigo": "CASA-GYE-01", "detalle": "ofrece 70 mil"}, "o")
    assert "mi papá, al 0990000000" in resultado.contenido and "Si no le contesta" in resultado.contenido
    assert servicio._herramientas._interesados.filas == [(7, 1, "oferta", "ofrece 70 mil")]
    titulo, detalle = telegram.notificar_aviso.call_args.args
    assert "precio" in titulo and "ofrece 70 mil" in detalle
    assert conversaciones.escaladas == []  # no es un paso al dueño: el asistente sigue atendiendo


def test_financiamiento_se_anota_sin_avisar_y_corredor_avisa():
    servicio, _, _, _, _, telegram, _ = _armar_casa([_texto("ok")])
    h = servicio._herramientas
    assert "interesado con financiamiento" in h.ejecutar("anotar_interes", 1, {"codigo": "CASA-GYE-01", "tipo": "financiamiento", "detalle": "BIESS"}, "a").contenido
    telegram.notificar_aviso.assert_not_called()
    assert "no estamos interesados" in h.ejecutar("anotar_interes", 1, {"codigo": "CASA-GYE-01", "tipo": "corredor"}, "b").contenido
    assert "corredor" in telegram.notificar_aviso.call_args.args[0]
    assert [f[2] for f in h._interesados.filas] == ["financiamiento", "corredor"]


def test_pedir_llamar_da_el_telefono_de_la_ficha():
    servicio, *_ = _armar_casa([_texto("ok")])
    resultado = servicio._herramientas.ejecutar("dar_telefono_para_llamar", 1, {"codigo": "CASA-GYE-01"}, "l")
    assert "llame al 0990000001" in resultado.contenido and "por mensaje" in resultado.contenido


def test_dia_vago_queda_por_definir_y_cancelar_y_llegada_avisan():
    servicio, _, _, _, _, telegram, visitas = _armar_casa([_texto("ok")])
    h = servicio._herramientas
    r = h.ejecutar("solicitar_visita", 1, {"codigo": "CASA-GYE-01", "preferencia": "el fin de semana", "por_definir": True}, "v")
    assert visitas.filas[0]["estado"] == "por_definir" and "quedas atento a su confirmación" in r.contenido
    assert "por definir" in telegram.notificar_aviso.call_args.args[0]
    h.ejecutar("solicitar_visita", 1, {"codigo": "CASA-GYE-01", "preferencia": "sábado 20 a las 17:30"}, "v2")
    assert len(visitas.filas) == 1 and visitas.filas[0]["estado"] == "solicitada"
    h.ejecutar("avisar_llegada", 1, {"codigo": "CASA-GYE-01", "lo_que_dijo": "ya estoy afuera"}, "ll")
    assert visitas.filas[0]["llego_en"] is not None and "llegando" in telegram.notificar_aviso.call_args.args[0]
    h.ejecutar("cancelar_visita", 1, {"codigo": "CASA-GYE-01", "motivo": "le salió un viaje"}, "c")
    assert visitas.filas[0]["estado"] == "cancelada" and "cancelada" in telegram.notificar_aviso.call_args.args[0]
