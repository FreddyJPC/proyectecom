"""Ficha de la casa de Sauces 8 (docs/INMUEBLE_CASA_SAUCES8.md). Los teléfonos reales NO van aquí: en la simulación son de mentira
y en producción se escriben directo en la base."""
from decimal import Decimal

BIENVENIDA = (
    "{saludo}, estimado. Claro que sí: la casa está en $98.000. Son dos pisos con dos departamentos independientes y un local "
    "comercial a pie de calle, todo legalizado y con uso de suelo comercial. El terreno es de 6 m de frente por 13,5 m de fondo, "
    "con 156 m² de construcción. Queda en Sauces 8, al límite con La Alborada, en calle vehicular. El trato es directo con el "
    "dueño, sin intermediarios, y todos los papeles están al día.\nLe dejo la ubicación: {enlace}\nSi necesita más información o "
    "desea verla en persona, con gusto coordinamos."
)

FICHA = {
    "codigo": "CASA-GYE-01", "titulo": "Casa rentera en Sauces 8 (2 departamentos y un local)", "tipo": "casa", "operacion": "venta",
    "estado": "activo", "precio": Decimal("98000.00"), "mostrar_precio": True, "precio_negociable": True, "ciudad": "Guayaquil",
    "sector": "Sauces 8, justo en el límite con La Alborada (donde termina Sauces 8 empieza La Alborada), norte de Guayaquil",
    "direccion": "Av. 1D NE, intersección con la Av. Rodolfo Vaquerizo Nazur; otra referencia: la Av. Francisco de Orellana",
    "referencia_llegada": (
        "Por el restaurante Sanduchón, que queda diagonal al Banco Bolivariano de La Alborada; en la misma calle del restaurante hay "
        "una farmacia Cruz Azul: por esa calle se baja y se encuentra la casa. Es calle vehicular principal (pasan carros y buses, no "
        "es callejón). Ojo: «principal» quiere decir vehicular, no una avenida conocida."
    ),
    "latitud": Decimal("-2.132048"), "longitud": Decimal("-79.905200"), "enlace_mapa": "https://maps.app.goo.gl/QPRGP4Q4JnYCgEXo9",
    "terreno_m2": Decimal("81"), "construccion_m2": Decimal("156"), "frente_m": Decimal("6"), "fondo_m": Decimal("13.5"), "pisos": 2,
    "habitaciones": 3, "banos": Decimal("3"), "parqueaderos": 0, "uso": "mixto",
    "descripcion": (
        "Casa rentera o para vivienda de 2 pisos, con 2 departamentos y 1 local comercial, cada uno con acceso independiente. "
        "Planta alta: departamento de 2 dormitorios, 1 baño, y sala, comedor y cocina en un solo ambiente (espacio abierto, sin "
        "divisiones). Planta baja: departamento de 1 dormitorio, 1 baño, patio (pequeño) y zona de cocina-comedor. Local comercial "
        "pequeño (unos 2,5 m de ancho por 4 m de fondo) con baño, acceso separado y a pie de calle, por donde transita la gente. "
        "Se entrega vacía (sin muebles ni electrodomésticos), recién pintada y remodelada para la venta. La casa tiene unos 20 a 25 "
        "años y el segundo piso se construyó hace unos 10 a 15 años; no necesita ningún arreglo. Hoy está desocupada (no se renta "
        "para cuidar la remodelación); el comprador decide si la sigue rentando."
    ),
    "caracteristicas": (
        "Accesos independientes para cada departamento y el local. La estructura es solo para 2 pisos: no tiene proyección a más "
        "pisos. No se inunda: la zona no se ve afectada por las lluvias fuertes gracias a su ubicación y alcantarillado (punto "
        "fuerte). Zona comercial con bastante movimiento y negocios, entre La Alborada y la Av. Francisco de Orellana, cerca del "
        "Riocentro Norte y del Mall del Río."
    ),
    "servicios": (
        "Agua, luz y alcantarillado: lista para vivir. Un solo medidor de luz y uno de agua para toda la casa; con inquilinos, el "
        "consumo se reparte por acuerdo, según lo que usa cada uno."
    ),
    "documentacion": (
        "Todo legalizado: uso de suelo comercial y los 2 pisos legalizados, todo en regla en el Municipio. Una sola escritura para "
        "toda la casa. Libre de deudas, sin hipotecas ni deudas de ningún tipo, lista para traspaso y para cualquier revisión antes "
        "de la compraventa. Mi papá es el único dueño: compraventa y traspaso directo."
    ),
    "preguntas_frecuentes": (
        "¿Es negociable? Sí, es negociable; si gusta hablar de precios, le paso el contacto de mi papá, el dueño de la casa, con su número.\n"
        "¿Por qué la venden? Ya no vivimos en Guayaquil y no podemos gestionar las rentas, por eso preferimos venderla.\n"
        "¿Se puede construir más pisos? No: la estructura es solo para 2 pisos.\n"
        "¿Tiene parqueadero? La casa no incluye parqueo, pero en la zona hay parqueos privados con garita y guardia 24 horas, incluso "
        "frente a la casa, por unos $25 al mes.\n"
        "¿Es segura la zona? ¿Hay vacunas? Por la zona no se han presentado temas de vacunas ni delincuencia en los negocios; como en "
        "todo Guayaquil siempre hay que andar precavido, pero gracias a Dios es una zona tranquila donde rara vez se escuchan problemas.\n"
        "¿Cuánto genera de renta? Depende de la época, de a quién se le rente y de si está todo rentado: entre $500 y $800 al mes; "
        "con adecuaciones podría generar más.\n"
        "¿Está rentada? No: está desocupada para cuidar la pintura y la remodelación; el comprador decide si la sigue rentando.\n"
        "¿Acepta BIESS, crédito hipotecario o financiamiento? Por el momento no. Si usted saca un crédito aparte en su banco o "
        "institución de preferencia no habría ningún problema, pero a mi papá, el dueño, por el momento le interesa el pago directo "
        "al momento de la compraventa.\n"
        "¿Venden solo un departamento o el local? ¿La alquilan? No: es solo la venta de la casa completa.\n"
        "¿Es inmobiliaria? No, el trato es directo con el dueño, sin intermediarios.\n"
        "¿Qué incluye? Se entrega vacía, sin muebles ni electrodomésticos.\n"
        "¿El techo es de losa? (decirlo SOLO si lo preguntan) No: el techo es de eternit.\n"
        "¿Tiene cisterna? ¿Cómo llega el agua? (decirlo SOLO si lo preguntan) No tiene cisterna; tiene bomba de agua."
    ),
    "temas_no_responder": None,
    "horarios_visita": (
        "Cualquier día y hora, también fines de semana; si piden que uno proponga: cualquier día entre semana a eso del mediodía. "
        "Siempre hay que confirmar con mi primo, que vive por la zona y es quien enseña la casa. Si van varias personas a la misma "
        "hora, mejor."
    ),
    "encargado_visitas": "Stalin (primo de Javier)",
    "mensaje_bienvenida": BIENVENIDA,
}
