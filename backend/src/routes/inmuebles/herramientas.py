"""
Herramientas del asistente de inmuebles (módulo «Inmuebles», migraciones 037 y 049). El asistente INFORMA, atiende interesados y
organiza visitas; no vende, no negocia, no crea pedidos ni toca Rocketfy. Todo tema de dinero va a quien negocia (el contacto de
la ficha) y todo lo que necesita a una persona pasa al dueño EN SILENCIO (docs/PLAN_ASISTENTE_CASA.md).

Todo dato que sale hacia el cliente (coordenadas, URLs de fotos) sale de la base, nunca de lo que escriba el modelo: el modelo
solo dice QUÉ propiedad (por su código) y QUÉ quiere hacer.
"""
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from src.config.parametros import parametros
from src.integrations.canales import etiqueta_de_cliente, get_registro_canales
from src.integrations.llm.contratos import HerramientaLLM, ResultadoHerramienta
from src.routes.imagenes.logica import PREFIJO_FOTO, PREFIJO_VIDEO, TIPO_VIDEO, galeria_para_enviar
from src.routes.whatsapp.repository import ConversacionRepository, MensajeRepository

from .logica import coordenadas, dinero, enlace_mapa, presentar_al_dueno, que_material, ubicacion_corta
from .repository import InmuebleRepository, InteresadoRepository, MaterialInmuebleRepository, VisitaRepository

logger = logging.getLogger(__name__)

PREFIJO_UBICACION = "[Ubicación enviada — "

_CODIGO = {"type": "string", "description": "El código de la propiedad (aparece en su ficha o en la lista de propiedades)."}

