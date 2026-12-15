"""Fase F4 (multiempresa paso 1, cierra el #65): el login pide estar en el equipo, cada rol cambia lo suyo y el dueño maneja el
equipo y el nombre del negocio desde el panel. Contra la base de pruebas (nunca la de producción)."""
import os

import pytest
import responses

from src.app import create_app
from src.config.acceso import MENSAJE_SIN_ACCESO, MENSAJE_SOLO_DUENO, MENSAJE_SOLO_LECTURA, accesos
from src.config.database import get_connection
from src.config.negocio import negocio
from tests.conftest import AUTH_HEADER, USUARIO_DE_PRUEBA, como_rol, mock_login_ok

SUPABASE_URL = os.environ["SUPABASE_URL"]
OTRA = "22222222-2222-2222-2222-222222222222"
TERCERA = "33333333-3333-3333-3333-333333333333"
TODAS = [USUARIO_DE_PRUEBA, OTRA, TERCERA]


def _cliente():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def _login_como(usuario_id: str, correo: str = "otra@ejemplo.test") -> None:
    responses.add(responses.GET, f"{SUPABASE_URL}/auth/v1/user", json={"id": usuario_id, "email": correo}, status=200)


def _sql(consulta, parametros=()):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(consulta, parametros)


def _acceso(usuario_id, rol):
    _sql("insert into usuarios_empresa (usuario_id, empresa_id, rol) values (%s::uuid, 1, %s)", (usuario_id, rol))


@pytest.fixture
def equipo_limpio():
    _sql("delete from usuarios_empresa where usuario_id = any(%s::uuid[])", (TODAS,))
    accesos.olvidar()
    yield
    _sql("delete from usuarios_empresa where usuario_id = any(%s::uuid[])", (TODAS,))
    _sql("update empresas set nombre = 'AzoShop', actualizado_por = null where id = 1")
    accesos.olvidar()
    negocio.invalidar()


# ---------------------------------------------------------------------------------------------------------------------------
# La puerta: el login con cada rol (el acceso se simula con `como_rol`)
# ---------------------------------------------------------------------------------------------------------------------------
class TestPuerta:
    @responses.activate
    def test_cuenta_sin_acceso_no_entra(self, monkeypatch):
        como_rol(monkeypatch, None)
        mock_login_ok()
        resp = _cliente().get("/catalogos/ubicaciones", headers=AUTH_HEADER)
        assert resp.status_code == 403
        assert resp.get_json() == {"error": MENSAJE_SIN_ACCESO, "sinAcceso": True}

    @responses.activate
    def test_solo_lectura_mira_pero_no_cambia(self, monkeypatch):
        como_rol(monkeypatch, "lectura")
        mock_login_ok()
        cliente = _cliente()
        assert cliente.get("/catalogos/ubicaciones", headers=AUTH_HEADER).status_code == 200
        resp = cliente.put("/parametros/bot.enviar_fotos", json={"valor": False}, headers=AUTH_HEADER)
        assert resp.status_code == 403
        assert resp.get_json() == {"error": MENSAJE_SOLO_LECTURA, "sinPermiso": True}

    @responses.activate
    def test_asesor_no_cambia_lo_del_dueno(self, monkeypatch):
        como_rol(monkeypatch, "asesor")
        mock_login_ok()
        resp = _cliente().put("/ajustes/negocio", json={}, headers=AUTH_HEADER)
        assert resp.status_code == 403
        assert resp.get_json()["error"] == MENSAJE_SOLO_DUENO

    @responses.activate
    def test_asesor_pasa_la_puerta_para_atender(self, monkeypatch):
        como_rol(monkeypatch, "asesor")
        mock_login_ok()
        # La conversación no existe: la ruta contesta lo suyo (no un 403 de permisos).
        resp = _cliente().patch("/conversaciones/999999999/notas", json={"notas": "x"}, headers=AUTH_HEADER)
        assert resp.status_code != 403

    @responses.activate
    def test_si_la_base_no_contesta_no_deja_pasar(self, monkeypatch):
        def falla(_usuario_id):
            raise RuntimeError("la base no contesta")

        monkeypatch.setattr(accesos, "de", falla)
        mock_login_ok()
        resp = _cliente().get("/catalogos/ubicaciones", headers=AUTH_HEADER)
        assert resp.status_code == 503

    def test_lo_publico_sigue_sin_login(self, monkeypatch):
        como_rol(monkeypatch, None)
        cliente = _cliente()
        assert cliente.get("/health").status_code == 200
        assert cliente.get("/publico/seguimiento/codigo-que-no-existe-123456").status_code == 404


