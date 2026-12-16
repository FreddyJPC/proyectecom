"""
Reglas puras del seguimiento automático (docs/PLAN_LEADS_CRM.md §6): cuándo es el momento de escribirle a un cliente, en qué
horario y cuántos mensajes caben hoy. Sin base de datos ni parámetros: todo entra como valor y sale como valor, para poder
probarlo a fondo.

Las dos formas de escribir, según la regla de WhatsApp (ver routes/anuncios/ventana.py):
- EMPUJÓN: texto libre. Solo se puede dentro de las 24 h siguientes al último mensaje del cliente (gratis).
- PLANTILLA: mensaje aprobado por Meta. Lo único que se puede enviar pasadas las 24 h.
"""
import re
from datetime import datetime, timedelta, timezone

TIPO_EMPUJON = "empujon"
TIPO_PLANTILLA = "plantilla"

HORAS_VENTANA_DE_SERVICIO = 24
# El empujón se deja de enviar una hora antes de que se cierre la ventana: un envío que cae justo en el cierre puede fallar.
MARGEN_ANTES_DEL_CIERRE_HORAS = 1
# La ventana gratuita de anuncio dura hasta 7 días desde que respondimos: pasados ~9 días del último mensaje del cliente ya no
# puede estar abierta (la respuesta nuestra fue como mucho un día después de su último mensaje). Solo acota la búsqueda; la
# decisión exacta la toma `ventana_gratuita`.
DIAS_MAXIMOS_DESDE_EL_ULTIMO_MENSAJE = 9

# Ecuador no tiene horario de verano: un desfase fijo de UTC-5 basta (igual que el resto del sistema).
ZONA_ECUADOR = timezone(timedelta(hours=-5))

_NOMBRE_DE_PLANTILLA = re.compile(r"^[a-z0-9_]{1,100}$")


def hora_de_ecuador(ahora: datetime) -> int:
    return ahora.astimezone(ZONA_ECUADOR).hour


def dentro_del_horario(ahora: datetime, desde: int, hasta: int) -> bool:
    """¿Es hora de escribir? `desde` y `hasta` son horas de Ecuador (hasta no incluida). Si el rango está al revés o vacío (un
    parámetro mal puesto), NO se escribe: ante la duda, el sistema calla."""
    if desde >= hasta:
        return False
    return desde <= hora_de_ecuador(ahora) < hasta


def inicio_del_dia_de_ecuador(ahora: datetime) -> datetime:
    """Las 00:00 de Ecuador del día de `ahora`, en UTC: desde ahí se cuenta el tope diario."""
    local = ahora.astimezone(ZONA_ECUADOR).replace(hour=0, minute=0, second=0, microsecond=0)
    return local.astimezone(timezone.utc)


def horas_de_silencio(ultimo_mensaje_del_cliente: datetime, ahora: datetime) -> float:
    return (ahora - ultimo_mensaje_del_cliente).total_seconds() / 3600


def es_momento_del_empujon(ultimo_mensaje_del_cliente: datetime, ahora: datetime, horas_de_espera: int) -> bool:
    """¿Ya pasó el tiempo de espera y todavía queda ventana de 24 h (con su margen) para escribir texto libre?"""
    horas = horas_de_silencio(ultimo_mensaje_del_cliente, ahora)
    return horas_de_espera <= horas <= HORAS_VENTANA_DE_SERVICIO - MARGEN_ANTES_DEL_CIERRE_HORAS


def es_momento_de_la_plantilla(ultimo_mensaje_del_cliente: datetime, ahora: datetime) -> bool:
    """La plantilla solo se usa cuando la ventana de 24 h ya se cerró (dentro de ella basta el texto libre, que es gratis)."""
    return horas_de_silencio(ultimo_mensaje_del_cliente, ahora) > HORAS_VENTANA_DE_SERVICIO


def nombre_de_plantilla_valido(nombre: str) -> bool:
    """Meta solo admite minúsculas, números y guion bajo en el nombre de una plantilla."""
    return bool(_NOMBRE_DE_PLANTILLA.match(nombre or ""))


def cupo_restante(tope_diario: int, enviados_hoy: int) -> int:
    return max(0, tope_diario - enviados_hoy)


# ------------------------------------------------------------------ Recordatorios de la casa (entrada 0.0.214)
TIPO_CASA_VISITA = "casa_visita"
TIPO_CASA_SIN_RESPUESTA = "casa_sin_respuesta"
TIPOS_CASA = (TIPO_CASA_VISITA, TIPO_CASA_SIN_RESPUESTA)
# Si las horas de espera caen de madrugada, se busca un momento ANTES dentro del horario, pero nunca antes de esto: un recordatorio
# a las pocas horas de la última conversación ya no es un recordatorio.
HORAS_MINIMAS_DEL_RECORDATORIO = 12


def _en_horario_casa(momento: datetime, inicio: int, fin: int) -> bool:
    from src.routes.inmuebles.logica import en_horario  # perezoso: reglas puras sin cargar el módulo al importar

    return en_horario(momento.astimezone(ZONA_ECUADOR).hour, inicio, fin)


def momento_del_recordatorio(ultimo_mensaje_del_cliente: datetime, horas: int, inicio: int, fin: int):
    """Desde cuándo se le puede mandar el recordatorio de la casa (o None si no hay un momento razonable).

    Lo normal: `horas` después de su último mensaje. Si ese momento cae fuera del horario del asistente (de madrugada), el
    primero dentro del horario mientras siga abierta la ventana de 24 h (con su margen); y si la ventana se cierra antes, la
    ÚLTIMA hora del horario anterior (p. ej. de 0:00 a 0:59 si atiende hasta la 1:00), para no perder el mensaje gratuito.
    La tarea corre cada 30 minutos: por eso se apunta a una hora entera dentro del horario, no a su último minuto."""
    desde = ultimo_mensaje_del_cliente + timedelta(hours=horas)
    hasta = ultimo_mensaje_del_cliente + timedelta(hours=HORAS_VENTANA_DE_SERVICIO - MARGEN_ANTES_DEL_CIERRE_HORAS)
    if desde > hasta:
        return None
    # El primer momento dentro del horario, desde `desde`, en pasos de 30 minutos (tan fino como la tarea).
    paso = timedelta(minutes=30)
    # Tiene que quedar al menos una corrida (30 min) antes de que se cierre la ventana.
    momento = desde
    while momento + paso <= hasta:
        if _en_horario_casa(momento, inicio, fin):
            return momento
        momento += paso
    # La ventana se cierra de madrugada: se adelanta a la última hora del horario, antes de `desde`.
    minimo = ultimo_mensaje_del_cliente + timedelta(hours=HORAS_MINIMAS_DEL_RECORDATORIO)
    momento = desde - paso
    while momento >= minimo:
        if _en_horario_casa(momento, inicio, fin):
            return max(minimo, momento - timedelta(minutes=30))
        momento -= paso
    return None


def es_momento_del_recordatorio(ultimo_mensaje_del_cliente: datetime, ahora: datetime, horas: int, inicio: int, fin: int) -> bool:
    """¿Toca ahora? Ya llegó su momento, todavía queda ventana de 24 h (con margen) y estamos dentro del horario."""
    momento = momento_del_recordatorio(ultimo_mensaje_del_cliente, horas, inicio, fin)
    if momento is None or ahora < momento:
        return False
    if horas_de_silencio(ultimo_mensaje_del_cliente, ahora) > HORAS_VENTANA_DE_SERVICIO - MARGEN_ANTES_DEL_CIERRE_HORAS:
        return False
    return _en_horario_casa(ahora, inicio, fin)