HERRAMIENTAS_INMUEBLES: List[HerramientaLLM] = [
    HerramientaLLM(
        nombre="enviar_ubicacion",
        descripcion=(
            "Envía al cliente la ubicación de la propiedad como un pin de WhatsApp que se abre en su mapa. Úsala cuando pregunte "
            "dónde queda, cómo llegar o pida la ubicación. Después dile en una frase la referencia para llegar."
        ),
        parametros={"type": "object", "properties": {"codigo": _CODIGO}, "required": ["codigo"]},
    ),
    HerramientaLLM(
        nombre="enviar_material",
        descripcion=(
            "Envía al cliente las fotos y videos de la propiedad, en el orden de su galería y sin repetir lo que ya se le mandó. "
            "Úsala cuando pida fotos, videos o «ver la casa»."
        ),
        parametros={"type": "object", "properties": {"codigo": _CODIGO}, "required": ["codigo"]},
    ),
    HerramientaLLM(
        nombre="solicitar_visita",
        descripcion=(
            "Registra que el cliente QUIERE visitar la propiedad. NO la confirma: la confirma quien enseña la propiedad y luego se "
            "le avisa al cliente. Úsala cuando ya aceptó un día y una hora (o la hora concreta que le propusiste), o con "
            "por_definir=true cuando quedó en avisar qué día y a qué hora («el fin de semana», «entre lunes y martes»). Si cambia "
            "de día u hora, úsala otra vez: se actualiza."
        ),
        parametros={
            "type": "object",
            "properties": {
                "codigo": _CODIGO,
                "nombre_cliente": {"type": "string", "description": "Su nombre, si lo dijo."},
                "preferencia": {
                    "type": "string",
                    "description": "El día y la hora acordados («sábado 20 a las 5:30 p. m.»), o lo que dijo si quedó por definir («el fin de semana»).",
                },
                "por_definir": {
                    "type": "boolean",
                    "description": "true si el cliente todavía no dijo un día y una hora concretos y quedó en confirmar.",
                },
                "personas": {"type": "integer", "description": "Cuántas personas irían, si lo dijo."},
                "nota": {"type": "string", "description": "Algo útil para el dueño (p. ej. «viene con su arquitecto»)."},
            },
            "required": ["codigo", "preferencia"],
        },
    ),
    HerramientaLLM(
        nombre="cancelar_visita",
        descripcion="El cliente ya no puede ir o cancela la visita que había pedido. Avisa al dueño.",
        parametros={
            "type": "object",
            "properties": {"codigo": _CODIGO, "motivo": {"type": "string", "description": "Lo que dijo el cliente, en una frase."}},
            "required": ["codigo"],
        },
    ),
    HerramientaLLM(
        nombre="avisar_llegada",
        descripcion=(
            "El cliente escribe que ya está llegando o que ya llegó a la visita. Avisa al dueño de inmediato para que salgan a "
            "recibirlo."
        ),
        parametros={
            "type": "object",
            "properties": {"codigo": _CODIGO, "lo_que_dijo": {"type": "string", "description": "Lo que escribió el cliente."}},
            "required": ["codigo"],
        },
    ),
    HerramientaLLM(
        nombre="pasar_contacto_para_ofertas",
        descripcion=(
            "SOLO cuando el cliente quiere negociar: hace una oferta o da una cifra, pregunta si es negociable o cuál es lo "
            "último, o quiere hablar del precio, de una reserva o de cómo se paga. Te da el contacto del dueño y cómo pasárselo "
            "(siempre con su número). NO la uses si solo preguntó cuánto cuesta. Tú nunca opinas sobre la cifra."
        ),
        parametros={
            "type": "object",
            "properties": {
                "codigo": _CODIGO,
                "detalle": {"type": "string", "description": "Lo que propuso o preguntó el cliente («ofrece 70 mil», «pregunta si es lo último»)."},
            },
            "required": ["codigo"],
        },
    ),
    HerramientaLLM(
        nombre="anotar_interes",
        descripcion=(
            "Anota a un cliente que pregunta por financiamiento (BIESS, crédito hipotecario, crédito de banco, pagos a plazos) o a "
            "un corredor, agente o inmobiliaria que ofrece vender la propiedad. Te dice qué responder."
        ),
        parametros={
            "type": "object",
            "properties": {
                "codigo": _CODIGO,
                "tipo": {"type": "string", "enum": ["financiamiento", "corredor"]},
                "detalle": {"type": "string", "description": "Lo que dijo, en una frase («pregunta si acepta BIESS»)."},
            },
            "required": ["codigo", "tipo"],
        },
    ),
    HerramientaLLM(
        nombre="dar_telefono_para_llamar",
        descripcion="SOLO si el cliente pide llamar o que le llamen: te da el número al que puede llamar.",
        parametros={"type": "object", "properties": {"codigo": _CODIGO}, "required": ["codigo"]},
    ),
    HerramientaLLM(
        nombre="pasar_al_dueno",
        descripcion=(
            "Pasa la conversación al dueño EN SILENCIO: él la sigue. Úsala cuando el cliente pregunte algo que no está en la ficha, "
            "se queje, pregunte o insinúe que le responde un bot o un sistema, o cuando no entiendas qué quiere después de dos "
            "intentos. Después NO le escribes nada al cliente."
        ),
        parametros={
            "type": "object",
            "properties": {
                "motivo": {"type": "string", "description": "Qué necesita el cliente, en una frase, para que el dueño lo entienda sin leer todo."},
            },
            "required": ["motivo"],
        },
    ),
]


def instrucciones_del_contacto(contacto: str, inmueble: dict, dueno: str) -> str:
    """Cómo pasarle al cliente el contacto de quien negocia (entrada 0.0.216, con las palabras de Freddy): siempre como el dueño,
    siempre con el número, sin enumerar temas («condiciones», «formas de pago») y sin opinar sobre ninguna cifra."""
    quien = presentar_al_dueno(dueno, inmueble)
    ejemplo = ""
    if inmueble.get("mostrar_precio") and inmueble.get("precio") is not None:
        ejemplo = f"Yo solo le podría indicar el precio publicado, {dinero(inmueble['precio'])}"
        ejemplo += ", pero sí es negociable. " if inmueble.get("precio_negociable") is True else ". "
    contactar_a = f"al {quien[3:]}" if quien.startswith("el ") else f"a {quien}"
    ejemplo += f"Si gusta hablar de precios, puede contactar {contactar_a}; con él puede hablar de esos temas. Le dejo su número: …"
    return (
        f"Pásale este contacto CON su número, tal cual: «{contacto}». Preséntalo siempre como {quien} y aclara que tú solo "
        "respondes dudas y pasas información. Di en general que con él puede hablar de esos temas: no enumeres temas (nunca "
        "«condiciones», «formas de pago» ni «ofertas»). No opines sobre ninguna cifra. Si no le contesta, que te avise para "
        f"indicarle que está intentando comunicarse. Ejemplo del tono (con tus palabras, sin repetir lo ya dicho): «{ejemplo}»"
    )


