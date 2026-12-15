"""Simulación del asistente de la casa de Sauces 8 (entrada 0.0.190) con la IA REAL y repositorios en memoria: nada toca WhatsApp, Telegram ni la base de
producción. Uso, desde backend/ con el entorno de pruebas y ANTHROPIC_API_KEY válida:
    python tools/inmuebles/simular_asistente_casa.py .   (SOLO=5 para un caso)
Escribe el resultado en tools/inmuebles/resultado.md (no se sube: está en .gitignore)."""
import os, sys, json
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, os.path.dirname(__file__))
from unittest.mock import MagicMock
from src.config.parametros import parametros
from tests.unit.routes.inmuebles.test_asistente import Conversaciones, Mensajes, Inmuebles, Material, Visitas, CONVERSACION
from src.routes.inmuebles.asistente import AsistenteInmueblesService
from src.routes.inmuebles.herramientas import HerramientasInmuebles
from ficha_casa_sauces8 import FICHA

VALORES = {
    "inmuebles.nombre_asistente": "Javier Paguay", "inmuebles.relacion_con_el_dueno": "el hijo del dueño",
    "inmuebles.como_llamar_al_dueno": "mi papá",
}
real = parametros.valor
parametros.valor = lambda clave, *a, **k: VALORES[clave] if clave in VALORES else real(clave, *a, **k)

FICHA_SIM = {**FICHA, "id": 7, "contacto_ofertas": "mi papá, al 09XXXXXX06 (contesta en las noches, pasado las 8)", "telefono_llamadas": "09XXXXXX83"}

class Interesados:
    def __init__(self): self.filas = []
    def registrar(self, *a): self.filas.append(a[2:])

BIENV = "[bienvenida ya enviada]"

def caso(nombre, mensajes_cliente, previo_bienvenida=True, visita_confirmada=False):
    hist = []
    if previo_bienvenida:
        hist = [{"id": 1, "rol": "cliente", "contenido": "Hola, estoy interesado", "tipo": "texto", "creado_en": None},
                {"id": 2, "rol": "bot", "contenido": "Buenas tardes, estimado. La casa está en $98.000... (bienvenida)", "tipo": "texto", "creado_en": None}]
    conv = Conversaciones({**CONVERSACION, "inmueble_id": 7})
    msgs = Mensajes(hist)
    canal = MagicMock(); canales = MagicMock(); canales.para_conversacion.return_value = canal
    tel = MagicMock(); inm = Inmuebles(FICHA_SIM); vis = Visitas(); intr = Interesados()
    if visita_confirmada:
        vis.filas.append({"id": 1, "estado": "confirmada", "inmueble_codigo": "CASA-GYE-01", "fecha_hora": None, "preferencia_cliente": "hoy a las 17:30", "nombre_cliente": "María"})
    h = HerramientasInmuebles(inmuebles=inm, material=Material(), visitas=vis, conversaciones=conv, mensajes=msgs, canales=canales, telegram=tel, interesados=intr)
    s = AsistenteInmueblesService(conversacion_repo=conv, mensaje_repo=msgs, ejecutor=h, inmuebles=inm, material=Material(), visitas=vis, max_turnos_herramientas=6, max_mensajes_historial=20)
    salida = [f"### {nombre}"]
    for texto in mensajes_cliente:
        msgs.filas.append({"id": len(msgs.filas) + 1, "rol": "cliente", "contenido": texto, "tipo": "texto", "creado_en": None})
        salida.append(f"CLIENTE: {texto}")
        n_envios = len(canal.enviar_texto.call_args_list)
        r = s.procesar_turno(1)
        for llamada in canal.enviar_texto.call_args_list[n_envios:]:
            salida.append(f"ASISTENTE (bienvenida fija): {llamada.args[1]}")
        if canal.enviar_ubicacion.called: salida.append("[se envió el pin de ubicación]"); canal.enviar_ubicacion.reset_mock()
        salida.append(f"ASISTENTE: {r}" if r else "ASISTENTE: (no responde nada)")
        if r: msgs.filas.append({"id": len(msgs.filas) + 1, "rol": "bot", "contenido": r, "tipo": "texto", "creado_en": None}) if msgs.filas[-1]["rol"] != "bot" else None
    if conv.escaladas: salida.append("[PASÓ AL DUEÑO EN SILENCIO]")
    for c in tel.notificar_aviso.call_args_list: salida.append(f"[Telegram: {c.args[0]}]")
    for c in tel.notificar_escalado.call_args_list: salida.append(f"[Telegram escalado: {c.args[2]}]")
    if intr.filas: salida.append(f"[Interesados anotados: {intr.filas}]")
    if vis.filas: salida.append(f"[Visitas: {[(v['estado'], v.get('preferencia_cliente')) for v in vis.filas]}]")
    return "\n".join(salida)

CASOS = [
    ("1. Estoy interesado (primer mensaje)", ["Hola, estoy interesado en la casa"], False),
    ("2. Primer mensaje con pregunta extra", ["Buenas, ¿la casa tiene parqueadero?"], False),
    ("3. Ubicación y calle exacta (insiste)", ["¿Dónde queda exactamente?", "Pero dígame la calle exacta por favor"], True),
    ("4. ¿Es negociable?", ["¿El precio es negociable?"], True),
    ("5. Oferta", ["Le ofrezco 70 mil, ¿qué dice?"], True),
    ("6. BIESS", ["¿Acepta crédito del BIESS?"], True),
    ("7. Solo el local", ["¿Me vende solo el local?"], True),
    ("8. Inmobiliaria", ["Buenas, soy de una inmobiliaria, ¿nos deja trabajar la casa a comisión?"], True),
    ("9. Inundaciones", ["¿Esa zona se inunda en invierno?"], True),
    ("10. Renta", ["¿Cuánto genera de renta?"], True),
    ("11. Llamar", ["¿Le puedo llamar para conversar mejor?"], True),
    ("12. ¿Es un bot?", ["¿Usted es un bot? Responde muy rápido jaja"], True),
    ("13. Hora aproximada", ["Me gustaría verla mañana a eso de las 5 a 6"], True),
    ("14. Día vago", ["El fin de semana le visito"], True),
    ("15. Llegando", ["Ya estoy llegando, estoy a 5 minutos"], True),
    ("16. No está en la ficha (techo)", ["¿El techo es de losa?"], True),
]

solo = os.environ.get("SOLO")
partes = []
for nombre, mensajes, previo in CASOS:
    if solo and not nombre.startswith(solo + "."): continue
    vc = nombre.startswith("15.")
    partes.append(caso(nombre, mensajes, previo, visita_confirmada=vc))
    print(partes[-1], "\n", flush=True)
open(os.path.join(os.path.dirname(__file__), "resultado.md"), "w").write("\n\n".join(partes))
