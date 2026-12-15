"""Fase F4: quién entra al panel y qué puede cambiar cada rol (src/config/acceso.py). Reglas puras y la memoria de 30 s."""
import pytest

from src.config.acceso import (
    MENSAJE_EQUIPO_SOLO_DUENO,
    MENSAJE_SOLO_DUENO,
    MENSAJE_SOLO_LECTURA,
    Accesos,
    motivo_de_rechazo,
)

USUARIO = "11111111-1111-1111-1111-111111111111"


class TestDueno:
    @pytest.mark.parametrize(
        "metodo,ruta",
        [("PUT", "/parametros/bot.enviar_fotos"), ("POST", "/instrucciones-victoria/publicar"), ("PUT", "/equipo/x"),
         ("GET", "/equipo"), ("DELETE", "/cuentas-bancarias/3"), ("PUT", "/empresa"), ("POST", "/ruta-que-aun-no-existe")],
    )
    def test_puede_todo(self, metodo, ruta):
        assert motivo_de_rechazo("dueno", metodo, ruta) is None


class TestSoloLectura:
    @pytest.mark.parametrize("ruta", ["/pedidos", "/conversaciones/5", "/metricas/resumen", "/parametros", "/empresa", "/sesion"])
    def test_puede_mirar(self, ruta):
        assert motivo_de_rechazo("lectura", "GET", ruta) is None

    @pytest.mark.parametrize(
        "metodo,ruta",
        [("POST", "/conversaciones/5/mensajes"), ("PATCH", "/leads/2"), ("PUT", "/parametros/x"), ("DELETE", "/equipo/x"),
         ("POST", "/pedidos")],
    )
    def test_no_cambia_nada(self, metodo, ruta):
        assert motivo_de_rechazo("lectura", metodo, ruta) == MENSAJE_SOLO_LECTURA

    def test_no_ve_el_equipo(self):
        assert motivo_de_rechazo("lectura", "GET", "/equipo") == MENSAJE_EQUIPO_SOLO_DUENO


class TestAsesor:
    @pytest.mark.parametrize(
        "metodo,ruta",
        [
            ("POST", "/conversaciones/12/mensajes"),
            ("POST", "/conversaciones/12/tomar"),
            ("POST", "/conversaciones/12/continuar"),
            ("PATCH", "/conversaciones/12/notas"),
            ("PUT", "/conversaciones/12/datos-envio"),
            ("POST", "/conversaciones/12/pedido-rocketfy"),
            ("POST", "/conversaciones/12/foto"),
            ("POST", "/conversaciones/12/material"),
            ("PUT", "/contactos/4/no-contactar"),
            ("PATCH", "/leads/9"),
            ("POST", "/gestion/3/atender"),
            ("POST", "/pedidos"),
            ("PATCH", "/pedidos/7"),
            ("POST", "/pedidos/7/rechazar"),
            ("POST", "/visitas"),
            ("PUT", "/visitas/2/confirmar"),
            ("PATCH", "/aprendizaje/8"),
            ("PUT", "/inmuebles/conversaciones/12/asistente"),
        ],
    )
    def test_atiende_clientes(self, metodo, ruta):
        assert motivo_de_rechazo("asesor", metodo, ruta) is None

    @pytest.mark.parametrize(
        "metodo,ruta",
        [
            ("PUT", "/parametros/bot.enviar_fotos"),
            ("PUT", "/instrucciones-victoria/borrador"),
            ("POST", "/cuentas-bancarias"),
            ("PUT", "/precios/negocio"),
            ("PUT", "/precios/productos/SKU-1"),
            ("PATCH", "/productos-bot/SKU-1"),
            ("PUT", "/productos-bot/SKU-1/web"),
            ("POST", "/productos-bot/SKU-1/imagenes"),
            ("POST", "/categorias-producto"),
            ("PUT", "/ajustes/negocio"),
            ("POST", "/meta/preparar"),
            ("PUT", "/anuncios/123/producto"),
            ("POST", "/ventas/4/cobrar"),
            ("PUT", "/pedidos/7/logistica-real"),
            ("PUT", "/numeros-whatsapp"),
            ("POST", "/inmuebles"),
            ("PUT", "/empresa"),
            # Una ruta nueva nunca le queda abierta sin querer: hay que agregarla a la lista a propósito.
            ("POST", "/ruta-que-aun-no-existe"),
            # Que una ruta permitida no abra otra parecida.
            ("POST", "/conversaciones/12/mensajes/borrar-todo"),
            ("PATCH", "/leads/9/historial"),
        ],
    )
    def test_no_cambia_lo_del_dueno(self, metodo, ruta):
        assert motivo_de_rechazo("asesor", metodo, ruta) == MENSAJE_SOLO_DUENO

    @pytest.mark.parametrize("metodo", ["GET", "PUT", "DELETE"])
    def test_no_ve_ni_cambia_el_equipo(self, metodo):
        ruta = "/equipo" if metodo == "GET" else "/equipo/11111111-1111-1111-1111-111111111111"
        assert motivo_de_rechazo("asesor", metodo, ruta) == MENSAJE_EQUIPO_SOLO_DUENO

    def test_puede_mirar_lo_demas(self):
        assert motivo_de_rechazo("asesor", "GET", "/parametros") is None
        assert motivo_de_rechazo("asesor", "GET", "/metricas/resumen") is None


