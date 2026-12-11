"""
La API pública de la tienda web (fase F1): arma lo que ve el cliente en azoshopec.com.

Tres reglas:
1. **Lista blanca.** Cada respuesta se arma campo por campo aquí. Nada se copia de la fila de la base: así una columna
   nueva (o interna, como el costo) nunca se cuela a la web por accidente. Un test lo vigila.
2. **El mismo precio que Victoria.** El precio por transferencia y el «precio por cantidad» salen de las mismas reglas
   (`precios/reglas.py`) y con los mismos criterios que `whatsapp/tools.py::reglas_para_victoria`: la web y el bot nunca
   dicen dos precios distintos.
3. **No molestar a Victoria.** El backend es un solo proceso con el bot y los trabajos automáticos. Cada respuesta se
   recuerda `CACHE_SEGUNDOS` en memoria (se olvida antes si el dueño cambia algo en el panel) y, si aun así llegan
   demasiadas consultas nuevas en un minuto, se responde «intenta en un momento» en vez de cargar la base.
"""
import logging
import re
import threading
import time
from collections import deque
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Callable, Deque, Dict, List, Optional

from src.config.negocio import negocio
from src.routes.imagenes.logica import TIPO_VIDEO, tipo_de
from src.routes.precios.reglas import dinero, precio_transferencia
from src.routes.precios.repository import PreciosRepository, vigente
from src.routes.productos_bot.verificacion import metodos_de_pago
from src.routes.ventas.origen import controla_su_stock, es_de_cierre_manual

from .repository import ORDENES, PublicoRepository
from .seguimiento import armar_seguimiento, vencido
from .slug import es_slug_valido, mensaje_whatsapp

logger = logging.getLogger(__name__)

CACHE_SEGUNDOS = 60
MAX_CONSULTAS_NUEVAS_POR_MINUTO = 120
POR_PAGINA_DEFECTO = 24
MAX_POR_PAGINA = 48
MAX_PAGINA = 500
MAX_TEXTO_BUSQUEDA = 60
# «Seguir mi pedido» (F3): su propia memoria corta y su propio tope, para que nadie pueda llenar la del catálogo probando
# códigos ni al revés. El estado de un envío no cambia cada segundo: medio minuto de memoria basta.
SEGUNDOS_SEGUIMIENTO = 30
MAX_SEGUIMIENTOS_NUEVOS_POR_MINUTO = 60
PATRON_CODIGO_SEGUIMIENTO = re.compile(r"^[a-z0-9]{16,40}$")
PATRON_ID_VIEJO = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


class ProductoNoPublicado(Exception):
    """No existe, o no está a la vista en la web (interruptor apagado, borrador, pausado o archivado)."""


class PedidoNoEncontrado(Exception):
    """Ese enlace de seguimiento no existe o ya venció. Se responde igual en los dos casos."""


class ConsultaInvalida(ValueError):
    pass


class DemasiadasConsultas(Exception):
    """Se pasó el tope de consultas nuevas por minuto: la tienda reintenta y mientras tanto sirve lo que ya tenía."""


# ---------------------------------------------------------------------------
# Memoria corta (caché) y tope de consultas
# ---------------------------------------------------------------------------
class MemoriaPublica:
    def __init__(self, segundos: float = CACHE_SEGUNDOS, tope_por_minuto: int = MAX_CONSULTAS_NUEVAS_POR_MINUTO):
        self._segundos = segundos
        self._tope = tope_por_minuto
        self._candado = threading.Lock()
        self._datos: Dict[str, tuple] = {}
        self._consultas: Deque[float] = deque()

    def obtener(self, clave: str, calcular: Callable[[], Any]) -> Any:
        ahora = time.monotonic()
        with self._candado:
            guardado = self._datos.get(clave)
            if guardado is not None and guardado[0] > ahora:
                return guardado[1]
            while self._consultas and ahora - self._consultas[0] > 60:
                self._consultas.popleft()
            if len(self._consultas) >= self._tope:
                raise DemasiadasConsultas()
            self._consultas.append(ahora)
        valor = calcular()  # fuera del candado: una consulta lenta no frena a las que ya están en memoria
        with self._candado:
            self._datos[clave] = (time.monotonic() + self._segundos, valor)
            if len(self._datos) > 500:  # búsquedas distintas: se descartan las que ya vencieron
                self._datos = {k: v for k, v in self._datos.items() if v[0] > time.monotonic()}
        return valor

    def invalidar(self) -> None:
        with self._candado:
            self._datos.clear()

    def reiniciar(self) -> None:
        """Olvida todo, también el conteo de consultas (solo para las pruebas)."""
        with self._candado:
            self._datos.clear()
            self._consultas.clear()


