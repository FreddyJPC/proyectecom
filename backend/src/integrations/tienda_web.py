"""
Aviso a la tienda web (azoshopec.com) de que el catálogo cambió (fase F1).

La tienda guarda sus páginas en la caché de Vercel y las vuelve a generar solo cuando hace falta: así una visita no le
pega al backend, donde también viven Victoria y los trabajos automáticos (un solo proceso). Cuando el dueño cambia algo
que se ve en la web (un producto, su foto, una categoría, una oferta), el backend le avisa a la tienda con
`POST <TIENDA_WEB_REVALIDAR_URL>` y la clave `TIENDA_WEB_REVALIDAR_SECRETO`, y la tienda regenera sus páginas. Como
respaldo, la tienda también se regenera sola cada pocos minutos: si el aviso falla, el cambio igual llega.

- Sin las dos variables no hace nada. Hoy solo está el secreto: la URL se pone al cambiar el dominio de la tienda (#107).
- Nunca frena ni rompe la petición que lo dispara: se envía en un hilo aparte, con tiempo límite, y un error solo queda
  en el log.
- Varios cambios seguidos (guardar varios campos de una ficha, subir tres fotos) se juntan en UN aviso: el primero lo
  programa para dentro de `ESPERA_ANTES_DE_AVISAR` segundos y los que llegan mientras tanto quedan cubiertos por ese mismo.
"""
import logging
import os
import re
import threading
from typing import Callable, Optional

import requests

logger = logging.getLogger(__name__)

VARIABLE_URL = "TIENDA_WEB_REVALIDAR_URL"
VARIABLE_SECRETO = "TIENDA_WEB_REVALIDAR_SECRETO"
ESPERA_ANTES_DE_AVISAR = 3.0  # segundos
TIEMPO_LIMITE = 5.0  # segundos

_candado = threading.Lock()
_pendiente = False


def _configuracion() -> Optional[tuple]:
    url = (os.getenv(VARIABLE_URL) or "").strip()
    secreto = (os.getenv(VARIABLE_SECRETO) or "").strip()
    if not url or not secreto or not url.startswith("https://"):
        return None
    return url, secreto


def _enviar(url: str, secreto: str) -> None:
    try:
        respuesta = requests.post(
            url,
            json={"etiquetas": ["catalogo"]},
            headers={"Authorization": f"Bearer {secreto}"},
            timeout=TIEMPO_LIMITE,
        )
        if respuesta.status_code >= 300:
            logger.warning("La tienda web no aceptó el aviso de cambio (HTTP %s)", respuesta.status_code)
    except requests.RequestException:
        logger.warning("No se pudo avisar a la tienda web del cambio en el catálogo", exc_info=True)


def _programar(tarea: Callable[[], None]) -> None:
    temporizador = threading.Timer(ESPERA_ANTES_DE_AVISAR, tarea)
    temporizador.daemon = True
    temporizador.name = "aviso-tienda-web"
    temporizador.start()


def avisar_cambio_en_catalogo(programar: Callable[[Callable[[], None]], None] = _programar) -> bool:
    """Pide a la tienda que regenere sus páginas. Devuelve True si programó un aviso nuevo (False: sin configurar, o ya
    había uno en camino que cubre este cambio). `programar` existe para las pruebas (corren el envío al instante)."""
    global _pendiente
    configuracion = _configuracion()
    if configuracion is None:
        return False
    with _candado:
        if _pendiente:
            return False
        _pendiente = True
    url, secreto = configuracion

    def _tarea() -> None:
        global _pendiente
        # Se libera ANTES de enviar: un cambio que llegue mientras se envía programa otro aviso y no se pierde.
        with _candado:
            _pendiente = False
        _enviar(url, secreto)

    programar(_tarea)
    return True


# ---------------------------------------------------------------------------
# Enlace «Seguir mi pedido» (fase F3)
# ---------------------------------------------------------------------------
VARIABLE_URL_TIENDA = "TIENDA_WEB_URL"
_PATRON_CODIGO = re.compile(r"^[a-z0-9]{16,40}$")


def enlace_de_seguimiento(codigo: Optional[str]) -> Optional[str]:
    """El enlace privado que el dueño le manda al cliente para ver su pedido: `<TIENDA_WEB_URL>/seguimiento/<código>`.

    None mientras `TIENDA_WEB_URL` no esté puesta (o no empiece con https://): así el panel no ofrece un enlace que el cliente
    no podría abrir. Se pone al cambiar el dominio de la tienda (#107), junto con `TIENDA_WEB_REVALIDAR_URL`."""
    base = (os.getenv(VARIABLE_URL_TIENDA) or "").strip().rstrip("/")
    if not base.startswith("https://") or not codigo or not _PATRON_CODIGO.match(codigo):
        return None
    return f"{base}/seguimiento/{codigo}"


def reiniciar() -> None:
    """Olvida el aviso en camino (solo para las pruebas)."""
    global _pendiente
    with _candado:
        _pendiente = False
