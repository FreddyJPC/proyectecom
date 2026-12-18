"""
Recordatorios de la casa (entrada 0.0.214): con la base real y un canal FALSO. A quién se le escribe (visita «Esperando al
cliente» o quien dejó de responder), a quién jamás, el horario del asistente, el tope propio y que nunca se repite.
"""
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from src.integrations.canales import RegistroCanales
from src.jobs.seguimiento.reglas import ZONA_ECUADOR, es_momento_del_recordatorio, momento_del_recordatorio
from src.jobs.seguimiento.service import SeguimientoService
from src.routes.whatsapp.repository import ConversacionRepository
from tests.unit.jobs.seguimiento.test_servicio import CanalFalso, _limpiar, _mensaje, _sql, ajustes

T1, T2, T3, T4 = (f"59390000{n:04d}" for n in range(6001, 6005))
TEXTO_VISITA = "{saludo}. Le escribo por la visita a la casa de Sauces 8: ¿ya tiene un día y una hora que le queden bien?"
# 12:00 de Ecuador: dentro del horario del asistente (6:00 a 1:00).
MEDIODIA = datetime(2030, 3, 6, 17, 0, tzinfo=timezone.utc)


def _ecuador(dia, hora, minuto=0):
    return datetime(2030, 3, dia, hora, minuto, tzinfo=ZONA_ECUADOR)


# ------------------------------------------------------------------ reglas puras
class TestMomento:
    def test_lo_normal_son_las_22_horas(self):
        ultimo = _ecuador(5, 14, 8)  # como Salo: 14:08
        assert momento_del_recordatorio(ultimo, 22, 6, 1) == _ecuador(6, 12, 8)

    def test_si_cae_de_madrugada_se_adelanta_a_la_ultima_hora_del_horario(self):
        ultimo = _ecuador(5, 5, 0)  # 22 h despues = 3:00 y la ventana cierra a las 4:00: ambas de madrugada
        momento = momento_del_recordatorio(ultimo, 22, 6, 1)
        assert _ecuador(6, 0, 0) <= momento < _ecuador(6, 1, 0)

    def test_si_cae_antes_de_abrir_pero_la_ventana_sigue_abierta_espera_a_las_6(self):
        ultimo = _ecuador(5, 7, 0)  # 22 h = 5:00 (cerrado); la ventana cierra a las 6:00 → se adelanta a la noche
        momento = momento_del_recordatorio(ultimo, 22, 6, 1)
        assert momento < _ecuador(6, 1, 0)

    def test_no_se_manda_fuera_del_horario_ni_pasada_la_ventana(self):
        ultimo = _ecuador(5, 14, 8)
        assert es_momento_del_recordatorio(ultimo, _ecuador(6, 12, 30), 22, 6, 1)
        assert not es_momento_del_recordatorio(ultimo, _ecuador(6, 12, 0), 22, 6, 1)  # todavía no
        assert not es_momento_del_recordatorio(ultimo, _ecuador(6, 13, 30), 22, 6, 1)  # pasó la ventana (23 h)


# ------------------------------------------------------------------ con la base
@pytest.fixture(autouse=True)
def limpio():
    _limpiar()
    yield
    _limpiar()


@pytest.fixture
def canal():
    return CanalFalso()


@pytest.fixture
def telegram():
    return MagicMock()


@pytest.fixture
def servicio(canal, telegram):
    registro = RegistroCanales({"whatsapp": canal}, fabrica_whatsapp=lambda numero: canal)
    return SeguimientoService(canales=registro, telegram=telegram)


@pytest.fixture
def casa():
    fila = _sql(
        "insert into inmuebles (codigo, titulo, estado) values ('TEST-REC-1', 'Casa de prueba', 'activo') "
        "on conflict (codigo) do update set estado = 'activo' returning id"
    )
    yield fila[0][0]
    # La propiedad de prueba no se queda «activa»: cambiaría lo que ve Victoria en otras pruebas (pasar_a_propiedades).
    _limpiar()
    _sql("delete from inmuebles where codigo = 'TEST-REC-1'")


def _interesado(telefono, inmueble_id, horas_atras, *, visita=None, estado="activa", ultimo="bot"):
    """Un interesado en la casa que escribió hace `horas_atras` horas y a quien el asistente contestó enseguida."""
    conv = ConversacionRepository.crear(id_externo=telefono, telefono=telefono, asistente="inmuebles", inmueble_id=inmueble_id)
    _mensaje(conv["id"], "cliente", horas_atras)
    _mensaje(conv["id"], "bot", horas_atras - 0.01)
    if ultimo == "cliente":
        _mensaje(conv["id"], "cliente", horas_atras - 0.02)
    if visita:
        # Una visita confirmada lleva fecha (regla de la base).
        _sql(
            "insert into visitas (inmueble_id, conversacion_id, contacto_id, estado, fecha_hora) values (%s, %s, %s, %s, "
            "case when %s = 'confirmada' then now() + interval '2 days' end)",
            inmueble_id, conv["id"], conv["contacto_id"], visita, visita,
        )
    if estado != "activa":
        _sql("update conversaciones set estado = %s where id = %s", estado, conv["id"])
    return conv


