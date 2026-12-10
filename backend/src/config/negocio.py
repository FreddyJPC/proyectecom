"""
El nombre del negocio, que antes estaba escrito en el código («AzoShop») (fase F4, multiempresa paso 1; migración 045).

Lo usan Victoria (sus instrucciones dicen `{nombre_negocio}`), el redactor de fichas, el texto del envío gratis y la página
«Sigue tu pedido». Se cambia desde el panel (Parámetros → Tu negocio y tu equipo) y vive en la tabla `empresas`.

Se recuerda 30 s en memoria y se olvida al guardarlo desde el panel, igual que los parámetros. Nunca deja a Victoria sin
texto: si la base no contesta se sigue con el último nombre leído y, si nunca se pudo leer, con «nuestra tienda».
"""
import logging
import threading
import time
from typing import Callable, Optional

from src.config.acceso import EMPRESA_PRINCIPAL

logger = logging.getLogger(__name__)

NOMBRE_DE_RESPALDO = "nuestra tienda"


class DatosDelNegocio:
    def __init__(
        self,
        repo=None,
        reloj: Callable[[], float] = time.monotonic,
        ttl_segundos: float = 30.0,
        reintento_segundos: float = 10.0,
    ):
        self._repo = repo
        self._reloj = reloj
        self._ttl = ttl_segundos
        self._reintento = reintento_segundos
        self._lock = threading.Lock()
        self._nombre: Optional[str] = None
        self._vence = 0.0

    def nombre(self) -> str:
        ahora = self._reloj()
        with self._lock:
            if self._nombre is not None and ahora < self._vence:
                return self._nombre
            try:
                empresa = self._repositorio().empresa(EMPRESA_PRINCIPAL)
                self._nombre = (empresa or {}).get("nombre") or self._nombre or NOMBRE_DE_RESPALDO
                self._vence = ahora + self._ttl
            except Exception:
                logger.exception("No se pudo leer el nombre del negocio; se usa el último conocido")
                self._nombre = self._nombre or NOMBRE_DE_RESPALDO
                self._vence = ahora + self._reintento
            return self._nombre

    def invalidar(self) -> None:
        with self._lock:
            self._nombre = None
            self._vence = 0.0

    def _repositorio(self):
        if self._repo is None:
            from src.routes.equipo.repository import EquipoRepository

            self._repo = EquipoRepository()
        return self._repo


# Instancia única del proceso.
negocio = DatosDelNegocio()
