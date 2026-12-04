"""
Costo logístico por partes (entrada 0.0.183, decisión de Freddy del 2026-11-30): envío de Servientrega + logística del proveedor
(fulfillment + caja) + IVA, uno por cada pedido en que Rocketfy divide la venta (uno por bodega). Antes era un solo «envío
estimado» de $5,00; en tres pedidos reales costó $9,25, $9,64 y $10,69.
"""
from decimal import Decimal

from src.routes.ajustes.dto import AjustesNegocio
from src.routes.precios.reglas import AjustesPiso, piso_del_pedido
from src.routes.ventas.origen import bodega_de, costo_logistico, logistica_del_producto
from src.routes.ventas.snapshot import armar_venta_cotizada, bodegas_de

D = Decimal
AJUSTES = AjustesNegocio(envio_estimado=D("7.50"), logistica_por_pedido=D("1.74"), iva_logistica_pct=D("15.00"))
SET = {"sku": "2067-BOWL-COLADORRALLADOR", "nombre": "Set 3 en 1", "precio": D("25.00"), "costo_rocketfy": D("5.85"),
       "proveedor_cierre": "rocketfy", "envio_incluido": True}
TABLAS = {"sku": "3430-117136", "nombre": "Tabla de picar", "precio": D("12.50"), "costo_rocketfy": D("6.60"),
          "proveedor_cierre": "rocketfy", "envio_incluido": True}
PROPIO = {"sku": "PROP-1", "nombre": "Zapatos", "precio": D("30.00"), "costo_propio": D("15.00"), "proveedor_cierre": "manual",
          "envio_incluido": True, "costo_flete_estimado": D("4.00")}


class TestCostoPorPedido:
    def test_rocketfy_envio_mas_logistica_mas_iva(self):
        # (7,50 + 1,74) × 1,15 = 10,626 → 10,63. Lo real: de 9,25 (Costa) a 10,69 (Sierra con caja).
        assert AJUSTES.costo_logistico_pedido == D("10.63")
        assert costo_logistico(SET, AJUSTES) == D("10.63")

    def test_un_producto_sin_caja_corrige_su_logistica(self):
        sin_caja = {**TABLAS, "logistica_por_pedido": D("0.74")}
        assert logistica_del_producto(sin_caja, D("1.74")) == D("0.74")
        assert costo_logistico(sin_caja, AJUSTES) == D("9.48")  # (7,50 + 0,74) × 1,15

    def test_un_producto_pesado_corrige_su_envio(self):
        assert costo_logistico({**SET, "costo_flete_estimado": D("10.00")}, AJUSTES) == D("13.50")  # (10 + 1,74) × 1,15

    def test_un_producto_propio_no_paga_bodega_ni_iva_de_rocketfy(self):
        assert costo_logistico(PROPIO, AJUSTES) == D("4.00")

    def test_envio_cobrado_aparte_solo_queda_la_logistica(self):
        assert costo_logistico({**SET, "envio_incluido": False}, AJUSTES) == D("2.00")  # 1,74 × 1,15

    def test_ajustes_viejos_sin_logistica_valen_lo_mismo_que_antes(self):
        assert AjustesNegocio(envio_estimado=D("5.00")).costo_logistico_pedido == D("5.00")


class TestBodegas:
    def test_el_inicio_del_sku_ya_no_se_usa(self):
        # Entrada 0.0.187 (decisión de Freddy): no hay un indicador seguro; sin bodega anotada, todo es la misma bodega.
        assert bodega_de(SET) == "rocketfy" and bodega_de(TABLAS) == "rocketfy"

    def test_la_bodega_anotada_por_el_dueno_manda(self):
        assert bodega_de({**TABLAS, "bodega": "Bodega Quito"}) == "Bodega Quito"

    def test_propio_y_sin_formato(self):
        assert bodega_de(PROPIO) == "propio"
        assert bodega_de({"sku": "LIN", "proveedor_cierre": "rocketfy"}) == "rocketfy"
        assert bodega_de({"sku": "AUD-BT-001", "proveedor_cierre": "rocketfy"}) == "rocketfy"

    def test_bodegas_distintas_de_un_pedido(self):
        tablas = {**TABLAS, "bodega": "Tablas"}
        productos = {p["sku"]: p for p in (SET, tablas)}
        assert bodegas_de([SET["sku"], TABLAS["sku"], SET["sku"]], productos) == ["rocketfy", "Tablas"]
        assert bodegas_de([SET["sku"], TABLAS["sku"]], {p["sku"]: p for p in (SET, TABLAS)}) == ["rocketfy"]


class TestPisoDeMargen:
    def test_cada_pedido_suma_su_despacho(self):
        ajustes = AjustesPiso(True, D("25"), D("10.63"), D("0"), D("0"))
        uno = piso_del_pedido([D("5.85")], ajustes)
        dos = piso_del_pedido([D("5.85")], ajustes, pedidos=2)
        assert uno == D("21.98")  # (5,85 + 10,63) / 0,75
        assert dos == D("36.15")  # (5,85 + 2 × 10,63) / 0,75


class TestVentaDeIvan:
    """El set y 3 tablas de otra bodega (anotada en la ficha): Rocketfy los separó en dos pedidos. La foto de la venta cuenta dos despachos."""

    def test_dos_bodegas_dos_despachos(self):
        lead = {"id": 32, "total": D("62.50"), "subtotal": D("62.50"), "cantidad": 4, "nombre_cliente": "Cliente"}
        cotizacion = {"lineas": [
            {"items": [{"sku": SET["sku"], "cantidad": 1, "precio_lista_unitario": "25.00"}]},
            {"items": [{"sku": TABLAS["sku"], "cantidad": 3, "precio_lista_unitario": "12.50"}]},
        ], "subtotal_lista": "62.50"}
        tablas = {**TABLAS, "bodega": "3430"}  # desde la entrada 0.0.187 la bodega distinta se anota a mano
        venta, lineas = armar_venta_cotizada(
            lead, cotizacion, {SET["sku"]: SET, TABLAS["sku"]: tablas}, SET, None, None, "despachada", AJUSTES
        )
        assert venta["costo_envio_negocio"] == D("21.26")  # 2 × 10,63 (lo real fue 10,69 + 9,64 = 20,33)
        assert venta["costo_productos"] == D("25.65")  # 5,85 + 3 × 6,60

    def test_una_sola_bodega_un_despacho(self):
        lead = {"id": 33, "total": D("25.00"), "subtotal": D("25.00"), "cantidad": 1}
        cotizacion = {"lineas": [{"items": [{"sku": SET["sku"], "cantidad": 1, "precio_lista_unitario": "25.00"}]}]}
        venta, _ = armar_venta_cotizada(lead, cotizacion, {SET["sku"]: SET}, SET, None, None, "despachada", AJUSTES)
        assert venta["costo_envio_negocio"] == D("10.63")