# ---------------------------------------------------------------------------------------------------------------------------
# El acceso de verdad (tabla usuarios_empresa)
# ---------------------------------------------------------------------------------------------------------------------------
@pytest.mark.acceso_real
@pytest.mark.usefixtures("equipo_limpio")
class TestAccesoReal:
    @responses.activate
    def test_sin_fila_en_el_equipo_no_entra(self):
        mock_login_ok()
        resp = _cliente().get("/sesion", headers=AUTH_HEADER)
        assert resp.status_code == 403
        assert resp.get_json()["sinAcceso"] is True

    @responses.activate
    def test_sesion_dice_negocio_y_rol(self):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        mock_login_ok("dueno@ejemplo.test")
        resp = _cliente().get("/sesion", headers=AUTH_HEADER)
        assert resp.status_code == 200
        assert resp.get_json() == {
            "usuarioId": USUARIO_DE_PRUEBA,
            "correo": "dueno@ejemplo.test",
            "empresaId": 1,
            "empresaNombre": "AzoShop",
            "rol": "dueno",
            "rolNombre": "Dueño",
        }

    @responses.activate
    def test_dueno_da_acceso_y_el_cambio_se_nota_al_instante(self):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        _acceso(OTRA, "lectura")
        cliente = _cliente()

        # La otra cuenta, de solo lectura, no puede guardar un parámetro.
        _login_como(OTRA)
        assert cliente.put("/parametros/bot.enviar_fotos", json={"valor": True}, headers=AUTH_HEADER).status_code == 403

        # El dueño la hace asesora: la lista del equipo lo dice.
        responses.reset()
        mock_login_ok()
        resp = cliente.put(f"/equipo/{OTRA}", json={"rol": "asesor"}, headers=AUTH_HEADER)
        assert resp.status_code == 200
        roles = {m["usuarioId"]: (m["rol"], m["rolNombre"], m["esTuCuenta"]) for m in resp.get_json()["miembros"]}
        assert roles[OTRA] == ("asesor", "Asesor", False)
        assert roles[USUARIO_DE_PRUEBA] == ("dueno", "Dueño", True)

        # Y en la siguiente petición de la otra cuenta ya rige (sin esperar los 30 s de memoria).
        responses.reset()
        _login_como(OTRA)
        sesion = cliente.get("/sesion", headers=AUTH_HEADER).get_json()
        assert sesion["rol"] == "asesor"

    @responses.activate
    def test_dar_acceso_a_una_cuenta_nueva(self):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        mock_login_ok()
        resp = _cliente().put(f"/equipo/{TERCERA}", json={"rol": "lectura"}, headers=AUTH_HEADER)
        assert resp.status_code == 200
        assert TERCERA in [m["usuarioId"] for m in resp.get_json()["miembros"]]

    @responses.activate
    def test_nunca_queda_sin_dueno(self):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        mock_login_ok()
        cliente = _cliente()
        for resp in (
            cliente.put(f"/equipo/{USUARIO_DE_PRUEBA}", json={"rol": "asesor"}, headers=AUTH_HEADER),
            cliente.delete(f"/equipo/{USUARIO_DE_PRUEBA}", headers=AUTH_HEADER),
        ):
            assert resp.status_code == 422
            assert "sin dueño" in resp.get_json()["error"]

        # Con otro dueño, sí puede dejar de serlo.
        _acceso(OTRA, "dueno")
        resp = cliente.put(f"/equipo/{USUARIO_DE_PRUEBA}", json={"rol": "asesor"}, headers=AUTH_HEADER)
        assert resp.status_code == 200

    @responses.activate
    def test_quitar_el_acceso(self):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        _acceso(OTRA, "asesor")
        mock_login_ok()
        cliente = _cliente()
        resp = cliente.delete(f"/equipo/{OTRA}", headers=AUTH_HEADER)
        assert resp.status_code == 200
        assert OTRA not in [m["usuarioId"] for m in resp.get_json()["miembros"]]
        assert cliente.delete(f"/equipo/{OTRA}", headers=AUTH_HEADER).status_code == 404

        responses.reset()
        _login_como(OTRA)
        assert cliente.get("/sesion", headers=AUTH_HEADER).status_code == 403

    @responses.activate
    @pytest.mark.parametrize(
        "ruta,cuerpo",
        [("/equipo/no-es-un-id", {"rol": "asesor"}), (f"/equipo/{OTRA}", {"rol": "jefe"}), (f"/equipo/{OTRA}", {})],
    )
    def test_datos_invalidos(self, ruta, cuerpo):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        mock_login_ok()
        resp = _cliente().put(ruta, json=cuerpo, headers=AUTH_HEADER)
        assert resp.status_code in (404, 422)

    @responses.activate
    def test_asesor_no_ve_el_equipo(self):
        _acceso(USUARIO_DE_PRUEBA, "asesor")
        mock_login_ok()
        assert _cliente().get("/equipo", headers=AUTH_HEADER).status_code == 403

    @responses.activate
    def test_renombrar_el_negocio(self):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        mock_login_ok("dueno@ejemplo.test")
        cliente = _cliente()
        assert negocio.nombre() == "AzoShop"

        resp = cliente.put("/empresa", json={"nombre": "  Mi   Tienda  "}, headers=AUTH_HEADER)
        assert resp.status_code == 200
        assert resp.get_json()["nombre"] == "Mi Tienda"
        assert resp.get_json()["actualizadoPor"] == "dueno@ejemplo.test"
        # Victoria lo usa desde el siguiente mensaje y la sesión lo muestra.
        assert negocio.nombre() == "Mi Tienda"
        assert cliente.get("/sesion", headers=AUTH_HEADER).get_json()["empresaNombre"] == "Mi Tienda"
        assert cliente.get("/empresa", headers=AUTH_HEADER).get_json()["nombre"] == "Mi Tienda"

    @responses.activate
    @pytest.mark.parametrize("nombre", ["", "   ", "x" * 61, "Mi {tienda}", "<b>Tienda</b>", None, 5])
    def test_nombre_invalido(self, nombre):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        mock_login_ok()
        resp = _cliente().put("/empresa", json={"nombre": nombre}, headers=AUTH_HEADER)
        assert resp.status_code == 422

    @responses.activate
    def test_solo_el_dueno_renombra(self):
        _acceso(USUARIO_DE_PRUEBA, "asesor")
        mock_login_ok()
        cliente = _cliente()
        assert cliente.put("/empresa", json={"nombre": "Otra"}, headers=AUTH_HEADER).status_code == 403
        assert cliente.get("/empresa", headers=AUTH_HEADER).status_code == 200


