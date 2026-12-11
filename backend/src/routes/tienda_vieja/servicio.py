"""Traer productos de la tienda vieja al panel (fase F2, migración 046). Las reglas de qué se puede traer están en `logica.py`.

Traer un producto = crearlo como producto PROPIO en borrador, con el mismo camino que «Nuevo producto propio» del panel
(`ProductosBotService.crear_propio`): Victoria y la web no lo ven hasta que el dueño ponga costo, stock y entregas y lo
publique. Las fotos las copia el panel al bucket con la sesión del dueño (como cuando sube una foto), porque el servidor no
tiene permiso de escribir en el bucket.
"""
from typing import Any, Dict, List, Optional

from src.routes.categorias.repository import CategoriaRepository
from src.routes.productos_bot.schemas import MAX_DESCRIPCION, MAX_NOMBRE, MAX_VARIANTES
from src.routes.productos_bot.services import ProductosBotService

from .logica import NIVEL_BLOQUEADO, NIVEL_REVISAR, categoria_sugerida, descripcion_de, precio_de, revisar_marca, texto_de_variantes
from .repository import TiendaViejaRepository

# Lo que se dice del tiempo de entrega hasta que el dueño lo cambie: nada que no se pueda cumplir.
TIEMPO_ENTREGA_INICIAL = "Te confirmamos el tiempo de entrega por WhatsApp según tu ciudad."
ESTADOS = ("pendiente", "importado", "descartado")


class TiendaViejaError(Exception):
    """Un pedido que no se puede cumplir, con un mensaje para el dueño."""

    def __init__(self, mensaje: str, status: int = 422):
        super().__init__(mensaje)
        self.status = status


def _a_dict(fila: Dict[str, Any]) -> Dict[str, Any]:
    nivel, motivo = revisar_marca(fila["nombre"])
    variantes = list(fila.get("variantes") or [])
    precio = precio_de(variantes)
    return {
        "id": fila["id"],
        "nombre": fila["nombre"],
        "descripcion": fila.get("descripcion") or "",
        "categorias": list(fila.get("categorias") or []),
        "variantes": texto_de_variantes(variantes),
        "precio": f"{precio:.2f}" if precio is not None else None,
        "fotos": list(fila.get("fotos") or []),
        "estado": fila["estado"],
        "marca": nivel,
        "motivo": motivo,
        "productoSku": fila.get("producto_sku"),
        "productoNombre": fila.get("producto_nombre"),
        "productoEstado": fila.get("producto_estado"),
        "actualizadoEn": fila["actualizado_en"].isoformat() if fila.get("actualizado_en") else None,
        "actualizadoPor": fila.get("actualizado_por"),
    }


class TiendaViejaServicio:
    def __init__(self, repo=None, productos=None, categorias=None):
        self._repo = repo or TiendaViejaRepository()
        self._productos = productos or ProductosBotService()
        self._categorias = categorias or CategoriaRepository()

    def listar(self) -> List[Dict[str, Any]]:
        return [_a_dict(f) for f in self._repo.listar()]

    def _obtener(self, fila_id: int) -> Dict[str, Any]:
        fila = self._repo.obtener(fila_id)
        if fila is None:
            raise TiendaViejaError("Ese producto no está en la copia de la tienda vieja.", 404)
        return fila

    def importar(self, fila_id: int, confirmo_original: bool, usuario: Optional[str]) -> Dict[str, Any]:
        fila = self._obtener(fila_id)
        if fila["estado"] != "pendiente":
            raise TiendaViejaError(
                "Ese producto ya está en el panel." if fila["estado"] == "importado" else "Ese producto está descartado: recupéralo primero.",
                409,
            )
        nivel, motivo = revisar_marca(fila["nombre"])
        if nivel == NIVEL_BLOQUEADO:
            raise TiendaViejaError(motivo)
        if nivel == NIVEL_REVISAR and not confirmo_original:
            raise TiendaViejaError("Confirma que el producto es original y que las fotos son tuyas o del proveedor.")

        variantes = list(fila.get("variantes") or [])
        precio = precio_de(variantes)
        if precio is None:
            raise TiendaViejaError("Ese producto no tenía precio en la tienda vieja: créalo a mano desde «Nuevo producto propio».")

        # Primero se aparta la fila (si dos clics llegan a la vez, solo uno crea el producto) y después se crea.
        if not self._repo.cambiar_estado(fila_id, "pendiente", "importado", usuario):
            raise TiendaViejaError("Ese producto ya está en el panel.", 409)
        datos = {
            "nombre": fila["nombre"].strip()[:MAX_NOMBRE],
            "descripcion": descripcion_de(fila["nombre"], fila.get("descripcion"))[:MAX_DESCRIPCION],
            "precio": precio,
            "variantes": texto_de_variantes(variantes, MAX_VARIANTES),
            "tiempo_entrega": TIEMPO_ENTREGA_INICIAL,
            "metodos_pago_aceptados": "contraentrega, transferencia",
            "preguntas_frecuentes": None,
            "temas_no_responder": None,
            "max_unidades_por_pedido": 1,
            "categoria_id": categoria_sugerida(list(fila.get("categorias") or []), self._categorias.listar()),
            "costo_propio": None,
            # El stock de la tienda vieja era de relleno: entra en 0 y el dueño pone el real antes de publicar.
            "controla_stock": True,
            "stock_ultimo": 0,
            "envio_incluido": True,
            "costo_flete_estimado": None,
        }
        try:
            detalle = self._productos.crear_propio(datos, [], usuario)
        except Exception:
            self._repo.cambiar_estado(fila_id, "importado", "pendiente", usuario)
            raise
        self._repo.anotar_producto(fila_id, detalle.sku)
        return {"sku": detalle.sku, "fotos": list(fila.get("fotos") or []), "fila": _a_dict(self._obtener(fila_id))}

    def descartar(self, fila_id: int, usuario: Optional[str]) -> Dict[str, Any]:
        self._obtener(fila_id)
        if not self._repo.cambiar_estado(fila_id, "pendiente", "descartado", usuario):
            raise TiendaViejaError("Solo se descarta un producto que todavía no se trajo.", 409)
        return _a_dict(self._obtener(fila_id))

    def recuperar(self, fila_id: int, usuario: Optional[str]) -> Dict[str, Any]:
        self._obtener(fila_id)
        if not self._repo.cambiar_estado(fila_id, "descartado", "pendiente", usuario):
            raise TiendaViejaError("Solo se recupera un producto descartado.", 409)
        return _a_dict(self._obtener(fila_id))
