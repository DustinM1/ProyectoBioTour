"""Listas iniciales de BioTour (UNIÓN de los dos equipos, docs/UNION.md).

Se cargan solas con "python manage.py migrate" (migración catalogos 0002), así todas
las bases parten con las mismas listas. Si BioTour cambia algo después, se cambia desde
el panel; no se edita este archivo para eso.

Origen:
  - Comunas, tipos de servicio, comodidades, categorías, políticas (con el texto de Catalina)
    y criterios con descripción: equipo B.
  - Planes: imagen de planes que entregó el profesor (base v11, equipo A).
Los códigos de plan van como texto ("digital", "impulso", "medida") porque una migración
no debe depender de las clases del modelo.
"""

COMUNAS = [
    # Las 14 comunas de la Provincia del Biobío. Por ahora solo Santa Bárbara está activa (modelo 9.5).
    ('Alto Biobío', False), ('Antuco', False), ('Cabrero', False), ('Laja', False),
    ('Los Ángeles', False), ('Mulchén', False), ('Nacimiento', False), ('Negrete', False),
    ('Quilaco', False), ('Quilleco', False), ('San Rosendo', False), ('Santa Bárbara', True),
    ('Tucapel', False), ('Yumbel', False),
]

TIPOS_SERVICIO = [
    ('Cabaña', 'Alojamiento'), ('Domo o glamping', 'Alojamiento'), ('Hostal', 'Alojamiento'),
    ('Camping', 'Alojamiento'), ('Casa o departamento', 'Alojamiento'),
    ('Trekking o senderismo', 'Actividades al aire libre'), ('Canopy', 'Actividades al aire libre'),
    ('Cabalgata', 'Actividades al aire libre'), ('Kayak', 'Actividades al aire libre'),
    ('Rafting', 'Actividades al aire libre'), ('Pesca recreativa', 'Actividades al aire libre'),
    ('Ski o deportes de nieve', 'Actividades al aire libre'),
    ('Tour guiado', 'Experiencias'), ('Gastronomía local', 'Experiencias'),
    ('Taller o experiencia cultural', 'Experiencias'), ('Termas o tinajas', 'Experiencias'),
    ('Local de eventos', 'Espacios y otros servicios'), ('Quincho', 'Espacios y otros servicios'),
    ('Piscina por el día', 'Espacios y otros servicios'), ('Otro', 'Espacios y otros servicios'),
]

COMODIDADES = [
    'Estacionamiento', 'Wifi', 'Lavadora', 'Tinaja', 'Piscina', 'Quincho', 'Calefacción',
    'Cocina equipada', 'Ropa de cama', 'Toallas', 'Agua caliente', 'Acceso a río',
    'Admite mascotas', 'Acceso para silla de ruedas', 'Juegos infantiles', 'Televisión',
]

# 20 dic: el equipo quitó "Gastronomía" y "Cultura y tradiciones" (no son del rubro de la página).
CATEGORIAS = [
    'Naturaleza', 'Aventura', 'Río y piscina', 'Termas y tinajas', 'Nieve',
    'Descanso y familia',
]

# Planes reales: imagen de planes que entregó el profesor
PLANES = [
    {
        "codigo_plan": "digital", "nombre_plan": "Plan 1", "nombre_comercial_plan": "Presencia Digital",
        "descripcion_plan": "Tu emprendimiento visible, reservable y siempre disponible en BioTour.",
        "precio_mensual_pesos": 24990, "videos_mensuales_incluidos": 0, "orden_en_formulario": 1,
        "beneficios_plan": "Perfil completo: galería de fotos, descripción, servicios, ubicación y más\n"
        "Gestiona tus reservas: recibe, confirma y administra tus reservas desde tu calendario\n"
        "Mayor visibilidad: sé parte de la red turística de BioTour y llega a más viajeros\n"
        "Sin costo de comisión: recibe el 100% del valor de tus reservas",
    },
    {
        "codigo_plan": "impulso", "nombre_plan": "Plan 2", "nombre_comercial_plan": "Impulso BioTour",
        "descripcion_plan": "Presencia en la plataforma + difusión mensual para atraer más reservas y visitantes.",
        "precio_mensual_pesos": 119990, "videos_mensuales_incluidos": 1, "orden_en_formulario": 2,
        "beneficios_plan": "Todo lo del Plan 1: tu perfil, gestión de reservas, calendario y 0% de comisión\n"
        "1 video mensual: producción y difusión de tu emprendimiento en todas las redes de BioTour "
        "(Instagram, Facebook, YouTube y TikTok)\n"
        "Mayor alcance y reservas: aumenta tu visibilidad, genera confianza y atrae más clientes",
    },
    {
        "codigo_plan": "medida", "nombre_plan": "Plan 3", "nombre_comercial_plan": "BioTour a tu Medida",
        "descripcion_plan": "Una solución integral, flexible y personalizada para potenciar al máximo tu emprendimiento.",
        "precio_mensual_pesos": None, "videos_mensuales_incluidos": None, "orden_en_formulario": 3,
        "beneficios_plan": "Estrategia personalizada: diseñamos junto a ti un plan según tus objetivos y temporada\n"
        "Mayor producción audiovisual: más videos, reels o coberturas especiales (según tus necesidades)\n"
        "Campañas de alto impacto: difusión destacada en la plataforma y en nuestras redes\n"
        "Acompañamiento continuo: asesoría estratégica y seguimiento para mejorar tus resultados",
    },
]