def test_un_rol_desconocido_no_cambia_nada():
    assert motivo_de_rechazo("jefe", "PUT", "/parametros/x") == MENSAJE_SOLO_LECTURA
    assert motivo_de_rechazo("jefe", "GET", "/pedidos") is None


class RepoFalso:
    def __init__(self, filas):
        self.filas = filas
        self.llamadas = 0
        self.error = None

    def membresia(self, usuario_id):
        self.llamadas += 1
        if self.error:
            raise self.error
        return self.filas.get(usuario_id)


class Reloj:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestMemoria:
    def _accesos(self, filas):
        repo, reloj = RepoFalso(filas), Reloj()
        return Accesos(repo=repo, reloj=reloj, ttl_segundos=30), repo, reloj

    def test_devuelve_el_acceso_de_la_cuenta(self):
        accesos, _, _ = self._accesos({USUARIO: {"empresa_id": 1, "empresa_nombre": "AzoShop", "rol": "asesor"}})
        m = accesos.de(USUARIO)
        assert (m.usuario_id, m.empresa_id, m.empresa_nombre, m.rol, m.es_dueno) == (USUARIO, 1, "AzoShop", "asesor", False)

    def test_sin_fila_no_hay_acceso(self):
        accesos, _, _ = self._accesos({})
        assert accesos.de(USUARIO) is None

    @pytest.mark.parametrize("usuario_id", [None, "", "no-es-un-uuid", "1; drop table x", 123])
    def test_un_id_raro_no_llega_a_la_base(self, usuario_id):
        accesos, repo, _ = self._accesos({})
        assert accesos.de(usuario_id) is None
        assert repo.llamadas == 0

    def test_recuerda_30_segundos_y_olvidar_borra(self):
        accesos, repo, reloj = self._accesos({USUARIO: {"empresa_id": 1, "empresa_nombre": "A", "rol": "dueno"}})
        accesos.de(USUARIO)
        accesos.de(USUARIO)
        assert repo.llamadas == 1
        reloj.t = 31
        accesos.de(USUARIO)
        assert repo.llamadas == 2
        accesos.olvidar()
        accesos.de(USUARIO)
        assert repo.llamadas == 3

    def test_recuerda_tambien_que_no_tiene_acceso(self):
        accesos, repo, _ = self._accesos({})
        accesos.de(USUARIO)
        accesos.de(USUARIO)
        assert repo.llamadas == 1

    def test_un_error_de_la_base_no_deja_pasar(self):
        accesos, repo, _ = self._accesos({})
        repo.error = RuntimeError("la base no contesta")
        with pytest.raises(RuntimeError):
            accesos.de(USUARIO)


def test_cada_permiso_del_asesor_existe_de_verdad():
    """Que un error de tipeo en la lista no deje al asesor sin poder atender: cada regla calza con al menos una ruta real que
    escribe, y toda ruta que la regla abre es una ruta real."""
    import re

    from src.app import create_app
    from src.config.acceso import _ESCRITURAS_DEL_ASESOR

    ejemplos = []
    for regla in create_app().url_map.iter_rules():
        if regla.methods & {"POST", "PUT", "PATCH", "DELETE"}:
            ejemplos.append(re.sub(r"<int:[^>]+>", "7", re.sub(r"<(?!int:)[^>]+>", "x", regla.rule)))
    for patron in _ESCRITURAS_DEL_ASESOR:
        assert any(patron.match(e) for e in ejemplos), patron.pattern