def _correr(servicio, ahora=None):
    # Las horas de los mensajes son relativas a now() de la base: se corre «ahora» de verdad, con el horario abierto todo el día.
    return servicio.ejecutar(ahora or datetime.now(timezone.utc))["casa"]


def _encendido(**extra):
    valores = {
        "inmuebles__recordatorio_visita_activo": True, "inmuebles__recordatorio_sin_respuesta_activo": True,
        "inmuebles__hora_inicio": 0, "inmuebles__hora_fin": 0,
    }
    return ajustes(**{**valores, **extra})


class TestRecordatorios:
    def test_vienen_apagados(self, servicio, canal, casa):
        _interesado(T1, casa, 22.5, visita="por_definir")
        assert _correr(servicio)["motivo_de_pausa"] == "apagado" and canal.textos == []

    def test_recuerda_la_visita_esperando_al_cliente_con_el_saludo(self, servicio, canal, casa, telegram):
        _interesado(T1, casa, 22.5, visita="por_definir")
        with _encendido(inmuebles__texto_recordatorio_visita=TEXTO_VISITA):
            casa_resumen = _correr(servicio)
        assert len(casa_resumen["enviados"]) == 1 and casa_resumen["enviados"][0]["tipo"] == "casa_visita"
        (destino, texto), = canal.textos
        assert destino == T1 and texto.startswith(("Buenos días.", "Buenas tardes.", "Buenas noches.")) and "{saludo}" not in texto
        # Entrada 0.0.216: sin aviso por Telegram por cada recordatorio (se ven en la conversación).
        assert not any("Recordatorio de la casa" in str(c) for c in telegram.notificar_aviso.call_args_list)

    def test_a_quien_dejo_de_responder_le_llega_el_otro_texto(self, servicio, canal, casa):
        _interesado(T1, casa, 22.5)
        with _encendido():
            resumen = _correr(servicio)
        assert [e["tipo"] for e in resumen["enviados"]] == ["casa_sin_respuesta"]
        assert "información de la casa" in canal.textos[0][1]

    def test_una_sola_vez_y_nunca_los_dos(self, servicio, canal, casa):
        _interesado(T1, casa, 22.5, visita="por_definir")
        with _encendido():
            _correr(servicio)
            _correr(servicio)
        assert len(canal.textos) == 1

    def test_a_quien_jamas(self, servicio, canal, casa):
        _interesado(T1, casa, 10, visita="por_definir")  # todavía no pasaron las horas
        _interesado(T2, casa, 22.5, visita="confirmada")  # ya tiene fecha: no es «sin respuesta» ni «esperando»
        _interesado(T3, casa, 22.5, estado="manual")  # la atiende el dueño
        c4 = _interesado(T4, casa, 22.5, visita="por_definir")
        _sql("update contactos set no_contactar = true where id = %s", c4["contacto_id"])
        with _encendido():
            _correr(servicio)
        assert canal.textos == []

    def test_si_el_cliente_tiene_la_ultima_palabra_no_se_le_escribe(self, servicio, canal, casa):
        _interesado(T1, casa, 22.5, visita="por_definir", ultimo="cliente")
        with _encendido():
            _correr(servicio)
        assert canal.textos == []

    def test_respeta_el_tope_propio_y_avisa(self, servicio, canal, casa, telegram):
        _interesado(T1, casa, 22.5, visita="por_definir")
        _interesado(T2, casa, 22.4, visita="por_definir")
        with _encendido(inmuebles__tope_recordatorios=1):
            _correr(servicio)
        assert len(canal.textos) == 1
        assert any("máximo de recordatorios" in str(c) for c in telegram.notificar_aviso.call_args_list)

    def test_la_tienda_no_cuenta_para_el_tope_de_la_casa(self, servicio, canal, casa):
        _interesado(T1, casa, 22.5, visita="por_definir")
        with _encendido(seguimiento__tope_diario=1):
            _correr(servicio)
        assert len(canal.textos) == 1

    def test_fuera_del_horario_del_asistente_no_escribe(self, servicio, canal, casa):
        _interesado(T1, casa, 22.5, visita="por_definir")
        ahora = datetime.now(timezone.utc)
        hora = ahora.astimezone(ZONA_ECUADOR).hour
        with _encendido(inmuebles__hora_inicio=(hora + 1) % 24, inmuebles__hora_fin=(hora + 2) % 24):
            _correr(servicio, ahora)
        assert canal.textos == []

    def test_el_mensaje_queda_en_la_conversacion(self, servicio, casa):
        conv = _interesado(T1, casa, 22.5, visita="por_definir")
        with _encendido():
            _correr(servicio)
        ultimo = _sql("select rol, contenido from mensajes where conversacion_id = %s order by id desc limit 1", conv["id"])[0]
        assert ultimo[0] == "bot" and "visita a la casa" in ultimo[1]


def test_los_seguimientos_de_la_casa_no_necesitan_lead_pero_los_de_la_tienda_si(casa):
    import psycopg2

    with pytest.raises(psycopg2.errors.CheckViolation):
        _sql("insert into seguimientos (contacto_id, conversacion_id, canal, tipo) values (1, 1, 'whatsapp', 'empujon')")