# Políticas de Catalina. Tramos: (horas mínimas de anticipación, porcentaje de devolución).
POLITICAS = [
    ('Flexible',
     'Mayor flexibilidad para el viajero. 1 día o más de anticipación: devolución total (100 %). '
     'Menos de 24 horas: sin devolución.',
     [(24, 100), (0, 0)]),
    ('Moderada',
     'Equilibrio entre la flexibilidad del viajero y la planificación del prestador. '
     '5 días o más de anticipación: devolución total (100 %). Entre 1 y menos de 5 días: devolución del 50 %. '
     'Menos de 24 horas: sin devolución.',
     [(120, 100), (24, 50), (0, 0)]),
    ('Estricta',
     'Mayor protección para el prestador frente a cancelaciones cercanas a la fecha. '
     '14 días o más de anticipación: devolución total (100 %). Entre 7 y menos de 14 días: devolución del 50 %. '
     'Menos de 7 días: sin devolución.',
     [(336, 100), (168, 50), (0, 0)]),
]

CRITERIOS = [
    ('Atención y hospitalidad', 'Amabilidad, disposición y trato recibido.'),
    ('Limpieza y mantenimiento', 'Estado de las instalaciones y equipamiento.'),
    ('Cumplimiento de lo ofrecido', 'Correspondencia entre la publicación y el servicio recibido.'),
    ('Calidad y seguridad', 'Condiciones en las que se desarrolla el servicio.'),
    ('Relación precio-calidad', 'Valor percibido respecto al precio pagado.'),
]



def cargar(obtener_modelo):
    """Crea lo que falte, sin duplicar ni pisar cambios hechos desde el panel.
    obtener_modelo("Comuna") entrega el modelo (en la migración, el modelo histórico)."""
    Comuna = obtener_modelo("Comuna")
    TipoServicio = obtener_modelo("TipoServicio")
    Comodidad = obtener_modelo("Comodidad")
    Categoria = obtener_modelo("Categoria")
    PlanSuscripcion = obtener_modelo("PlanSuscripcion")
    PoliticaCancelacion = obtener_modelo("PoliticaCancelacion")
    Tramo = obtener_modelo("TramoPoliticaCancelacion")
    Criterio = obtener_modelo("CriterioEvaluacion")

    for nombre, activa in COMUNAS:
        Comuna.objects.get_or_create(nombre_comuna=nombre, defaults={"comuna_activa": activa})
    for nombre, grupo in TIPOS_SERVICIO:
        TipoServicio.objects.get_or_create(nombre_tipo_servicio=nombre, defaults={"grupo_tipo_servicio": grupo})
    for nombre in COMODIDADES:
        Comodidad.objects.get_or_create(nombre_comodidad=nombre)
    for nombre in CATEGORIAS:
        Categoria.objects.get_or_create(nombre_categoria=nombre)
    for plan in PLANES:
        datos = dict(plan)
        PlanSuscripcion.objects.get_or_create(codigo_plan=datos.pop("codigo_plan"), defaults=datos)
    for nombre, detalle, tramos in POLITICAS:
        politica, _ = PoliticaCancelacion.objects.get_or_create(
            nombre_politica=nombre, defaults={"detalle_reembolso": detalle}
        )
        for horas, porcentaje in tramos:
            Tramo.objects.get_or_create(
                politica_cancelacion=politica, horas_minimas_anticipacion=horas,
                defaults={"porcentaje_devolucion": porcentaje},
            )
    for orden, (nombre, descripcion) in enumerate(CRITERIOS, start=1):
        Criterio.objects.get_or_create(
            nombre_criterio=nombre, defaults={"descripcion_criterio": descripcion, "orden_en_formulario": orden}
        )
