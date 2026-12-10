"""Fase F4: el nombre del negocio (src/config/negocio.py), recordado 30 s y que nunca deja a Victoria sin texto."""
from src.config.negocio import NOMBRE_DE_RESPALDO, DatosDelNegocio


class RepoFalso:
    def __init__(self, nombre="AzoShop"):
        self.nombre = nombre
        self.llamadas = 0
        self.falla = False

    def empresa(self, empresa_id):
        self.llamadas += 1
        if self.falla:
            raise RuntimeError("la base no contesta")
        return {"id": empresa_id, "nombre": self.nombre} if self.nombre else None


class Reloj:
    t = 0.0

    def __call__(self):
        return self.t


def _negocio(repo):
    reloj = Reloj()
    return DatosDelNegocio(repo=repo, reloj=reloj, ttl_segundos=30, reintento_segundos=10), reloj


def test_lee_el_nombre_y_lo_recuerda():
    repo = RepoFalso("Casa Linda")
    negocio, reloj = _negocio(repo)
    assert negocio.nombre() == "Casa Linda"
    assert negocio.nombre() == "Casa Linda"
    assert repo.llamadas == 1
    reloj.t = 31
    repo.nombre = "Otra"
    assert negocio.nombre() == "Otra"


def test_invalidar_lo_lee_de_nuevo():
    repo = RepoFalso("Casa Linda")
    negocio, _ = _negocio(repo)
    negocio.nombre()
    repo.nombre = "Nueva"
    negocio.invalidar()
    assert negocio.nombre() == "Nueva"


def test_si_la_base_falla_sigue_con_el_ultimo():
    repo = RepoFalso("Casa Linda")
    negocio, reloj = _negocio(repo)
    negocio.nombre()
    repo.falla = True
    reloj.t = 31
    assert negocio.nombre() == "Casa Linda"


def test_si_nunca_se_pudo_leer_usa_el_respaldo():
    repo = RepoFalso()
    repo.falla = True
    negocio, _ = _negocio(repo)
    assert negocio.nombre() == NOMBRE_DE_RESPALDO == "nuestra tienda"


def test_sin_empresa_usa_el_respaldo():
    negocio, _ = _negocio(RepoFalso(None))
    assert negocio.nombre() == NOMBRE_DE_RESPALDO
