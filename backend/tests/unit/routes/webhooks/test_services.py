from unittest.mock import MagicMock

from src.routes.webhooks.aviso_agencia import ResultadoAviso
from src.routes.webhooks.services import WebhookService


def _sincrono(**kwargs):
    """El servicio con el aviso en agencia corriendo en el mismo hilo (en producción va en segundo plano) y un aviso al
    cliente falso que no hace nada, salvo que la prueba pase el suyo."""
    aviso = kwargs.pop("aviso_agencia", None)
    if aviso is None:
        aviso = MagicMock()
        aviso.avisar.return_value = ResultadoAviso("no_aplica")
    kwargs.setdefault("ventas", MagicMock())
    return WebhookService(aviso_agencia=aviso, en_segundo_plano=lambda tarea: tarea(), **kwargs)


class FakeWebhookRepository:
    def __init__(self, datos_pedido=None):
        self.eventos_guardados = []
        self.estados_actualizados = []
        self.marcados_procesados = []
        self._datos_pedido = datos_pedido or {}

    def guardar_evento(self, id_rocketfy, status_id, event_date, shopify_order_id, payload):
        clave = (id_rocketfy, status_id, event_date)
        if clave in [e for e, _ in self.eventos_guardados]:
            return False
        self.eventos_guardados.append((clave, payload))
        return True

    def actualizar_estado_pedido(self, id_rocketfy, status_id):
        self.estados_actualizados.append((id_rocketfy, status_id))

    def marcar_procesado(self, id_rocketfy, status_id, event_date):
        self.marcados_procesados.append((id_rocketfy, status_id, event_date))

    def obtener_datos_pedido(self, id_rocketfy):
        return self._datos_pedido.get(id_rocketfy)


def _payload(order_id=9315702, status_id=8, event_date="2026-08-23T19:32:10.000000Z", **extra):
    base = {
        "order_id": order_id,
        "status_id": status_id,
        "event_date": event_date,
        "status_name": "Entregado",
        "shopify_order_id": 100245,
        "details": "",
    }
    base.update(extra)
    return base


class TestPersistenciaIdempotente:
    def test_evento_nuevo_se_guarda_y_actualiza_el_pedido(self):
        repo = FakeWebhookRepository()
        _sincrono(repo=repo).procesar_evento(_payload())
        assert repo.estados_actualizados == [(9315702, 8)]
        assert len(repo.eventos_guardados) == 1
        assert repo.marcados_procesados == [(9315702, 8, "2026-08-23T19:32:10.000000Z")]

    def test_mismo_evento_dos_veces_no_se_reprocesa(self):
        repo = FakeWebhookRepository()
        service = _sincrono(repo=repo)
        service.procesar_evento(_payload())
        service.procesar_evento(_payload())  # mismo order_id/status_id/event_date

        assert repo.estados_actualizados == [(9315702, 8)]  # solo la primera vez
        assert len(repo.eventos_guardados) == 1
        assert len(repo.marcados_procesados) == 1

    def test_mismo_order_id_status_distinto_si_se_procesa(self):
        repo = FakeWebhookRepository()
        service = _sincrono(repo=repo)
        service.procesar_evento(_payload(status_id=6, event_date="2026-08-23T10:00:00Z"))
        service.procesar_evento(_payload(status_id=7, event_date="2026-08-23T11:00:00Z"))

        assert repo.estados_actualizados == [(9315702, 6), (9315702, 7)]

    def test_ping_sin_order_id_no_hace_nada(self):
        repo = FakeWebhookRepository()
        _sincrono(repo=repo).procesar_evento({})
        assert repo.eventos_guardados == []
        assert repo.estados_actualizados == []


class TestToleranciaAFallos:
    def test_excepcion_interna_nunca_se_propaga(self):
        repo = MagicMock()
        repo.guardar_evento.side_effect = RuntimeError("boom")
        service = _sincrono(repo=repo)
        service.procesar_evento(_payload())  # NO debe lanzar

    def test_status_id_desconocido_se_guarda_sin_fallar(self):
        repo = FakeWebhookRepository()
        _sincrono(repo=repo).procesar_evento(_payload(status_id=999))
        assert repo.estados_actualizados == [(9315702, 999)]


class TestNotificacion:
    def test_en_ruta_con_telefono_conocido_dispara_notificacion(self):
        repo = FakeWebhookRepository(datos_pedido={9315702: {"telefono": "0991234567"}})
        notificador = MagicMock()
        _sincrono(repo=repo, notificador=notificador).procesar_evento(
            _payload(status_id=6)  # EN_RUTA
        )
        notificador.send.assert_called_once()
        mensaje_enviado = notificador.send.call_args.args[0]
        assert mensaje_enviado.to == "0991234567"

    def test_en_ruta_sin_telefono_local_no_falla_y_no_notifica(self):
        repo = FakeWebhookRepository(datos_pedido={})
        notificador = MagicMock()
        _sincrono(repo=repo, notificador=notificador).procesar_evento(_payload(status_id=6))
        notificador.send.assert_not_called()

    def test_entregado_no_dispara_notificacion_al_cliente(self):
        repo = FakeWebhookRepository(datos_pedido={9315702: {"telefono": "0991234567"}})
        notificador = MagicMock()
        _sincrono(repo=repo, notificador=notificador).procesar_evento(_payload(status_id=8))
        notificador.send.assert_not_called()


