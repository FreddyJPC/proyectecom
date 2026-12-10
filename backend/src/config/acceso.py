"""
Quién entra al panel y qué puede hacer cada uno (fase F4, multiempresa paso 1; cierra el pendiente #65; migración 045).

Antes entraba CUALQUIER cuenta válida de Supabase Auth y todas podían todo. Ahora, además de iniciar sesión, la cuenta tiene
que estar en `usuarios_empresa` con un rol:

  dueno    todo, como hasta hoy.
  asesor   atiende clientes: conversaciones, leads, pedidos, gestión, la agenda de visitas y los casos de Victoria. NO cambia
           precios, catálogo, parámetros, instrucciones de Victoria, cuentas para transferir, Meta, el negocio ni el equipo.
  lectura  solo mira: ningún cambio.

Todos los roles pueden MIRAR todo, salvo la lista del equipo (son correos de personas: solo la ve el dueño).

Las reglas del asesor son una lista de lo PERMITIDO, no de lo prohibido: una ruta nueva queda solo para el dueño hasta que
alguien la agregue aquí a propósito (y su test lo dice). Así un cambio futuro nunca le abre algo sin querer.

El acceso de cada cuenta se recuerda 30 s en memoria (un solo worker, como los parámetros) y se olvida al instante cuando el
dueño cambia el equipo desde el panel.
"""
import re
import threading
import time
from dataclasses import dataclass
from typing import Callable, Dict, Optional, Tuple

ROL_DUENO = "dueno"
ROL_ASESOR = "asesor"
ROL_LECTURA = "lectura"
ROLES = (ROL_DUENO, ROL_ASESOR, ROL_LECTURA)
NOMBRES_DE_ROL = {ROL_DUENO: "Dueño", ROL_ASESOR: "Asesor", ROL_LECTURA: "Solo lectura"}

# Hoy hay un solo negocio (paso 1). El paso 2 sacará la empresa de cada petición.
EMPRESA_PRINCIPAL = 1

_METODOS_DE_LECTURA = ("GET", "HEAD", "OPTIONS")

# Lo que un asesor SÍ puede cambiar: atender a los clientes.
_ESCRITURAS_DEL_ASESOR = tuple(
    re.compile(patron)
    for patron in (
        r"^/conversaciones/\d+/(archivo|continuar|datos-envio|foto|material|mensajes|notas|pedido-rocketfy|reactivar|tomar)$",
        r"^/contactos/\d+/no-contactar$",
        r"^/leads/\d+$",
        r"^/gestion/\d+/atender$",
        r"^/pedidos$",
        r"^/pedidos/\d+$",
        r"^/pedidos/\d+/rechazar$",
        r"^/visitas$",
        r"^/visitas/\d+/(avisar|confirmar|estado|notas)$",
        r"^/aprendizaje/\d+$",
        r"^/inmuebles/conversaciones/\d+/asistente$",
    )
)

# Lo único que solo el dueño puede MIRAR.
_LECTURAS_SOLO_DEL_DUENO = (re.compile(r"^/equipo(/|$)"),)

MENSAJE_SOLO_LECTURA = "Tu cuenta es de solo lectura: puedes mirar, pero no cambiar nada. Si hace falta, pídeselo al dueño."
MENSAJE_SOLO_DUENO = "Esto solo lo puede cambiar el dueño del negocio."
MENSAJE_EQUIPO_SOLO_DUENO = "Solo el dueño del negocio puede ver y cambiar el equipo."
MENSAJE_SIN_ACCESO = "Tu cuenta no tiene acceso a este panel. Pídele al dueño del negocio que te lo dé."

_UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


@dataclass(frozen=True)
class Membresia:
    """El acceso de una cuenta: a qué negocio entra y con qué rol."""

    usuario_id: str
    empresa_id: int
    empresa_nombre: str
    rol: str

    @property
    def es_dueno(self) -> bool:
        return self.rol == ROL_DUENO


def motivo_de_rechazo(rol: str, metodo: str, ruta: str) -> Optional[str]:
    """None si el rol puede hacer esa petición; si no, el mensaje para la persona. Regla pura (sin base): la usa el login de
    `app.py` en cada petición del panel."""
    if rol == ROL_DUENO:
        return None
    if metodo.upper() in _METODOS_DE_LECTURA:
        if any(p.match(ruta) for p in _LECTURAS_SOLO_DEL_DUENO):
            return MENSAJE_EQUIPO_SOLO_DUENO
        return None
    if rol == ROL_ASESOR and any(p.match(ruta) for p in _ESCRITURAS_DEL_ASESOR):
        return None
    if rol == ROL_ASESOR:
        return MENSAJE_EQUIPO_SOLO_DUENO if any(p.match(ruta) for p in _LECTURAS_SOLO_DEL_DUENO) else MENSAJE_SOLO_DUENO
    # «lectura» o un rol que no se conoce (la base no lo permite, pero si pasara: no cambia nada).
    return MENSAJE_SOLO_LECTURA


def es_uuid(texto: object) -> bool:
    return isinstance(texto, str) and bool(_UUID.match(texto))


class Accesos:
    """El acceso de cada cuenta, recordado `ttl_segundos`. Un error de la base SE PROPAGA: quien llama responde «no se pudo
    comprobar tu acceso» (nunca deja pasar a alguien porque la base no contestó)."""

    def __init__(self, repo=None, reloj: Callable[[], float] = time.monotonic, ttl_segundos: float = 30.0):
        self._repo = repo
        self._reloj = reloj
        self._ttl = ttl_segundos
        self._lock = threading.Lock()
        self._memoria: Dict[str, Tuple[float, Optional[Membresia]]] = {}

    def de(self, usuario_id: Optional[str]) -> Optional[Membresia]:
        if not es_uuid(usuario_id):
            return None
        ahora = self._reloj()
        with self._lock:
            guardado = self._memoria.get(usuario_id)
            if guardado is not None and ahora < guardado[0]:
                return guardado[1]
        fila = self._repositorio().membresia(usuario_id)
        membresia = (
            Membresia(usuario_id=usuario_id, empresa_id=fila["empresa_id"], empresa_nombre=fila["empresa_nombre"], rol=fila["rol"])
            if fila
            else None
        )
        with self._lock:
            self._memoria[usuario_id] = (ahora + self._ttl, membresia)
        return membresia

    def olvidar(self) -> None:
        with self._lock:
            self._memoria.clear()

    def _repositorio(self):
        if self._repo is None:
            from src.routes.equipo.repository import EquipoRepository

            self._repo = EquipoRepository()
        return self._repo


# Instancia única del proceso.
accesos = Accesos()
