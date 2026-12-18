"""
El asistente de inmuebles (módulo «Inmuebles», migración 037): contesta las conversaciones con `asistente = 'inmuebles'`.

Usa el MISMO motor que Victoria (lee el bloque de mensajes sin responder, entiende fotos y audios, guarda su respuesta y la
devuelve al worker para enviarla), pero con sus propias instrucciones y herramientas. No crea leads, no cotiza, no toca
Rocketfy: por eso hereda de VictoriaConversationService solo para reutilizar cómo se lee la conversación, y reemplaza el
turno completo.
"""
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.config.parametros import parametros
from src.integrations.llm.contratos import AdjuntoLLM, MensajeLLM
from src.integrations.llm.factory import get_llm_client
from src.routes.imagenes.logica import galeria_para_enviar
from src.routes.whatsapp.conversation_service import VictoriaConversationService, _fecha_legible_ecuador, armar_instrucciones
from src.routes.whatsapp.nombre_cliente import nombre_para_saludar

from .herramientas import HERRAMIENTAS_INMUEBLES, HerramientasInmuebles
from .logica import (
    ZONA_ECUADOR,
    bienvenida_para_enviar,
    catalogo_para_el_asistente,
    ficha_para_el_asistente,
    hora_legible,
    saludo_segun_hora,
    visitas_para_el_asistente,
)
from .repository import InmuebleRepository, MaterialInmuebleRepository, VisitaRepository

logger = logging.getLogger(__name__)

_RUTA_PLANTILLA = Path(__file__).with_name("asistente_prompt.txt")


def plantilla_del_asistente() -> str:
    return _RUTA_PLANTILLA.read_text(encoding="utf-8")


def presentacion(nombre: str, dueno: str, relacion: str = "") -> str:
    """Cómo se presenta: en primera persona, como quien atiende las propiedades (p. ej. «Javier Paguay, el hijo del dueño»)."""
    nombre = (nombre or "").strip()
    relacion = (relacion or "").strip()
    if relacion.lower() in ("ninguna", "ninguno", "-"):
        relacion = ""
    if nombre and nombre.lower() not in ("sin nombre", "ninguno", "-"):
        quien = f"{nombre}, {relacion}" if relacion else nombre
        return (
            f"Eres {quien}, y escribes en primera persona, como esa persona: atiendes los mensajes sobre la propiedad de {dueno}. "
            f"Si el cliente pregunta con quién habla, di: «{quien}»."
        )
    return f"Atiendes los mensajes de {dueno} sobre sus propiedades. No te presentas con un nombre ni con un cargo."


# Lo que responde la IA cuando la bienvenida ya respondió todo (no se le manda nada más al cliente).
SIN_RESPUESTA = "(nada)"