class HerramientasInmuebles:
    """Ejecuta las herramientas del asistente de inmuebles. Cada una devuelve un texto PARA EL MODELO (qué pasó y qué decirle
    al cliente); ninguna lanza: un fallo se le explica para que responda con naturalidad."""

    def __init__(
        self,
        inmuebles: Optional[InmuebleRepository] = None,
        material: Optional[MaterialInmuebleRepository] = None,
        visitas: Optional[VisitaRepository] = None,
        conversaciones: Optional[ConversacionRepository] = None,
        mensajes: Optional[MensajeRepository] = None,
        canales=None,
        telegram=None,
        interesados: Optional[InteresadoRepository] = None,
    ):
        self._inmuebles = inmuebles or InmuebleRepository()
        self._material = material or MaterialInmuebleRepository()
        self._visitas = visitas or VisitaRepository()
        self._conversaciones = conversaciones or ConversacionRepository()
        self._mensajes = mensajes or MensajeRepository()
        self._canales_fijo = canales
        self._telegram_fijo = telegram
        self._interesados = interesados or InteresadoRepository()
        self._manejadores: Dict[str, Callable[[int, dict], str]] = {
            "enviar_ubicacion": self._enviar_ubicacion,
            "enviar_material": self._enviar_material,
            "solicitar_visita": self._solicitar_visita,
            "pasar_al_dueno": self._pasar_al_dueno,
            "cancelar_visita": self._cancelar_visita,
            "avisar_llegada": self._avisar_llegada,
            "pasar_contacto_para_ofertas": self._pasar_contacto_para_ofertas,
            "anotar_interes": self._anotar_interes,
            "dar_telefono_para_llamar": self._dar_telefono_para_llamar,
        }

    # -- infraestructura --------------------------------------------------------------------------------------------------

    def _canales(self):
        if self._canales_fijo is None:
            self._canales_fijo = get_registro_canales()
        return self._canales_fijo

    def _telegram(self):
        if self._telegram_fijo is None:
            from src.integrations.telegram import get_telegram_notifier  # perezoso: no se arma si no hace falta

            self._telegram_fijo = get_telegram_notifier()
        return self._telegram_fijo

    def ejecutar(self, nombre: str, conversacion_id: int, entrada: dict, id_llamada: str) -> ResultadoHerramienta:
        manejador = self._manejadores.get(nombre)
        if manejador is None:
            contenido = f"Herramienta desconocida: {nombre}."
        else:
            try:
                contenido = manejador(conversacion_id, entrada or {})
            except Exception:
                logger.exception("Falló la herramienta %s del asistente de inmuebles", nombre, extra={"conversacion_id": conversacion_id})
                contenido = (
                    "No se pudo completar en este momento. Dile al cliente con naturalidad que en un momento le ayudas con eso, "
                    "y usa pasar_al_dueno si es importante."
                )
        return ResultadoHerramienta(id_llamada=id_llamada, contenido=contenido)

    def enviar_bienvenida(self, conversacion_id: int, texto: str) -> bool:
        """El mensaje fijo de bienvenida (lo escribió el dueño): lo manda el CÓDIGO tal cual, no la IA. True si salió."""
        conversacion = self._conversaciones.obtener_por_id(conversacion_id)
        try:
            self._canales().para_conversacion(conversacion).enviar_texto(conversacion["id_externo"], texto)
        except Exception:
            logger.warning("No se pudo enviar la bienvenida", exc_info=True, extra={"conversacion_id": conversacion_id})
            return False
        self._mensajes.crear(conversacion_id=conversacion_id, rol="bot", contenido=texto, tipo="texto", wamid=None)
        return True

    def _propiedad(self, conversacion_id: int, entrada: dict) -> Optional[dict]:
        """La propiedad por su código; y queda anotada en la conversación (así el resto de la charla ya sabe de cuál se habla)."""
        codigo = str(entrada.get("codigo") or "").strip()
        inmueble = self._inmuebles.obtener_por_codigo(codigo) if codigo else None
        if inmueble is None:
            return None
        conversacion = self._conversaciones.obtener_por_id(conversacion_id)
        if conversacion and conversacion.get("inmueble_id") != inmueble["id"]:
            self._conversaciones.fijar_asistente(conversacion_id, "inmuebles", inmueble["id"])
        return inmueble

    @staticmethod
    def _no_encontrada() -> str:
        return "No encontré una propiedad con ese código. Revisa la lista de propiedades disponibles y usa el código exacto."

    # -- herramientas -----------------------------------------------------------------------------------------------------

    def _enviar_ubicacion(self, conversacion_id: int, entrada: dict) -> str:
        inmueble = self._propiedad(conversacion_id, entrada)
        if inmueble is None:
            return self._no_encontrada()
        punto = coordenadas(inmueble)
        if punto is None:
            referencia = inmueble.get("referencia_llegada") or inmueble.get("direccion") or ubicacion_corta(inmueble)
            return (
                "Esta propiedad no tiene la ubicación en el mapa. "
                + (f"Dale esta referencia: {referencia}. " if referencia else "")
                + "Si el cliente necesita el punto exacto, usa pasar_al_dueno."
            )
        conversacion = self._conversaciones.obtener_por_id(conversacion_id)
        try:
            self._canales().para_conversacion(conversacion).enviar_ubicacion(
                conversacion["id_externo"], punto[0], punto[1], inmueble["titulo"],
                inmueble.get("direccion") or ubicacion_corta(inmueble) or None,
            )
        except Exception:
            logger.warning("No se pudo enviar la ubicación", exc_info=True, extra={"conversacion_id": conversacion_id})
            return "No se pudo enviar la ubicación en este momento. Dale la referencia para llegar con palabras."
        self._mensajes.crear(
            conversacion_id=conversacion_id, rol="bot", contenido=f"{PREFIJO_UBICACION}{enlace_mapa(inmueble)}]", tipo="ubicacion",
            wamid=None,
        )
        referencia = inmueble.get("referencia_llegada")
        return "Ya le enviaste la ubicación. " + (
            f"Dile en una frase cómo llegar: {referencia}." if referencia else "Dile que ahí puede ver cómo llegar."
        )

    def _enviar_material(self, conversacion_id: int, entrada: dict) -> str:
        inmueble = self._propiedad(conversacion_id, entrada)
        if inmueble is None:
            return self._no_encontrada()
        galeria = galeria_para_enviar(self._material.listar(inmueble["id"]))
        if not galeria:
            return "Esta propiedad todavía no tiene fotos ni videos. Díselo con naturalidad y descríbela con su ficha; no prometas fotos."
        ya_enviadas = self._mensajes.contar_fotos(conversacion_id, inmueble["codigo"])
        pendientes = galeria[ya_enviadas:]
        if not pendientes:
            return (
                f"Ya le enviaste antes {que_material(galeria)} de esta propiedad: no lo repitas. Ofrécele la ubicación o una visita."
            )
        # Entrada 0.0.210 (pedido de Freddy): en una propiedad se manda TODO el material que falta de una vez, sin tandas
        # (el tope de «Material por envío» es para los productos de Victoria).
        tanda = pendientes
        conversacion = self._conversaciones.obtener_por_id(conversacion_id)
        canal = self._canales().para_conversacion(conversacion)
        enviadas = 0
        for posicion, archivo in enumerate(tanda):
            es_video = archivo["tipo"] == TIPO_VIDEO
            descripcion = inmueble["titulo"] if ya_enviadas + posicion == 0 else None
            try:
                if es_video:
                    canal.enviar_video(conversacion["id_externo"], archivo["url"], descripcion)
                else:
                    canal.enviar_imagen(conversacion["id_externo"], archivo["url"], descripcion)
            except Exception:
                logger.warning("No se pudo enviar el material", exc_info=True, extra={"conversacion_id": conversacion_id})
                break
            self._mensajes.crear(
                conversacion_id=conversacion_id, rol="bot",
                contenido=f"{PREFIJO_VIDEO if es_video else PREFIJO_FOTO}{inmueble['titulo']} ({inmueble['codigo']})",
                tipo=TIPO_VIDEO if es_video else "imagen", wamid=None,
                media_url=archivo["url"],  # para ver en el panel QUÉ foto salió (migración 039)
            )
            enviadas += 1
        if not enviadas:
            return "No se pudieron enviar las fotos en este momento. Díselo con naturalidad y descríbela con su ficha."
        quedan = len(galeria) - ya_enviadas - enviadas
        resto = " No se pudo mandar todo: si quiere ver más, vuelve a usar esta herramienta." if quedan > 0 else ""
        # Entrada 0.0.216 (pedido de Freddy): al cliente solo «Le mandé las fotos» (o «fotos y videos» si de verdad fueron
        # videos): sin números y sin hablar de lo que no hay.
        lo_enviado = que_material(tanda[:enviadas])
        return (
            f"Ya le enviaste {lo_enviado}. Dile solo «Le mandé {lo_enviado}» (o algo parecido), sin decir cuántas son ni "
            f"mencionar lo que no hay.{resto}"
        )

    def _solicitar_visita(self, conversacion_id: int, entrada: dict) -> str:
        inmueble = self._propiedad(conversacion_id, entrada)
        if inmueble is None:
            return self._no_encontrada()
        if inmueble.get("estado") != "activo":
            return "Esta propiedad no está disponible para visitas. Díselo con amabilidad y usa pasar_al_dueno si insiste."
        preferencia = str(entrada.get("preferencia") or "").strip()[:300]
        if not preferencia:
            return "Falta saber qué día y hora prefiere el cliente. Pregúntaselo antes de registrar la visita."
        # Migración 049: «el fin de semana le visito» queda esperando que el cliente confirme día y hora.
        estado_nuevo = "por_definir" if entrada.get("por_definir") is True else "solicitada"
        personas = entrada.get("personas")
        personas = int(personas) if isinstance(personas, (int, float)) and 1 <= int(personas) <= 50 else None
        nombre = (str(entrada.get("nombre_cliente") or "").strip() or None)
        nota = (str(entrada.get("nota") or "").strip()[:500] or None)
        conversacion = self._conversaciones.obtener_por_id(conversacion_id)

        abierta = self._visitas.abierta_de(conversacion_id, inmueble["id"])
        if abierta is not None and abierta["estado"] == "confirmada":
            # Ya estaba confirmada y el cliente quiere otro horario: vuelve a quedar por confirmar, con lo nuevo que pidió.
            visita = self._visitas.actualizar(abierta["id"], {
                "estado": estado_nuevo, "preferencia_cliente": preferencia, "fecha_hora": None, "confirmada_en": None,
                **({"nombre_cliente": nombre} if nombre else {}), **({"personas": personas} if personas else {}),
                **({"notas": nota} if nota else {}),
            })
            cambio = True
        elif abierta is not None:
            visita = self._visitas.actualizar(abierta["id"], {
                "estado": estado_nuevo, "preferencia_cliente": preferencia,
                **({"nombre_cliente": nombre} if nombre else {}), **({"personas": personas} if personas else {}),
                **({"notas": nota} if nota else {}),
            })
            cambio = True
        else:
            visita = self._visitas.crear({
                "inmueble_id": inmueble["id"], "conversacion_id": conversacion_id, "contacto_id": conversacion.get("contacto_id"),
                "nombre_cliente": nombre or conversacion.get("contacto_nombre") or conversacion.get("nombre_perfil"),
                "telefono": conversacion.get("telefono"), "estado": estado_nuevo, "preferencia_cliente": preferencia,
                "personas": personas, "notas": nota, "creada_por": "asistente",
            })
            cambio = False
        self._avisar_visita(conversacion, inmueble, visita, cambio)
        if estado_nuevo == "por_definir":
            return (
                "Anotado: queda esperando que el cliente confirme. Dile que está bien, que quedas atento a su confirmación: que te "
                "avise qué día y a qué hora y le agendas. No le propongas tú un día."
            )
        return (
            "Pedido de visita registrado. Dile que le confirmas apenas te respondan (sin prometer un tiempo) y que, si tiene algún "
            "cambio, te avise por aquí. NO le des la hora como segura."
        )

    def _avisar_visita(self, conversacion: dict, inmueble: dict, visita: dict, cambio: bool) -> None:
        try:
            cliente = etiqueta_de_cliente(conversacion.get("canal"), conversacion.get("id_externo"), conversacion.get("telefono"))
            if visita.get("estado") == "por_definir":
                titulo = "🗓️ Visita por definir (el cliente quedó en confirmar)"
            else:
                titulo = "🗓️ Cambio en un pedido de visita" if cambio else "🗓️ Pedido de visita nuevo"
            detalle = (
                f"Propiedad: {inmueble['titulo']} ({inmueble['codigo']})\n"
                f"Cliente: {visita.get('nombre_cliente') or 'sin nombre'} · {cliente}\n"
                f"Prefiere: {visita.get('preferencia_cliente')}\n"
                + (f"Personas: {visita['personas']}\n" if visita.get("personas") else "")
                + (f"Nota: {visita['notas']}\n" if visita.get("notas") else "")
                + "Confírmala en la app (Agenda de visitas)."
            )
            self._telegram().notificar_aviso(titulo, detalle)
        except Exception:
            logger.exception("No se pudo avisar por Telegram del pedido de visita")

    def _pasar_al_dueno(self, conversacion_id: int, entrada: dict) -> str:
        motivo = str(entrada.get("motivo") or "El cliente necesita atención del propietario").strip()[:300]
        conversacion = self._conversaciones.obtener_por_id(conversacion_id)
        self._conversaciones.marcar_escalada(conversacion_id)
        try:
            inmueble = self._inmuebles.obtener(conversacion["inmueble_id"]) if conversacion.get("inmueble_id") else None
            origen = f"Propiedad: {inmueble['titulo']} ({inmueble['codigo']})" if inmueble else "Inmuebles"
            self._telegram().notificar_escalado(
                conversacion_id,
                etiqueta_de_cliente(conversacion.get("canal"), conversacion.get("id_externo"), conversacion.get("telefono")),
                motivo,
                origen=origen,
            )
        except Exception:
            logger.exception("No se pudo avisar por Telegram del paso al propietario")
        # En silencio (pedido de Javier, 2026-12-15): el cliente no recibe «le paso con alguien»; el dueño sigue la conversación.
        return "Listo: el dueño ya tiene la conversación y la sigue él. NO le escribas nada más al cliente."

    # -- migración 049: visitas, dinero, interesados y llamadas ---------------------------------------------------------------

    def _visita_abierta(self, conversacion_id: int, entrada: dict):
        inmueble = self._propiedad(conversacion_id, entrada)
        if inmueble is None:
            conversacion = self._conversaciones.obtener_por_id(conversacion_id) or {}
            inmueble = self._inmuebles.obtener(conversacion["inmueble_id"]) if conversacion.get("inmueble_id") else None
        if inmueble is None:
            return None, None
        return inmueble, self._visitas.abierta_de(conversacion_id, inmueble["id"])

    def _cliente(self, conversacion: dict) -> str:
        return etiqueta_de_cliente(conversacion.get("canal"), conversacion.get("id_externo"), conversacion.get("telefono"))

    def _aviso(self, titulo: str, detalle: str) -> None:
        try:
            self._telegram().notificar_aviso(titulo, detalle)
        except Exception:
            logger.exception("No se pudo avisar por Telegram (%s)", titulo)

    def _cancelar_visita(self, conversacion_id: int, entrada: dict) -> str:
        inmueble, visita = self._visita_abierta(conversacion_id, entrada)
        if visita is None:
            return "No hay una visita pendiente de este cliente. Respóndele con naturalidad."
        motivo = (str(entrada.get("motivo") or "").strip()[:300] or "El cliente canceló por WhatsApp")
        self._visitas.actualizar(visita["id"], {"estado": "cancelada", "motivo_cancelacion": motivo})
        conversacion = self._conversaciones.obtener_por_id(conversacion_id) or {}
        self._aviso(
            "❌ Visita cancelada por el cliente",
            f"Propiedad: {inmueble['titulo']} ({inmueble['codigo']})\nCliente: {visita.get('nombre_cliente') or 'sin nombre'} · "
            f"{self._cliente(conversacion)}\nMotivo: {motivo}",
        )
        return "Anotado. Dile que no hay problema y que, si más adelante quiere verla, le avise por aquí."

    def _avisar_llegada(self, conversacion_id: int, entrada: dict) -> str:
        inmueble, visita = self._visita_abierta(conversacion_id, entrada)
        conversacion = self._conversaciones.obtener_por_id(conversacion_id) or {}
        if visita is not None:
            self._visitas.actualizar(visita["id"], {"llego_en": datetime.now(timezone.utc)})
        dicho = str(entrada.get("lo_que_dijo") or "").strip()[:200]
        titulo_propiedad = f"{inmueble['titulo']} ({inmueble['codigo']})" if inmueble else "una propiedad"
        nombre = (visita or {}).get("nombre_cliente") or conversacion.get("contacto_nombre") or conversacion.get("nombre_perfil")
        self._aviso(
            "🚶 ¡El cliente está llegando a la visita!",
            f"Propiedad: {titulo_propiedad}\nCliente: {nombre or 'sin nombre'} · {self._cliente(conversacion)}"
            + (f"\nDijo: «{dicho}»" if dicho else "") + "\nAvisa para que salgan a recibirlo.",
        )
        return "Ya avisaste. Dile que perfecto, que ya le avisas a tu primo para que salga a recibirle (o «recibirla» si es mujer)."

    def _registrar(self, inmueble: dict, conversacion_id: int, tipo: str, detalle: Optional[str]) -> dict:
        conversacion = self._conversaciones.obtener_por_id(conversacion_id) or {}
        try:
            self._interesados.registrar(inmueble["id"], conversacion_id, conversacion.get("contacto_id"), tipo, detalle)
        except Exception:
            logger.exception("No se pudo anotar al interesado (%s)", tipo, extra={"conversacion_id": conversacion_id})
        return conversacion

    def _pasar_contacto_para_ofertas(self, conversacion_id: int, entrada: dict) -> str:
        inmueble = self._propiedad(conversacion_id, entrada)
        if inmueble is None:
            return self._no_encontrada()
        contacto = (inmueble.get("contacto_ofertas") or "").strip()
        if not contacto:
            return "Para este tema no hay un contacto en la ficha: usa pasar_al_dueno."
        detalle = str(entrada.get("detalle") or "").strip()[:300] or None
        conversacion = self._registrar(inmueble, conversacion_id, "oferta", detalle)
        self._aviso(
            "💰 Un interesado pidió hablar de precio",
            f"Propiedad: {inmueble['titulo']} ({inmueble['codigo']})\nCliente: "
            f"{conversacion.get('contacto_nombre') or conversacion.get('nombre_perfil') or 'sin nombre'} · {self._cliente(conversacion)}"
            + (f"\nDijo: {detalle}" if detalle else "") + "\nSe le pasó el contacto para negociar.",
        )
        return instrucciones_del_contacto(contacto, inmueble, parametros.valor("inmuebles.como_llamar_al_dueno"))

    def _anotar_interes(self, conversacion_id: int, entrada: dict) -> str:
        inmueble = self._propiedad(conversacion_id, entrada)
        if inmueble is None:
            return self._no_encontrada()
        tipo = entrada.get("tipo")
        if tipo not in ("financiamiento", "corredor"):
            return "tipo debe ser «financiamiento» o «corredor»."
        detalle = str(entrada.get("detalle") or "").strip()[:300] or None
        conversacion = self._registrar(inmueble, conversacion_id, tipo, detalle)
        if tipo == "corredor":
            self._aviso(
                "🏢 Un corredor o inmobiliaria escribió",
                f"Propiedad: {inmueble['titulo']} ({inmueble['codigo']})\nContacto: {self._cliente(conversacion)}"
                + (f"\nDijo: {detalle}" if detalle else ""),
            )
            return (
                "Anotado. Respóndele con amabilidad que por el momento no estamos interesados y que, si en el futuro lo "
                "necesitamos, nos contactamos. Sigue las preguntas frecuentes de la ficha si dicen algo más."
            )
        return (
            "Anotado como interesado con financiamiento. Respóndele lo que dicen las preguntas frecuentes de la ficha sobre "
            "financiamiento; si no dicen nada, usa pasar_al_dueno."
        )

    def _dar_telefono_para_llamar(self, conversacion_id: int, entrada: dict) -> str:
        inmueble = self._propiedad(conversacion_id, entrada)
        if inmueble is None:
            return self._no_encontrada()
        telefono = (inmueble.get("telefono_llamadas") or "").strip()
        if not telefono:
            return "No hay un número para llamadas en la ficha: dile que por aquí con gusto le responde todo por mensaje."
        self._registrar(inmueble, conversacion_id, "llamada", None)
        return (
            "Dile que por aquí, por mensaje, con gusto le respondes todo; y que si necesita llamar, a este número no se puede: que "
            f"llame al {telefono}."
        )
