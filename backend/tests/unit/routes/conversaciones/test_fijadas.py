"""
Fijar chats arriba (entrada 0.0.216, migración 051): las conversaciones fijadas salen primero en la lista del panel, la última
fijada arriba; soltarla la devuelve a su lugar. Solo el dueño puede fijar.
"""
from unittest.mock import patch

import pytest
import responses

from src.app import create_app
from src.config.database import get_connection
from src.routes.conversaciones.exceptions import ConversacionNoEncontradaError
from src.routes.conversaciones.services import ConversacionesService
from src.routes.whatsapp.repository import ConversacionRepository
from tests.conftest import AUTH_HEADER, como_rol, mock_login_ok
from tests.helpers_db import borrar_conversaciones_de_prueba

VIEJA = "593900005101"
NUEVA = "593900005102"
BUSQUEDA = "Fijada Prueba"


def _limpiar():
    borrar_conversaciones_de_prueba(VIEJA, NUEVA)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("delete from contactos where telefono in (%s, %s)", (VIEJA, NUEVA))


@pytest.fixture
def dos_chats():
    _limpiar()
    vieja = ConversacionRepository.crear(id_externo=VIEJA, nombre_perfil=f"{BUSQUEDA} Vieja")
    nueva = ConversacionRepository.crear(id_externo=NUEVA, nombre_perfil=f"{BUSQUEDA} Nueva")
    with get_connection() as conn, conn.cursor() as cur:  # la vieja se movió antes: sin fijar, va segunda
        cur.execute("update conversaciones set actualizada_en = now() - interval '2 days' where id = %s", (vieja["id"],))
    yield vieja, nueva
    _limpiar()


def _orden(**filtros):
    return [f["id_externo"] for f in ConversacionRepository.listar(q=BUSQUEDA, **filtros)["items"]]


class TestOrden:
    def test_sin_fijar_va_primero_lo_ultimo_que_se_movio(self, dos_chats):
        assert _orden() == [NUEVA, VIEJA]

    def test_la_fijada_sube_arriba_aunque_sea_vieja(self, dos_chats):
        vieja, _ = dos_chats
        ConversacionRepository.fijar(vieja["id"], True)
        assert _orden() == [VIEJA, NUEVA]
        assert ConversacionRepository.obtener_por_id(vieja["id"])["fijada_en"] is not None

    def test_la_ultima_fijada_va_primero_y_volver_a_fijar_no_la_mueve(self, dos_chats):
        vieja, nueva = dos_chats
        ConversacionRepository.fijar(nueva["id"], True)
        ConversacionRepository.fijar(vieja["id"], True)
        assert _orden() == [VIEJA, NUEVA]
        ConversacionRepository.fijar(nueva["id"], True)  # ya estaba fijada: conserva su lugar
        assert _orden() == [VIEJA, NUEVA]

    def test_soltarla_la_devuelve_a_su_lugar(self, dos_chats):
        vieja, _ = dos_chats
        ConversacionRepository.fijar(vieja["id"], True)
        ConversacionRepository.fijar(vieja["id"], False)
        assert _orden() == [NUEVA, VIEJA]

    def test_las_fijadas_respetan_los_filtros(self, dos_chats):
        vieja, _ = dos_chats
        ConversacionRepository.fijar(vieja["id"], True)
        assert _orden(estado="escalada") == []  # fijada no quiere decir que aparezca en cualquier filtro

    def test_el_listado_y_el_detalle_dicen_si_esta_fijada(self, dos_chats):
        vieja, _ = dos_chats
        ConversacionRepository.fijar(vieja["id"], True)
        items = ConversacionesService().listar_conversaciones(q=BUSQUEDA).items
        assert [(i.id, i.fijada) for i in items] == [(vieja["id"], True), (dos_chats[1]["id"], False)]


def _client():
    return create_app().test_client()


class TestRuta:
    @responses.activate
    def test_fijar_y_soltar(self):
        mock_login_ok()
        with patch("src.routes.conversaciones.controllers.ConversacionesService") as MockService:
            resp = _client().patch("/conversaciones/4/fijada", json={"fijada": True}, headers=AUTH_HEADER)
            assert resp.status_code == 200 and resp.get_json()["fijada"] is True
            _client().patch("/conversaciones/4/fijada", json={"fijada": False}, headers=AUTH_HEADER)
        assert [c.args for c in MockService.return_value.fijar.call_args_list] == [(4, True), (4, False)]

    @responses.activate
    def test_sin_el_dato_es_422(self):
        mock_login_ok()
        with patch("src.routes.conversaciones.controllers.ConversacionesService") as MockService:
            resp = _client().patch("/conversaciones/4/fijada", json={}, headers=AUTH_HEADER)
        assert resp.status_code == 422
        MockService.return_value.fijar.assert_not_called()

    @responses.activate
    def test_conversacion_que_no_existe_es_404(self):
        mock_login_ok()
        with patch("src.routes.conversaciones.controllers.ConversacionesService") as MockService:
            MockService.return_value.fijar.side_effect = ConversacionNoEncontradaError("no existe")
            resp = _client().patch("/conversaciones/4/fijada", json={"fijada": True}, headers=AUTH_HEADER)
        assert resp.status_code == 404

    @responses.activate
    def test_el_asesor_no_puede_fijar(self, monkeypatch):
        mock_login_ok()
        como_rol(monkeypatch, "asesor")
        with patch("src.routes.conversaciones.controllers.ConversacionesService") as MockService:
            resp = _client().patch("/conversaciones/4/fijada", json={"fijada": True}, headers=AUTH_HEADER)
        assert resp.status_code == 403
        MockService.return_value.fijar.assert_not_called()
