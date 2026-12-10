"""Aviso a la tienda web de que el catálogo cambió (`integrations/tienda_web.py`)."""
import pytest
import requests
import responses

from src.integrations import tienda_web

URL = "https://tienda.ejemplo.test/api/revalidar"


@pytest.fixture(autouse=True)
def _limpio(monkeypatch):
    monkeypatch.delenv(tienda_web.VARIABLE_URL, raising=False)
    monkeypatch.delenv(tienda_web.VARIABLE_SECRETO, raising=False)
    tienda_web.reiniciar()
    yield
    tienda_web.reiniciar()


def _configurar(monkeypatch, url=URL, secreto="clave-de-prueba"):
    monkeypatch.setenv(tienda_web.VARIABLE_URL, url)
    monkeypatch.setenv(tienda_web.VARIABLE_SECRETO, secreto)


def _al_instante(tarea):
    tarea()


def test_sin_configurar_no_hace_nada():
    with responses.RequestsMock():  # cualquier petición haría fallar la prueba
        assert tienda_web.avisar_cambio_en_catalogo(_al_instante) is False


def test_solo_acepta_https(monkeypatch):
    _configurar(monkeypatch, url="http://tienda.ejemplo.test/api/revalidar")
    with responses.RequestsMock():
        assert tienda_web.avisar_cambio_en_catalogo(_al_instante) is False


def test_avisa_con_la_clave(monkeypatch):
    _configurar(monkeypatch)
    with responses.RequestsMock() as mocks:
        mocks.add(responses.POST, URL, json={"ok": True}, status=200)
        assert tienda_web.avisar_cambio_en_catalogo(_al_instante) is True
        llamada = mocks.calls[0].request
        assert llamada.headers["Authorization"] == "Bearer clave-de-prueba"
        assert llamada.body == b'{"etiquetas": ["catalogo"]}'


def test_varios_cambios_seguidos_son_un_solo_aviso(monkeypatch):
    _configurar(monkeypatch)
    programadas = []
    assert tienda_web.avisar_cambio_en_catalogo(programadas.append) is True
    assert tienda_web.avisar_cambio_en_catalogo(programadas.append) is False
    assert len(programadas) == 1
    with responses.RequestsMock() as mocks:
        mocks.add(responses.POST, URL, status=200)
        programadas[0]()
        assert len(mocks.calls) == 1
    # Un cambio después del envío programa uno nuevo.
    assert tienda_web.avisar_cambio_en_catalogo(programadas.append) is True


def test_un_error_de_la_tienda_no_rompe_nada(monkeypatch):
    _configurar(monkeypatch)
    with responses.RequestsMock() as mocks:
        mocks.add(responses.POST, URL, body=requests.ConnectionError("caída"))
        assert tienda_web.avisar_cambio_en_catalogo(_al_instante) is True
    with responses.RequestsMock() as mocks:
        mocks.add(responses.POST, URL, status=500)
        assert tienda_web.avisar_cambio_en_catalogo(_al_instante) is True