class TestPaqueteEnAgencia:
    """Estado 23 «Recogida en Agencia» (entrada 0.0.140): el dueño se entera por Telegram para recordarle al cliente."""

    def test_avisa_al_dueno_con_el_cliente_y_el_telefono(self):
        repo = FakeWebhookRepository({9315702: {"nombre_cliente": "Ana Ruiz", "telefono": "0991112223", "direccion": "Servientrega Centro", "canton": "GUAYAQUIL"}})
        telegram = MagicMock()
        _sincrono(repo=repo, notificador=MagicMock(), telegram=telegram).procesar_evento(_payload(status_id=23))
        titulo, detalle = telegram.notificar_aviso.call_args.args
        assert "agencia" in titulo.lower() and "Ana Ruiz" in detalle and "0991112223" in detalle and "Servientrega Centro" in detalle

    def test_apagado_no_avisa(self, monkeypatch):
        from src.config.parametros import parametros

        real = parametros.valor
        monkeypatch.setattr(parametros, "valor", lambda c: False if c == "entrega.avisar_paquete_en_agencia" else real(c))
        telegram = MagicMock()
        _sincrono(repo=FakeWebhookRepository(), notificador=MagicMock(), telegram=telegram).procesar_evento(_payload(status_id=23))
        telegram.notificar_aviso.assert_not_called()

    def test_si_telegram_falla_el_webhook_no_se_rompe(self):
        telegram = MagicMock()
        telegram.notificar_aviso.side_effect = RuntimeError("sin red")
        repo = FakeWebhookRepository()
        _sincrono(repo=repo, notificador=MagicMock(), telegram=telegram).procesar_evento(_payload(status_id=23))
        assert repo.estados_actualizados == [(9315702, 23)]


class TestAvisoAlClienteYVentaEntregada:
    """Entrada 0.0.181: con el estado 23 primero se avisa al cliente y el dueño recibe el resultado; con el 8, la venta pasa a
    entregada cuando todos sus pedidos lo están."""

    def test_el_dueno_sabe_si_el_cliente_ya_fue_avisado(self):
        aviso = MagicMock()
        aviso.avisar.return_value = ResultadoAviso("enviado", "guía 186328225")
        telegram = MagicMock()
        _sincrono(repo=FakeWebhookRepository(), notificador=MagicMock(), telegram=telegram, aviso_agencia=aviso).procesar_evento(
            _payload(status_id=23, tracking_code="186328225")
        )
        assert aviso.avisar.call_args.args[0] == 9315702
        assert "Ya le avisamos al cliente" in telegram.notificar_aviso.call_args.args[1]

    def test_si_no_se_pudo_avisar_el_dueno_le_escribe(self):
        aviso = MagicMock()
        aviso.avisar.return_value = ResultadoAviso("fallido", "Meta respondió: plantilla sin aprobar")
        telegram = MagicMock()
        _sincrono(repo=FakeWebhookRepository(), notificador=MagicMock(), telegram=telegram, aviso_agencia=aviso).procesar_evento(
            _payload(status_id=23)
        )
        detalle = telegram.notificar_aviso.call_args.args[1]
        assert "NO se le pudo avisar" in detalle and "plantilla sin aprobar" in detalle and "Escríbele tú" in detalle

    def test_un_aviso_que_revienta_no_rompe_el_webhook_ni_el_aviso_al_dueno(self):
        aviso = MagicMock()
        aviso.avisar.side_effect = RuntimeError("boom")
        telegram = MagicMock()
        repo = FakeWebhookRepository()
        _sincrono(repo=repo, notificador=MagicMock(), telegram=telegram, aviso_agencia=aviso).procesar_evento(_payload(status_id=23))
        assert repo.estados_actualizados == [(9315702, 23)] and "NO se le pudo avisar" in telegram.notificar_aviso.call_args.args[1]

    def test_entregado_marca_la_venta(self):
        ventas = MagicMock()
        _sincrono(repo=FakeWebhookRepository(), notificador=MagicMock(), ventas=ventas).procesar_evento(_payload(status_id=8))
        ventas.marcar_entregada_si_corresponde.assert_called_once_with(9315702)

    def test_otros_estados_no_tocan_la_venta(self):
        ventas = MagicMock()
        _sincrono(repo=FakeWebhookRepository(), notificador=MagicMock(), ventas=ventas).procesar_evento(_payload(status_id=5))
        ventas.marcar_entregada_si_corresponde.assert_not_called()