# ---------------------------------------------------------------------------------------------------------------------------
# Con las cuentas de Supabase (en producción existe `auth.users`; aquí se imita solo durante estas pruebas)
# ---------------------------------------------------------------------------------------------------------------------------
@pytest.fixture
def cuentas_de_supabase(equipo_limpio):
    _sql(
        """
        create schema if not exists auth;
        create table if not exists auth.users (id uuid primary key, email text, created_at timestamptz default now(),
                                               last_sign_in_at timestamptz);
        """
    )
    try:
        _sql(
            "insert into auth.users (id, email, last_sign_in_at) values (%s, 'dueno@ejemplo.test', now()), "
            "(%s, 'nueva@ejemplo.test', null)",
            (USUARIO_DE_PRUEBA, OTRA),
        )
        yield
    finally:
        _sql("drop schema auth cascade")


@pytest.mark.acceso_real
@pytest.mark.usefixtures("cuentas_de_supabase")
class TestConCuentasDeSupabase:
    @responses.activate
    def test_el_equipo_muestra_correos_y_cuentas_sin_acceso(self):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        mock_login_ok()
        datos = _cliente().get("/equipo", headers=AUTH_HEADER).get_json()
        assert [(m["correo"], m["rol"]) for m in datos["miembros"]] == [("dueno@ejemplo.test", "dueno")]
        assert datos["miembros"][0]["ultimoIngreso"] is not None
        assert [(c["usuarioId"], c["correo"]) for c in datos["sinAcceso"]] == [(OTRA, "nueva@ejemplo.test")]

    @responses.activate
    def test_dar_acceso_la_saca_de_sin_acceso(self):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        mock_login_ok()
        datos = _cliente().put(f"/equipo/{OTRA}", json={"rol": "asesor"}, headers=AUTH_HEADER).get_json()
        assert datos["sinAcceso"] == []
        assert ("nueva@ejemplo.test", "asesor") in [(m["correo"], m["rol"]) for m in datos["miembros"]]

    @responses.activate
    def test_una_cuenta_que_no_existe_no_recibe_acceso(self):
        _acceso(USUARIO_DE_PRUEBA, "dueno")
        mock_login_ok()
        resp = _cliente().put(f"/equipo/{TERCERA}", json={"rol": "asesor"}, headers=AUTH_HEADER)
        assert resp.status_code == 404