class AsistenteInmueblesService(VictoriaConversationService):
    def __init__(
        self,
        llm_client=None,
        conversacion_repo=None,
        mensaje_repo=None,
        ejecutor: Optional[HerramientasInmuebles] = None,
        inmuebles: Optional[InmuebleRepository] = None,
        material: Optional[MaterialInmuebleRepository] = None,
        visitas: Optional[VisitaRepository] = None,
        max_turnos_herramientas: Optional[int] = None,
        max_mensajes_historial: Optional[int] = None,
        canales=None,
        transcriptor=None,
    ):
        super().__init__(
            llm_client=llm_client,
            conversacion_repo=conversacion_repo,
            mensaje_repo=mensaje_repo,
            max_turnos_herramientas=max_turnos_herramientas,
            max_mensajes_historial=max_mensajes_historial,
            canales=canales,
            transcriptor=transcriptor,
            ejecutor_herramientas=object(),  # no se usa: este asistente tiene sus propias herramientas
        )
        self._inmuebles = inmuebles or InmuebleRepository()
        self._material = material or MaterialInmuebleRepository()
        self._visitas = visitas or VisitaRepository()
        self._herramientas = ejecutor or HerramientasInmuebles(
            inmuebles=self._inmuebles, material=self._material, visitas=self._visitas,
            conversaciones=self._conversaciones, mensajes=self._mensajes, canales=canales,
        )

    # -- contexto ---------------------------------------------------------------------------------------------------------

    def _contexto_inmueble(self, conversacion: dict) -> str:
        """La ficha de la propiedad de la que se habla. Si todavía no se sabe y hay UNA sola disponible, es esa; si hay varias,
        la lista corta para preguntarle al cliente cuál le interesa."""
        inmueble = self._inmuebles.obtener(conversacion["inmueble_id"]) if conversacion.get("inmueble_id") else None
        if inmueble is None:
            activos = self._inmuebles.listar_activos()
            if len(activos) == 1:
                inmueble = activos[0]
                self._conversaciones.fijar_asistente(conversacion["id"], "inmuebles", inmueble["id"])
            else:
                return (
                    "Todavía no se sabe por cuál propiedad escribe. Pregúntale con amabilidad cuál le interesa (por la zona o el "
                    "tipo) y usa su código en las herramientas. Propiedades disponibles:\n" + catalogo_para_el_asistente(activos)
                )
        return ficha_para_el_asistente(inmueble, galeria_para_enviar(self._material.listar(inmueble["id"])))

    def _contexto_cliente(self, conversacion: dict) -> str:
        # El nombre del perfil de WhatsApp puede ser un apodo, un negocio o un emoji (entrada 0.0.208): lo que claramente no
        # es un nombre se descarta en el código; lo dudoso lo decide la IA con la regla de abajo.
        nombre = nombre_para_saludar(conversacion.get("contacto_nombre") or conversacion.get("nombre_perfil"))
        lineas = [
            f"- Nombre de su perfil de WhatsApp: {nombre} (úsalo solo si parece el nombre de una persona; si parece un apodo, "
            "un negocio o no estás seguro, no lo uses)"
            if nombre
            else "- Nombre: no lo sabes todavía (no lo inventes; pregúntalo solo cuando haga falta, p. ej. al anotar la visita)"
        ]
        lineas.append("- Pedidos de visita:\n" + visitas_para_el_asistente(self._visitas.de_conversacion(conversacion["id"])))
        return "\n".join(lineas)

    # -- turno ------------------------------------------------------------------------------------------------------------

    def procesar_turno(self, conversacion_id: int, mensaje_cliente: Optional[str] = None) -> str:
        """Responde lo que el cliente escribió. Devuelve el texto a enviar, o "" si no hay nada que enviar: nada sin responder,
        la bienvenida ya respondió todo, o la conversación pasó al dueño (eso es EN SILENCIO: el cliente no recibe despedida)."""
        filas = self._mensajes.obtener_por_conversacion(conversacion_id)
        historial_filas, pendientes = self._separar_sin_responder(filas)
        adjuntos: List[AdjuntoLLM] = []
        conversacion = self._conversaciones.obtener_por_id(conversacion_id)
        if pendientes:
            texto_cliente, adjuntos = self._preparar_mensaje_del_cliente(conversacion, pendientes)
        elif not filas and mensaje_cliente:
            texto_cliente = mensaje_cliente
        else:
            return ""

        dueno = parametros.valor("inmuebles.como_llamar_al_dueno")
        contexto_inmueble = self._contexto_inmueble(conversacion)  # puede fijar la propiedad en la conversación
        conversacion = self._conversaciones.obtener_por_id(conversacion_id) or conversacion
        ahora = datetime.now(ZONA_ECUADOR)

        # Primer contacto: el mensaje fijo de bienvenida de la ficha, tal cual (migración 049). La IA solo agrega lo que falte.
        if not any(f["rol"] in ("bot", "dueno") for f in filas):
            inmueble = self._inmuebles.obtener(conversacion["inmueble_id"]) if conversacion.get("inmueble_id") else None
            bienvenida = bienvenida_para_enviar(inmueble, ahora) if inmueble else None
            if bienvenida and self._herramientas.enviar_bienvenida(conversacion_id, bienvenida):
                texto_cliente += (
                    "\n\n[Nota del sistema, no la menciones: ya le enviaste este mensaje de bienvenida, no lo repitas: «"
                    + bienvenida + "». Si el cliente preguntó algo que esa bienvenida no responde, respóndelo en un mensaje "
                    f"corto. Si no queda nada por responder, escribe exactamente {SIN_RESPUESTA}]"
                )

        system = armar_instrucciones(
            plantilla_del_asistente(),
            presentacion=presentacion(
                parametros.valor("inmuebles.nombre_asistente"), dueno, parametros.valor("inmuebles.relacion_con_el_dueno")
            ),
            dueno=dueno,
            contexto_inmueble=contexto_inmueble,
            contexto_lead_actual=self._contexto_cliente(conversacion),
            fecha_actual=f"{_fecha_legible_ecuador()}, {hora_legible(ahora)}",
            saludo_ahora=saludo_segun_hora(ahora),
        )
        llm = self._llm_fijo or get_llm_client()
        max_turnos = self._max_turnos_fijo if self._max_turnos_fijo is not None else parametros.valor("bot.max_turnos_herramientas")
        max_historial = (
            self._max_historial_fijo if self._max_historial_fijo is not None else parametros.valor("bot.max_mensajes_historial")
        )
        mensajes: List[MensajeLLM] = self._construir_historial(historial_filas, max_historial)
        mensajes.append(MensajeLLM(rol="user", texto=texto_cliente, adjuntos=adjuntos))

        partes: List[str] = []
        for _ in range(max_turnos):
            respuesta = llm.generar_respuesta(system=system, mensajes=mensajes, herramientas=HERRAMIENTAS_INMUEBLES)
            partes.append(respuesta.texto)
            if respuesta.razon_de_parada in ("fin", "limite_alcanzado"):
                break
            # Igual que Victoria: lo escrito antes de usar una herramienta no le llega al cliente (ver _texto_para_el_cliente).
            mensajes.append(MensajeLLM(rol="assistant", texto="", llamadas_herramientas=respuesta.llamadas_herramientas))
            resultados = []
            for llamada in respuesta.llamadas_herramientas:
                resultados.append(self._herramientas.ejecutar(llamada.nombre, conversacion_id, llamada.entrada, llamada.id))
                if llamada.nombre == "pasar_al_dueno":
                    # En silencio (pedido de Javier, 2026-12-15): no hay despedida ni «le paso con alguien».
                    return ""
            mensajes.append(MensajeLLM(rol="user", resultados_herramientas=resultados))
        else:
            logger.warning("El asistente de inmuebles dio demasiadas vueltas -- pasa al dueño", extra={"conversacion_id": conversacion_id})
            self._herramientas.ejecutar(
                "pasar_al_dueno", conversacion_id, {"motivo": "El asistente se trabó: dio demasiadas vueltas sin resolver"}, "limite-interno"
            )
            return ""

        texto_final = self._texto_para_el_cliente(partes)
        if texto_final.strip().strip(".").lower() in (SIN_RESPUESTA, SIN_RESPUESTA.strip("()")):
            return ""  # la bienvenida ya respondió todo (y quedó guardada después de los mensajes del cliente)
        if not texto_final:
            self._herramientas.ejecutar(
                "pasar_al_dueno", conversacion_id, {"motivo": "El asistente no supo qué responder"}, "sin-texto-interno"
            )
            return ""
        self._guardar_respuesta(conversacion_id, texto_final, ultima_leida=filas[-1] if filas else None)
        return texto_final