memoria_publica = MemoriaPublica()
memoria_seguimiento = MemoriaPublica(segundos=SEGUNDOS_SEGUIMIENTO, tope_por_minuto=MAX_SEGUIMIENTOS_NUEVOS_POR_MINUTO)


# ---------------------------------------------------------------------------
# Ayudas
# ---------------------------------------------------------------------------
def _texto_dinero(valor: Optional[Decimal]) -> Optional[str]:
    return f"{valor:.2f}" if valor is not None else None


def _iso(valor) -> Optional[str]:
    return valor.isoformat() if isinstance(valor, datetime) else None


def agotado(fila: Dict[str, Any]) -> bool:
    """¿Se muestra «Agotado»? Si el sistema ya lo marcó agotado, o si su stock conocido llegó a 0. Un producto propio sin
    control de stock nunca se agota por número; uno de Rocketfy usa el último stock que dio Rocketfy."""
    if fila.get("estado") == "agotado":
        return True
    stock = fila.get("stock_ultimo")
    if stock is None:
        return False
    if es_de_cierre_manual(fila):
        return controla_su_stock(fila) and stock <= 0
    return stock <= 0


def _galeria(imagenes: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    return [
        {"url": i["url"], "tipo": tipo_de(i.get("storage_path") or i["url"])}
        for i in imagenes
        if str(i.get("url", "")).lower().startswith("https://")
    ]


def _foto_principal(imagenes: List[Dict[str, Any]]) -> Optional[str]:
    return next((i["url"] for i in _galeria(imagenes) if i["tipo"] != TIPO_VIDEO), None)


class PublicoServicio:
    def __init__(
        self,
        repo: Optional[PublicoRepository] = None,
        precios: Optional[PreciosRepository] = None,
        memoria=None,
        memoria_de_seguimiento=None,
        reloj: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self._repo = repo or PublicoRepository()
        self._precios = precios or PreciosRepository()
        self._memoria = memoria or memoria_publica
        self._memoria_seguimiento = memoria_de_seguimiento or memoria_seguimiento
        self._reloj = reloj

    # ------------------------------------------------------------------ precios
    def _transferencia_negocio(self) -> tuple:
        try:
            datos = self._precios.transferencia_negocio()
        except Exception:
            logger.exception("No se pudo leer el precio por transferencia del negocio: la web lo muestra sin él")
            return None, None
        # La regla del negocio nunca es «precio fijo»: no sabría de qué producto (igual que en la cotización).
        if datos.get("tipo") in (None, "", "precio"):
            return None, None
        return datos["tipo"], datos.get("valor")

    def _escalas(self, skus: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        try:
            return self._precios.escalas_de(skus)
        except Exception:
            logger.exception("No se pudieron leer los precios por cantidad: la web los muestra sin ellos")
            return {}

    @staticmethod
    def _precios_de(fila: Dict[str, Any], escalas: List[Dict[str, Any]], negocio: tuple) -> Dict[str, Any]:
        precio = dinero(fila["precio"])
        tipo, valor = fila.get("transferencia_tipo"), fila.get("transferencia_valor")
        if not tipo:
            tipo, valor = negocio
        transferencia = precio_transferencia(precio, 1, tipo, valor)
        if transferencia is not None and transferencia >= precio:
            transferencia = None
        maximo = int(fila.get("max_unidades_por_pedido") or 1)
        por_cantidad = [
            {"cantidad": int(e["cantidad"]), "precio_total": _texto_dinero(dinero(e["precio_total"]))}
            for e in escalas
            if 2 <= int(e["cantidad"]) <= maximo
        ]
        return {"precio": _texto_dinero(precio), "precio_transferencia": _texto_dinero(transferencia), "por_cantidad": por_cantidad}

    # ------------------------------------------------------------------ tarjetas y ficha
    def _tarjetas(self, filas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        skus = [f["sku"] for f in filas]
        escalas = self._escalas(skus)
        imagenes = self._repo.imagenes_de(skus)
        negocio = self._transferencia_negocio()
        return [self._tarjeta(f, escalas.get(f["sku"], []), imagenes.get(f["sku"], []), negocio) for f in filas]

    def _tarjeta(self, fila: Dict[str, Any], escalas, imagenes, negocio) -> Dict[str, Any]:
        categoria = (
            {"slug": fila["categoria_slug"], "nombre": fila["categoria_nombre"]} if fila.get("categoria_slug") else None
        )
        return {
            "slug": fila["web_slug"],
            "nombre": fila["nombre"],
            **self._precios_de(fila, escalas, negocio),
            "imagen_url": _foto_principal(imagenes),
            "categoria": categoria,
            "agotado": agotado(fila),
            "destacado": bool(fila.get("web_destacado")),
            "envio_incluido": bool(fila.get("envio_incluido", True)),
        }

    def catalogo(
        self, categoria: Optional[str], texto: Optional[str], orden: Optional[str], pagina: int, por_pagina: int
    ) -> Dict[str, Any]:
        orden = orden or "destacados"
        if orden not in ORDENES:
            raise ConsultaInvalida(f"Orden desconocido: usa uno de {', '.join(sorted(ORDENES))}.")
        if categoria and not es_slug_valido(categoria):
            raise ConsultaInvalida("Categoría inválida.")
        if not 1 <= pagina <= MAX_PAGINA:
            raise ConsultaInvalida("Página fuera de rango.")
        if not 1 <= por_pagina <= MAX_POR_PAGINA:
            raise ConsultaInvalida(f"porPagina va de 1 a {MAX_POR_PAGINA}.")
        texto = " ".join((texto or "").split())[:MAX_TEXTO_BUSQUEDA] or None

        def calcular():
            filas, total = self._repo.catalogo(categoria, texto, orden, por_pagina, (pagina - 1) * por_pagina)
            return {"productos": self._tarjetas(filas), "total": total, "pagina": pagina, "por_pagina": por_pagina}

        clave = f"catalogo|{categoria or ''}|{(texto or '').lower()}|{orden}|{pagina}|{por_pagina}"
        return self._memoria.obtener(clave, calcular)

    def producto(self, slug: str) -> Dict[str, Any]:
        if not es_slug_valido(slug):
            raise ProductoNoPublicado()

        def calcular():
            fila = self._repo.producto(slug)
            if fila is None:
                return None
            imagenes = self._repo.imagenes_de([fila["sku"]]).get(fila["sku"], [])
            ficha = self._tarjeta(fila, self._escalas([fila["sku"]]).get(fila["sku"], []), imagenes, self._transferencia_negocio())
            ficha.update(
                {
                    "descripcion": fila.get("descripcion") or "",
                    "variantes": fila.get("variantes") or None,
                    "preguntas_frecuentes": fila.get("preguntas_frecuentes") or None,
                    "tiempo_entrega": fila.get("tiempo_entrega") or None,
                    "metodos_pago": metodos_de_pago(fila.get("metodos_pago_aceptados")),
                    "imagenes": _galeria(imagenes),
                    "envio_gratis_desde_unidades": fila.get("envio_gratis_desde_unidades") or None,
                    "envio_gratis_desde_monto": _texto_dinero(
                        dinero(fila["envio_gratis_desde_monto"]) if fila.get("envio_gratis_desde_monto") is not None else None
                    ),
                    "entregas": [] if fila.get("envio_incluido", True) else self._entregas(fila["sku"]),
                    "mensaje_whatsapp": mensaje_whatsapp(fila["nombre"], fila["web_slug"]),
                    "actualizado_en": _iso(fila.get("actualizado_en")),
                }
            )
            return ficha

        ficha = self._memoria.obtener(f"producto|{slug}", calcular)
        if ficha is None:
            raise ProductoNoPublicado()
        return ficha

    @staticmethod
    def _entregas(sku: str) -> List[Dict[str, Any]]:
        """Opciones de envío que paga el cliente (solo cuando el precio no trae el envío). Sin lo que le cuesta al negocio
        ni la dirección de retiro (la da Victoria por WhatsApp)."""
        from src.routes.entregas.repository import EntregaRepository  # perezoso, como en el cotizador

        return [
            {
                "nombre": e["nombre"],
                "tipo": e["tipo"],
                "precio": _texto_dinero(dinero(e["costo_cliente"])),
                "tiempo_entrega": e.get("tiempo_entrega") or None,
                "provincias": list(e.get("provincias") or []),
                "cantones": list(e.get("cantones") or []),
                "resto_del_pais": bool(e.get("resto_del_pais")),
            }
            for e in EntregaRepository.listar(sku, solo_activas=True)
        ]

    # ------------------------------------------------------------------ categorías, ofertas y mapa
    def categorias(self) -> List[Dict[str, Any]]:
        def calcular():
            return [
                {"slug": c["slug"], "nombre": c["nombre"], "imagen_url": c.get("imagen_url") or None, "productos": int(c["productos"])}
                for c in self._repo.categorias()
            ]

        return self._memoria.obtener("categorias", calcular)

    def ofertas(self) -> List[Dict[str, Any]]:
        return self._memoria.obtener("ofertas", self._calcular_ofertas)

    def _calcular_ofertas(self) -> List[Dict[str, Any]]:
        """Las ofertas públicas vigentes (las «solo del anuncio» no salen en la web, regla P6) cuyos productos están TODOS
        a la vista en la web y a la venta, y que no agotaron su cupo."""
        ahora = datetime.now(timezone.utc)
        ofertas = [o for o in self._precios.ofertas_publicas() if vigente(o, ahora)]
        productos = self._repo.productos_por_sku(i["producto_sku"] for o in ofertas for i in o.get("items") or [])
        imagenes = self._repo.imagenes_de(productos.keys())
        salida = []
        for oferta in ofertas:
            items = oferta.get("items") or []
            if not items or any(
                i["producto_sku"] not in productos or productos[i["producto_sku"]]["estado"] != "activo" or agotado(productos[i["producto_sku"]])
                for i in items
            ):
                continue
            if oferta.get("cupo") is not None and self._precios.ventas_de_oferta(oferta["id"]) >= int(oferta["cupo"]):
                continue
            precio = dinero(oferta["precio"])
            transferencia = precio_transferencia(precio, 1, oferta.get("transferencia_tipo"), oferta.get("transferencia_valor"))
            salida.append(
                {
                    "id": int(oferta["id"]),
                    "nombre": oferta["nombre"],
                    "descripcion": oferta.get("descripcion") or None,
                    "precio": _texto_dinero(precio),
                    "precio_transferencia": _texto_dinero(transferencia if transferencia is not None and transferencia < precio else None),
                    "envio_incluido": bool(oferta.get("envio_incluido", True)),
                    "hasta": _iso(oferta.get("hasta")),
                    "productos": [
                        {
                            "slug": productos[i["producto_sku"]]["web_slug"],
                            "nombre": productos[i["producto_sku"]]["nombre"],
                            "cantidad": int(i.get("cantidad") or 1),
                            "variante": i.get("variante") or None,
                            "imagen_url": _foto_principal(imagenes.get(i["producto_sku"], [])),
                        }
                        for i in items
                    ],
                }
            )
        return salida

    def producto_viejo(self, id_viejo: str) -> Dict[str, Any]:
        """Enlaces de la tienda vieja (`/tienda/<id>` y `/product/<id>`, fase F2c): a qué ficha nueva llevan. Solo responde
        la dirección pública (`slug`), y solo si el producto se trajo y hoy se ve en la web; si no, «no encontrado»."""
        id_viejo = (id_viejo or "").strip().lower()
        if not PATRON_ID_VIEJO.match(id_viejo):
            raise ProductoNoPublicado()
        slug = self._memoria.obtener(f"viejo|{id_viejo}", lambda: self._repo.slug_de_producto_viejo(id_viejo))
        if not slug:
            raise ProductoNoPublicado()
        return {"slug": slug}

    def mapa_del_sitio(self) -> Dict[str, Any]:
        def calcular():
            datos = self._repo.mapa_del_sitio()
            return {
                "productos": [{"slug": p["slug"], "actualizado_en": _iso(p.get("actualizado_en"))} for p in datos["productos"]],
                "categorias": [{"slug": c["slug"]} for c in datos["categorias"]],
            }

        return self._memoria.obtener("mapa", calcular)

    # ------------------------------------------------------------------ «Seguir mi pedido» (fase F3)
    def seguimiento(self, codigo: str) -> Dict[str, Any]:
        """El estado de un pedido por su enlace privado. Un código con forma inválida ni siquiera llega a la base."""
        codigo = (codigo or "").strip().lower()
        if not PATRON_CODIGO_SEGUIMIENTO.match(codigo):
            raise PedidoNoEncontrado()

        def calcular():
            datos = self._repo.venta_por_codigo(codigo)
            if datos is None or vencido(datos["venta"], self._reloj()):
                return None
            return armar_seguimiento(
                datos["venta"], datos["lineas"], datos["pedidos"], datos["eventos"], nombre_negocio=negocio.nombre()
            )

        resultado = self._memoria_seguimiento.obtener(f"seguimiento|{codigo}", calcular)
        if resultado is None:
            raise PedidoNoEncontrado()
        return resultado
