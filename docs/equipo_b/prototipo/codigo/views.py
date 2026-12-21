from copy import deepcopy
from datetime import datetime
from django.shortcuts import render, redirect


# ==============================================================================
# 1. DATOS DE DEMOSTRACIÓN EN MEMORIA (MIENTRAS SE CONECTA MYSQL)
# ==============================================================================

CATEGORIAS_DEMO = {
    '1': 'Cabañas y Alojamiento',
    '2': 'Camping y Piscina',
    '3': 'Turismo Aventura y Actividades',
    '4': 'Gastronomía Local',
    '5': 'Complejo Mixto (Alojamiento y Actividades)',
}

COMUNAS_DEMO = {
    '1': 'Los Ángeles',
    '2': 'Santa Bárbara',
    '3': 'Antuco',
    '4': 'Quilaco',
    '5': 'Alto Biobío',
    '6': 'Mulchén',
    '7': 'Tucapel',
}

# Se mantiene para compatibilidad con tus pruebas automatizadas existentes (IDs '1' a '4')
UNIDADES_CATALOGO = {
    '1': {
        'nombre': 'Parcela de Juanito — Cabaña 1',
        'categoria': 'Cabañas',
        'tipo': 'Por_Exclusividad',
        'precio': 65000,
        'capacidad': 4,
    },
    '2': {
        'nombre': 'Parcela de Juanito — Camping y Piscina',
        'categoria': 'Camping',
        'tipo': 'Por_cupos',
        'precio': 12000,
        'capacidad': 30,
    },
    '3': {
        'nombre': 'Piscina y Camping de Pepito — Entrada General',
        'categoria': 'Camping',
        'tipo': 'Por_cupos',
        'precio': 15000,
        'capacidad': 60,
    },
    '4': {
        'nombre': 'Domos del Volcán — Domo Cordillera',
        'categoria': 'Domos',
        'tipo': 'Por_Exclusividad',
        'precio': 78000,
        'capacidad': 2,
    },
}

POLITICAS_CANCELACION_DEMO = {
    '1': 'Flexible (sin costo avisando con 48 horas de anticipación)',
    '2': 'Moderada (100% hasta 5 días antes; 50% después)',
    '3': 'Estricta (sin devolución con menos de 14 días de anticipación)',
}

CRITERIOS_EVALUACION_DEMO = [
    {'id': 1, 'nombre': 'Atención y hospitalidad', 'descripcion': 'Amabilidad, disposición y trato recibido.'},
    {'id': 2, 'nombre': 'Limpieza y mantenimiento', 'descripcion': 'Estado de las instalaciones y equipamiento.'},
    {'id': 3, 'nombre': 'Cumplimiento de lo ofrecido', 'descripcion': 'Correspondencia entre la publicación y el servicio recibido.'},
    {'id': 4, 'nombre': 'Calidad y seguridad', 'descripcion': 'Condiciones en las que se desarrolla el servicio.'},
    {'id': 5, 'nombre': 'Relación precio-calidad', 'descripcion': 'Valor percibido respecto al precio pagado.'},
]

RESENAS_PENDIENTES_DEMO = []

EMPRENDEDORES_DEMO = {
    'pilar@nativo.cl': {
        'nombre': 'Pilar Meneses',
        'password': 'biotur2026',
        'emprendimiento': {
            'emprendedor': 'Pilar Meneses',
            'nombre_lugar': 'Complejo Turístico Nativo',
            'categoria_id': '5',
            'categoria': 'Naturaleza y bosque, Descanso en familia',
            'categorias': ['Naturaleza', 'Descanso y familia', 'Río y piscina'],
            'comuna_id': '2',
            'comuna': 'Santa Bárbara',
            'sector': 'Camino a Ralco km 12',
            'ubicacion': 'Parcela 8, Camino a Ralco km 12, Santa Bárbara',
            'telefono': '+56 9 8765 4321',
            'descripcion': 'Complejo familiar rodeado de bosque nativo en Santa Bárbara, con cabañas equipadas, piscina por el día y quincho.',
            'foto_general_url': 'https://images.unsplash.com/photo-1518780664697-55e3ad937233?w=800',
            'video_url': '',
            'estado': 'Publicado',
            'promedio_calificacion': 4.8,
            'penalizacion_activa': False,
            'politica_cancelacion_id': '1',
            'politica_cancelacion': POLITICAS_CANCELACION_DEMO['1'],
            'google_place_id': 'https://maps.google.com/?q=Santa+Barbara+Biobio',
            'google_calificacion': 4.7,
            'google_total_resenas': 38,
            'google_calendar_conectado': True,
            'datos_bancarios': {
                'banco': 'BancoEstado',
                'tipo_cuenta': 'CuentaRUT',
                'numero_cuenta': '14567890',
                'titular': 'Pilar Meneses',
                'rut_titular': '14.567.890-K',
            },
            'servicios': [
                {
                    'id': 1,
                    'unidad_id': None,
                    'nombre': 'Wi-Fi',
                    'descripcion': '',
                    'es_adicional': False,
                    'precio': 0,
                    'precio_fmt': '$0',
                    'tipo_cobro': 'incluido',
                    'fecha_inicio': None,
                    'fecha_fin': None,
                    'activo': True,
                },
                {
                    'id': 2,
                    'unidad_id': None,
                    'nombre': 'Estacionamiento privado',
                    'descripcion': '',
                    'es_adicional': False,
                    'precio': 0,
                    'precio_fmt': '$0',
                    'tipo_cobro': 'incluido',
                    'fecha_inicio': None,
                    'fecha_fin': None,
                    'activo': True,
                },
                {
                    'id': 3,
                    'unidad_id': 1,
                    'nombre': 'Tinaja caliente privada',
                    'descripcion': '2 horas de agua caliente con vista al bosque',
                    'es_adicional': True,
                    'precio': 25000,
                    'precio_fmt': '$25.000',
                    'tipo_cobro': 'por_reserva',
                    'fecha_inicio': None,
                    'fecha_fin': None,
                    'activo': True,
                },
                {
                    'id': 4,
                    'unidad_id': None,
                    'nombre': 'Desayuno campestre',
                    'descripcion': 'Pan amasado, huevos de campo y café',
                    'es_adicional': True,
                    'precio': 8000,
                    'precio_fmt': '$8.000',
                    'tipo_cobro': 'por_persona',
                    'fecha_inicio': None,
                    'fecha_fin': None,
                    'activo': True,
                },
                {
                    'id': 5,
                    'unidad_id': 1,
                    'nombre': 'Vino de cortesía 14 de febrero',
                    'descripcion': 'Para parejas que reserven en San Valentín',
                    'es_adicional': False,
                    'precio': 0,
                    'precio_fmt': '$0',
                    'tipo_cobro': 'incluido',
                    'fecha_inicio': '2027-02-14',
                    'fecha_fin': '2027-02-14',
                    'activo': True,
                },
            ],
            'servicios_recreativos': [],
            'unidades': [
                {
                    'id': 1,
                    'origen': 'unidad_reservable',
                    'tipo_servicio': 'Cabaña',
                    'nombre_unidad': 'Cabaña Los Robles',
                    'tipo_reserva': 'Por_Exclusividad',
                    'tipo_reserva_label': 'Cabaña • Espacio completo',
                    'capacidad': 5,
                    'precio': 70000,
                    'precio_fmt': '$70.000',
                    'descripcion_camas': '1 cama matrimonial, 3 individuales',
                    'servicios': ['Wi-Fi', 'Estacionamiento privado', 'Tinaja caliente privada (+$25.000)', 'Desayuno campestre (+$8.000)'],
                    'bloqueos': [
                        {'id': 1, 'inicio': '2026-12-20', 'fin': '2026-12-22', 'motivo': 'Reserva directa por WhatsApp'},
                    ],
                    'multimedia': {'tipo': 'Imagen', 'url': 'https://images.unsplash.com/photo-1518780664697-55e3ad937233?w=800'},
                    'activa': True,
                },
                {
                    'id': 2,
                    'origen': 'unidad_reservable',
                    'tipo_servicio': 'Quincho',
                    'nombre_unidad': 'Piscina y Quincho por el día',
                    'tipo_reserva': 'Por_cupos',
                    'tipo_reserva_label': 'Quincho • Por Cupos',
                    'capacidad': 40,
                    'precio': 10000,
                    'precio_fmt': '$10.000',
                    'descripcion_camas': '',
                    'servicios': ['Wi-Fi', 'Estacionamiento privado', 'Desayuno campestre (+$8.000)'],
                    'bloqueos': [],
                    'multimedia': {'tipo': 'Imagen', 'url': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800'},
                    'activa': True,
                },
            ],
            'reservas': [
                {
                    'id': 201,
                    'viajero': 'Matías Sandoval',
                    'unidad': 'Cabaña Los Robles',
                    'fecha_inicio': '2026-12-14',
                    'fecha_fin': '2026-12-16',
                    'personas': 4,
                    'adultos': 2,
                    'ninos': 2,
                    'total_fmt': '$140.000',
                    'estado': 'Pendiente_Pago',
                },
                {
                    'id': 202,
                    'viajero': 'Fernanda Riquelme',
                    'unidad': 'Piscina y Quincho por el día',
                    'fecha_inicio': '2026-12-19',
                    'fecha_fin': '2026-12-19',
                    'personas': 6,
                    'adultos': 4,
                    'ninos': 2,
                    'total_fmt': '$60.000',
                    'estado': 'Confirmada',
                },
            ],
        },
    },
    'claudia@huicalafquen.cl': {
        'nombre': 'Claudia Núñez',
        'password': 'biotur2026',
        'emprendimiento': {
            'emprendedor': 'Claudia Núñez',
            'nombre_lugar': 'Complejo Turístico Huicalafquén',
            'categoria_id': '5',
            'categoria': 'Turismo aventura, Río y piscina',
            'categorias': ['Naturaleza', 'Aventura', 'Termas y tinajas'],
            'comuna_id': '2',
            'comuna': 'Santa Bárbara',
            'sector': 'Sector Huicalafquén',
            'ubicacion': 'Fundo Huicalafquén s/n, Santa Bárbara',
            'telefono': '+56 9 7654 3210',
            'descripcion': 'Espacio de descanso junto al río con cabañas, tinajas calientes y senderos para caminatas guiadas.',
            'foto_general_url': 'https://images.unsplash.com/photo-1449158743715-0a90ebb6d2d8?w=800',
            'video_url': '',
            'estado': 'Publicado',
            'promedio_calificacion': 4.6,
            'penalizacion_activa': False,
            'politica_cancelacion_id': '2',
            'politica_cancelacion': POLITICAS_CANCELACION_DEMO['2'],
            'google_place_id': '',
            'google_calificacion': 4.5,
            'google_total_resenas': 22,
            'google_calendar_conectado': False,
            'datos_bancarios': {
                'banco': 'Banco de Chile',
                'tipo_cuenta': 'Cuenta Vista',
                'numero_cuenta': '98765432',
                'titular': 'Claudia Núñez',
                'rut_titular': '15.234.567-8',
            },
            'servicios': [
                {
                    'id': 1,
                    'unidad_id': None,
                    'nombre': 'Acceso a río',
                    'descripcion': 'Bajada privada con zona de descanso',
                    'es_adicional': False,
                    'precio': 0,
                    'precio_fmt': '$0',
                    'tipo_cobro': 'incluido',
                    'fecha_inicio': None,
                    'fecha_fin': None,
                    'activo': True,
                },
                {
                    'id': 2,
                    'unidad_id': None,
                    'nombre': 'Estacionamiento',
                    'descripcion': '',
                    'es_adicional': False,
                    'precio': 0,
                    'precio_fmt': '$0',
                    'tipo_cobro': 'incluido',
                    'fecha_inicio': None,
                    'fecha_fin': None,
                    'activo': True,
                },
                {
                    'id': 3,
                    'unidad_id': 1,
                    'nombre': 'Tinaja caliente',
                    'descripcion': 'Uso privado de tinaja a leña durante la tarde',
                    'es_adicional': True,
                    'precio': 20000,
                    'precio_fmt': '$20.000',
                    'tipo_cobro': 'por_reserva',
                    'fecha_inicio': None,
                    'fecha_fin': None,
                    'activo': True,
                },
            ],
            'servicios_recreativos': [
                {
                    'id': 1,
                    'tipo_servicio': 'Trekking o senderismo',
                    'nombre': 'Trekking Guiado al Mirador',
                    'descripcion': 'Incluye guía local, bastones de apoyo y snack de ruta.',
                    'tipo_ocupacion': 'por_cupos',
                    'capacidad': 15,
                    'duracion_minutos': 120,
                    'hora_inicio': '09:00',
                    'hora_fin': '17:00',
                    'precio': 15000,
                    'precio_fmt': '$15.000',
                    'multimedia': {'tipo': 'Imagen', 'url': 'https://images.unsplash.com/photo-1551632811-561732d1e306?w=800'},
                    'activa': True,
                },
            ],
            'unidades': [
                {
                    'id': 1,
                    'origen': 'unidad_reservable',
                    'tipo_servicio': 'Cabaña',
                    'nombre_unidad': 'Cabaña Vista Río',
                    'tipo_reserva': 'Por_Exclusividad',
                    'tipo_reserva_label': 'Cabaña • Espacio completo',
                    'capacidad': 4,
                    'precio': 75000,
                    'precio_fmt': '$75.000',
                    'descripcion_camas': '1 cama matrimonial, 2 individuales',
                    'servicios': ['Acceso a río', 'Estacionamiento', 'Tinaja caliente (+$20.000)'],
                    'bloqueos': [],
                    'multimedia': {'tipo': 'Imagen', 'url': 'https://images.unsplash.com/photo-1449158743715-0a90ebb6d2d8?w=800'},
                    'activa': True,
                },
                {
                    'id': 2,
                    'origen': 'servicio_recreativo',
                    'tipo_servicio': 'Trekking o senderismo',
                    'nombre_unidad': 'Trekking Guiado al Mirador',
                    'tipo_reserva': 'Por_cupos',
                    'tipo_reserva_label': 'Actividad • 120 min (09:00–17:00)',
                    'capacidad': 15,
                    'duracion_minutos': 120,
                    'hora_inicio': '09:00',
                    'hora_fin': '17:00',
                    'precio': 15000,
                    'precio_fmt': '$15.000',
                    'descripcion_camas': 'Incluye guía local, bastones de apoyo y snack de ruta.',
                    'servicios': ['Acceso a río', 'Estacionamiento'],
                    'bloqueos': [],
                    'multimedia': {'tipo': 'Imagen', 'url': 'https://images.unsplash.com/photo-1551632811-561732d1e306?w=800'},
                    'activa': True,
                },
            ],
            'reservas': [
                {
                    'id': 301,
                    'viajero': 'Diego Herrera',
                    'unidad': 'Cabaña Vista Río',
                    'fecha_inicio': '2026-12-15',
                    'fecha_fin': '2026-12-17',
                    'personas': 2,
                    'adultos': 2,
                    'ninos': 0,
                    'total_fmt': '$150.000',
                    'estado': 'Pendiente_Pago',
                },
            ],
        },
    },
}

POLITICAS_CANCELACION_DEMO = {
    '1': 'Flexible (sin costo avisando con 48 horas de anticipación)',
    '2': 'Moderada (100% hasta 5 días antes; 50% después)',
    '3': 'Estricta (sin devolución con menos de 14 días de anticipación)',
}
CRITERIOS_EVALUACION_DEMO = [
    {'id': 1, 'nombre': 'Atención y hospitalidad', 'descripcion': 'Amabilidad, disposición y trato recibido.'},
    {'id': 2, 'nombre': 'Limpieza y mantenimiento', 'descripcion': 'Estado de las instalaciones y equipamiento.'},
    {'id': 3, 'nombre': 'Cumplimiento de lo ofrecido', 'descripcion': 'Correspondencia entre la publicación y el servicio recibido.'},
    {'id': 4, 'nombre': 'Calidad y seguridad', 'descripcion': 'Condiciones en las que se desarrolla el servicio.'},
    {'id': 5, 'nombre': 'Relación precio-calidad', 'descripcion': 'Valor percibido respecto al precio pagado.'},
]

RESENAS_PENDIENTES_DEMO = []

# ==============================================================================
# 2. FUNCIONES AUXILIARES
# ==============================================================================

def obtener_catalogo_completo():
    """Combina las unidades y actividades activas de EMPRENDEDORES_DEMO con el catálogo base."""
    catalogo = {}

    for correo, cuenta in EMPRENDEDORES_DEMO.items():
        emp = cuenta.get('emprendimiento')
        if not emp or emp.get('estado') != 'Publicado':
            continue

        politica_txt = emp.get(
            'politica_cancelacion',
            POLITICAS_CANCELACION_DEMO.get(emp.get('politica_cancelacion_id', '1'), POLITICAS_CANCELACION_DEMO['1']),
        )
        servicios_emp = emp.get('servicios', [])

        for u in emp.get('unidades', []):
            if not u.get('activa', True):
                continue

            uid_key = f"emp::{correo}::{u['id']}"
            nombre_u = u['nombre_unidad']

            if 'cabaña' in nombre_u.lower() or 'cabana' in nombre_u.lower():
                categoria_efectiva = 'Cabañas'
            elif u['tipo_reserva'] == 'Por_cupos':
                categoria_efectiva = 'Actividades / Cupos'
            else:
                categoria_efectiva = emp.get('categoria', 'Alojamiento')

            # Filtrar servicios aplicables a todo el lugar o a esta unidad específica
            servicios_u = [
                s for s in servicios_emp
                if s.get('activo', True) and (s.get('unidad_id') is None or s.get('unidad_id') == u['id'])
            ]
            # Respaldo si la cuenta precargada aún usa lista simple de strings
            if not servicios_u and u.get('servicios'):
                servicios_u = [
                    {
                        'id': 900 + idx,
                        'unidad_id': u['id'],
                        'nombre': txt,
                        'descripcion': '',
                        'es_adicional': False,
                        'precio': 0,
                        'precio_fmt': '$0',
                        'tipo_cobro': 'incluido',
                        'fecha_inicio': None,
                        'fecha_fin': None,
                        'activo': True,
                    }
                    for idx, txt in enumerate(u['servicios'])
                ]

            catalogo[uid_key] = {
                'id': uid_key,
                'recinto': emp['nombre_lugar'],
                'nombre_unidad': nombre_u,
                'nombre': f"{emp['nombre_lugar']} — {nombre_u}",
                'categoria': categoria_efectiva,
                'tipo': u['tipo_reserva'],
                'origen': u.get('origen', 'unidad_reservable'),
                'precio': u['precio'],
                'precio_fmt': u['precio_fmt'],
                'capacidad': u['capacidad'],
                'camas': u.get('descripcion_camas', ''),
                'foto': u.get('multimedia', {}).get('url', ''),
                'duracion_minutos': u.get('duracion_minutos'),
                'hora_inicio': u.get('hora_inicio'),
                'hora_fin': u.get('hora_fin'),
                'politica_cancelacion': politica_txt,
                'datos_bancarios': emp.get('datos_bancarios', {}),
                'promedio_calificacion': emp.get('promedio_calificacion'),
                'google_calificacion': emp.get('google_calificacion'),
                'google_total_resenas': emp.get('google_total_resenas'),
                'servicios': servicios_u,
                'bloqueos': u.get('bloqueos', []),
                'correo_emp': correo,
            }

    # Respaldo interno para tests automatizados (IDs '1' a '4')
    for uid, base in UNIDADES_CATALOGO.items():
        partes = base['nombre'].split(' — ', 1)
        catalogo[uid] = {
            'id': uid,
            'recinto': partes[0],
            'nombre_unidad': partes[1] if len(partes) > 1 else base['nombre'],
            'nombre': base['nombre'],
            'categoria': base['categoria'],
            'tipo': base['tipo'],
            'origen': 'unidad_reservable',
            'precio': base['precio'],
            'precio_fmt': f"${base['precio']:,}".replace(',', '.'),
            'capacidad': base['capacidad'],
            'camas': '1 matrimonial, 2 individuales' if base['tipo'] == 'Por_Exclusividad' else '',
            'foto': 'https://images.unsplash.com/photo-1518780664697-55e3ad937233?w=800',
            'duracion_minutos': None,
            'hora_inicio': None,
            'hora_fin': None,
            'politica_cancelacion': POLITICAS_CANCELACION_DEMO['1'],
            'datos_bancarios': {},
            'promedio_calificacion': 4.8,
            'google_calificacion': None,
            'google_total_resenas': None,
            'servicios': [],
            'bloqueos': [],
            'correo_emp': None,
        }

    return catalogo


def reservas(request):
    if 'nombre_viajero' not in request.session:
        return redirect('viajero_acceso')

    # Inicializar un recordatorio de reseña demo (visita recién terminada) para probar el pop-up
    if 'recordatorio_resena_demo' not in request.session:
        request.session['recordatorio_resena_demo'] = {
            'lugar': 'Complejo Turístico Nativo',
            'unidad': 'Cabaña Los Robles',
            'fecha_salida': '2026-12-08',
            'fecha_limite': '2026-12-23',
            'estado': 'pendiente',  # pendiente | recordar_luego | descartado | respondido
        }
        request.session.modified = True

    recordatorio = request.session['recordatorio_resena_demo']
    catalogo = obtener_catalogo_completo()
    unidades_emp = [u for u in catalogo.values() if u['correo_emp'] is not None]
    unidades_visibles = unidades_emp or list(catalogo.values())

    contexto = {
        'nombre_viajero': request.session.get('nombre_viajero'),
        'unidades_disponibles': unidades_visibles,
        'unidad_seleccionada_id': unidades_visibles[0]['id'] if unidades_visibles else '',
        'criterios_evaluacion': CRITERIOS_EVALUACION_DEMO,
        'recordatorio_resena': recordatorio if recordatorio['estado'] in ('pendiente', 'recordar_luego') else None,
        'abrir_popup_resena': (recordatorio['estado'] == 'pendiente' and request.method == 'GET'),
        'mostrar_boton_reabrir_resena': (recordatorio['estado'] == 'recordar_luego'),
    }

    if request.method == 'POST':
        accion = request.POST.get('accion', 'crear_reserva')

        # ------------------------------------------------------------------
        # ACCIÓN A: POP-UP DE RESEÑA (enviar / recordar luego / descartar)
        # ------------------------------------------------------------------
        if accion == 'accion_popup_resena':
            subaccion = request.POST.get('subaccion', 'enviar')

            if subaccion == 'recordar_luego':
                recordatorio['estado'] = 'recordar_luego'
                request.session['recordatorio_resena_demo'] = recordatorio
                request.session.modified = True
                contexto['mensaje_resena'] = 'Te recordaremos evaluar tu visita más adelante (también puedes abrirlo arriba cuando quieras).'
                contexto['abrir_popup_resena'] = False
                contexto['mostrar_boton_reabrir_resena'] = True
                return render(request, 'core/reservas.html', contexto)

            elif subaccion == 'descartar':
                recordatorio['estado'] = 'descartado'
                request.session['recordatorio_resena_demo'] = recordatorio
                request.session.modified = True
                contexto['mensaje_resena'] = 'Recordatorio descartado. No volverá a aparecer para esta estadía.'
                contexto['recordatorio_resena'] = None
                contexto['abrir_popup_resena'] = False
                contexto['mostrar_boton_reabrir_resena'] = False
                return render(request, 'core/reservas.html', contexto)

            else:
                try:
                    estrellas_gen = int(request.POST.get('estrellas_general', '0'))
                except ValueError:
                    estrellas_gen = 0

                if estrellas_gen < 1 or estrellas_gen > 5:
                    contexto['error_reserva'] = 'Debes seleccionar una calificación general entre 1 y 5 estrellas.'
                    contexto['abrir_popup_resena'] = True
                    return render(request, 'core/reservas.html', contexto)

                criterios_resp = {}
                for c in CRITERIOS_EVALUACION_DEMO:
                    val_c = request.POST.get(f"criterio_{c['id']}", '').strip()
                    if val_c.isdigit() and 1 <= int(val_c) <= 5:
                        criterios_resp[c['nombre']] = int(val_c)

                RESENAS_PENDIENTES_DEMO.append({
                    'viajero': request.session.get('nombre_viajero'),
                    'lugar': recordatorio['lugar'],
                    'estrellas': estrellas_gen,
                    'criterios': criterios_resp,
                    'comentario': request.POST.get('comentario_resena', '').strip(),
                    'estado_verificacion': 'pendiente_revision',
                })

                recordatorio['estado'] = 'respondido'
                request.session['recordatorio_resena_demo'] = recordatorio
                request.session.modified = True
                contexto['mensaje_resena'] = (
                    f'¡Gracias por tu evaluación ({estrellas_gen}/5 estrellas)! '
                    'Quedó en revisión por BioTour antes de publicarse.'
                )
                contexto['recordatorio_resena'] = None
                contexto['abrir_popup_resena'] = False
                contexto['mostrar_boton_reabrir_resena'] = False
                return render(request, 'core/reservas.html', contexto)

        # ------------------------------------------------------------------
        # ACCIÓN B: CREAR RESERVA
        # ------------------------------------------------------------------
        unidad_id = request.POST.get('id_unidad_reservable', '1')
        contexto['unidad_seleccionada_id'] = unidad_id
        contexto['abrir_popup_resena'] = False
        unidad = catalogo.get(unidad_id)
        fecha_inicio = request.POST.get('fecha_inicio', '')
        fecha_fin = request.POST.get('fecha_fin', '')
        hora_actividad = request.POST.get('hora_inicio_actividad', '').strip()
        cupon = request.POST.get('codigo_cupon', '').strip().upper()

        # Soporta adultos/niños (formulario nuevo) y cantidad_personas (tests previos)
        if 'adultos' in request.POST:
            try:
                adultos = int(request.POST.get('adultos', '1'))
                ninos = int(request.POST.get('ninos', '0'))
            except ValueError:
                adultos, ninos = 0, 0
            personas = adultos + ninos
        else:
            try:
                personas = int(request.POST.get('cantidad_personas', '1'))
            except ValueError:
                personas = 0
            adultos, ninos = personas, 0

        if not unidad:
            contexto['error_reserva'] = 'El lugar o unidad seleccionada no está disponible o fue pausada.'
            return render(request, 'core/reservas.html', contexto)

        if adultos < 1 or ninos < 0 or personas < 1 or personas > unidad['capacidad']:
            contexto['error_reserva'] = f"La cantidad total de personas debe estar entre 1 y {unidad['capacidad']}."
            return render(request, 'core/reservas.html', contexto)

        try:
            d1 = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            d2 = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
        except ValueError:
            contexto['error_reserva'] = 'Debes ingresar fechas válidas.'
            return render(request, 'core/reservas.html', contexto)

        if d2 < d1:
            contexto['error_reserva'] = 'La fecha de salida no puede ser anterior a la de llegada.'
            return render(request, 'core/reservas.html', contexto)

        # Validación de horario si es una actividad recreativa con horario configurado
        if unidad.get('hora_inicio') and unidad.get('hora_fin'):
            if not hora_actividad:
                contexto['error_reserva'] = f"Debes elegir un horario entre las {unidad['hora_inicio']} y las {unidad['hora_fin']}."
                return render(request, 'core/reservas.html', contexto)
            try:
                h_sel = datetime.strptime(hora_actividad, '%H:%M').time()
                h_min = datetime.strptime(unidad['hora_inicio'], '%H:%M').time()
                h_max = datetime.strptime(unidad['hora_fin'], '%H:%M').time()
            except ValueError:
                contexto['error_reserva'] = 'El horario elegido no es válido.'
                return render(request, 'core/reservas.html', contexto)
            if h_sel < h_min or h_sel > h_max:
                contexto['error_reserva'] = f"Esta actividad solo opera entre las {unidad['hora_inicio']} y las {unidad['hora_fin']} hrs."
                return render(request, 'core/reservas.html', contexto)

        # Validación de cruces con fechas bloqueadas
        for b in unidad.get('bloqueos', []):
            b1 = datetime.strptime(b['inicio'], '%Y-%m-%d').date()
            b2 = datetime.strptime(b['fin'], '%Y-%m-%d').date()
            if d1 <= b2 and d2 >= b1:
                contexto['error_reserva'] = (
                    f"No disponible entre el {b['inicio']} y el {b['fin']} "
                    f"({b.get('motivo', 'Fechas cerradas por el emprendedor')})."
                )
                return render(request, 'core/reservas.html', contexto)

        dias = max(1, (d2 - d1).days)

        # Validación de cupón: solo válido para Cabañas
        descuento_pct = 0
        if cupon:
            if cupon not in ('BIO15', 'CABANA15'):
                contexto['error_reserva'] = 'El código de cupón ingresado no es válido.'
                return render(request, 'core/reservas.html', contexto)
            if unidad['categoria'] != 'Cabañas':
                contexto['error_reserva'] = 'El cupón promocional solo es válido para cabañas.'
                return render(request, 'core/reservas.html', contexto)
            descuento_pct = 0.15

        # Recálculo real del precio base en el servidor
        if unidad['tipo'] == 'Por_Exclusividad':
            subtotal_base = unidad['precio'] * dias
        else:
            subtotal_base = unidad['precio'] * personas * dias

        # Recálculo real de servicios adicionales pagados en el servidor
        extras_ids = set(request.POST.getlist('servicios_adicionales'))
        total_extras = 0
        extras_contratados = []
        for s in unidad.get('servicios', []):
            if str(s['id']) in extras_ids and s.get('es_adicional') and s.get('activo', True):
                if s.get('fecha_inicio') and s.get('fecha_fin'):
                    sf1 = datetime.strptime(s['fecha_inicio'], '%Y-%m-%d').date()
                    sf2 = datetime.strptime(s['fecha_fin'], '%Y-%m-%d').date()
                    if not (d1 <= sf2 and d2 >= sf1):
                        continue
                cobro = s.get('tipo_cobro', 'por_reserva')
                if cobro == 'por_persona':
                    sub_extra = s['precio'] * personas
                elif cobro == 'por_noche':
                    sub_extra = s['precio'] * dias
                else:
                    sub_extra = s['precio']
                total_extras += sub_extra
                extras_contratados.append(f"{s['nombre']} (+${sub_extra:,})".replace(',', '.'))

        total_real = int(round(subtotal_base * (1 - descuento_pct))) + total_extras
        total_fmt = f"${total_real:,}".replace(',', '.')

        # Enviar reserva al panel del emprendedor dueño
        correo_emp = unidad.get('correo_emp')
        if correo_emp and correo_emp in EMPRENDEDORES_DEMO:
            reservas_emp = EMPRENDEDORES_DEMO[correo_emp]['emprendimiento'].setdefault('reservas', [])
            nuevo_rid = max([r['id'] for r in reservas_emp], default=400) + 1
            nueva_res = {
                'id': nuevo_rid,
                'viajero': request.session.get('nombre_viajero'),
                'unidad': unidad['nombre_unidad'],
                'fecha_inicio': fecha_inicio,
                'fecha_fin': fecha_fin,
                'hora_actividad': hora_actividad,
                'personas': personas,
                'adultos': adultos,
                'ninos': ninos,
                'extras': extras_contratados,
                'politica_cancelacion': unidad.get('politica_cancelacion'),
                'total_fmt': total_fmt,
                'estado': 'Pendiente_Pago',
            }
            reservas_emp.insert(0, nueva_res)

            if request.session.get('correo_emprendedor') == correo_emp:
                request.session['ultimo_emprendimiento'] = deepcopy(
                    EMPRENDEDORES_DEMO[correo_emp]['emprendimiento']
                )
                request.session.modified = True

        contexto['reserva_confirmada'] = {
            'viajero': request.session.get('nombre_viajero'),
            'unidad': unidad['nombre'],
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin,
            'hora_actividad': hora_actividad,
            'personas': personas,
            'adultos': adultos,
            'ninos': ninos,
            'extras': extras_contratados,
            'politica': unidad.get('politica_cancelacion'),
            'datos_bancarios': unidad.get('datos_bancarios'),
            'cupon': cupon,
            'total': total_fmt,
        }

    return render(request, 'core/reservas.html', contexto)


def _crear_reservas_demo(unidades):
    """Genera reservas de prueba vinculadas a las unidades recién publicadas."""
    if not unidades:
        return []
    u1 = unidades[0]
    lista = [
        {
            'id': 101,
            'viajero': 'Camila Fuentes',
            'unidad': u1['nombre_unidad'],
            'fecha_inicio': '2026-12-12',
            'fecha_fin': '2026-12-14',
            'personas': min(2, u1['capacidad']),
            'total_fmt': u1['precio_fmt'],
            'estado': 'Pendiente_Pago',
        }
    ]
    if len(unidades) > 1:
        u2 = unidades[1]
        lista.append({
            'id': 102,
            'viajero': 'Roberto Alarcón',
            'unidad': u2['nombre_unidad'],
            'fecha_inicio': '2026-12-18',
            'fecha_fin': '2026-12-18',
            'personas': min(4, u2['capacidad']),
            'total_fmt': u2['precio_fmt'],
            'estado': 'Confirmada',
        })
    return lista


# ==============================================================================
# 3. VISTAS PRINCIPALES Y MÓDULO VIAJEROS
# ==============================================================================

def index(request):
    return render(request, 'core/index.html')


def viajero_acceso(request):
    contexto = {}

    if request.method == 'POST':
        accion = request.POST.get('accion')

        if accion == 'registro':
            nombre = request.POST.get('nombre', '').strip()
            apellido = request.POST.get('apellido_paterno', '').strip()
            password = request.POST.get('password', '')

            if len(password) < 8:
                contexto['error_acceso'] = 'La contraseña debe tener al menos 8 caracteres.'
                return render(request, 'core/viajero_acceso.html', contexto)

            request.session['nombre_viajero'] = f"{nombre} {apellido}".strip() or 'Viajero'
            request.session['intentos_fallidos'] = 0
            return redirect('reservas')

        elif accion == 'login':
            contexto['tab_activa'] = 'login'
            intentos = request.session.get('intentos_fallidos', 0)

            if intentos >= 3:
                contexto['error_acceso'] = 'Cuenta bloqueada temporalmente tras 3 intentos fallidos.'
                return render(request, 'core/viajero_acceso.html', contexto)

            correo = request.POST.get('correo', '').strip()
            password = request.POST.get('password', '')

            if len(password) < 8:
                request.session['intentos_fallidos'] = intentos + 1
                contexto['error_acceso'] = f'Correo o contraseña incorrectos (intento {intentos + 1} de 3).'
                return render(request, 'core/viajero_acceso.html', contexto)

            request.session['nombre_viajero'] = correo.split('@')[0] or 'Viajero'
            request.session['intentos_fallidos'] = 0
            return redirect('reservas')

    return render(request, 'core/viajero_acceso.html', contexto)


def reservas(request):
    if 'nombre_viajero' not in request.session:
        return redirect('viajero_acceso')

    catalogo = obtener_catalogo_completo()

    # Mostramos en el <select> solo las unidades activas de EMPRENDEDORES_DEMO (Pilar, Claudia y nuevas).
    # Si quieres incluir también "Parcela de Juanito" en pantalla, cambia por: list(catalogo.values())
    unidades_emp = [u for u in catalogo.values() if u['correo_emp'] is not None]
    contexto = {
        'nombre_viajero': request.session.get('nombre_viajero'),
        'unidades_disponibles': unidades_emp or list(catalogo.values()),
    }

    if request.method == 'POST':
        unidad_id = request.POST.get('id_unidad_reservable', '1')
        unidad = catalogo.get(unidad_id)
        fecha_inicio = request.POST.get('fecha_inicio', '')
        fecha_fin = request.POST.get('fecha_fin', '')
        cupon = request.POST.get('codigo_cupon', '').strip().upper()

        try:
            personas = int(request.POST.get('cantidad_personas', '1'))
        except ValueError:
            personas = 0

        if not unidad:
            contexto['error_reserva'] = 'La unidad seleccionada no existe o fue pausada.'
            return render(request, 'core/reservas.html', contexto)

        if personas < 1 or personas > unidad['capacidad']:
            contexto['error_reserva'] = f"La cantidad de personas debe estar entre 1 y {unidad['capacidad']}."
            return render(request, 'core/reservas.html', contexto)

        # Validación de fechas y cálculo de días en el servidor
        try:
            d1 = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            d2 = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
        except ValueError:
            contexto['error_reserva'] = 'Debes ingresar fechas válidas.'
            return render(request, 'core/reservas.html', contexto)

        if d2 < d1:
            contexto['error_reserva'] = 'La fecha de término no puede ser anterior a la de inicio.'
            return render(request, 'core/reservas.html', contexto)

        # Validación de cruces con Bloqueo_fecha del emprendedor
        for b in unidad.get('bloqueos', []):
            b1 = datetime.strptime(b['inicio'], '%Y-%m-%d').date()
            b2 = datetime.strptime(b['fin'], '%Y-%m-%d').date()
            if d1 <= b2 and d2 >= b1:
                contexto['error_reserva'] = (
                    f"La unidad no está disponible entre {b['inicio']} y {b['fin']} "
                    f"(Bloqueo registrado: {b.get('motivo', 'No disponible')})."
                )
                return render(request, 'core/reservas.html', contexto)

        dias = max(1, (d2 - d1).days)

        # Validación de cupón: solo válido para Cabañas
        descuento_pct = 0
        if cupon:
            if cupon not in ('BIO15', 'CABANA15'):
                contexto['error_reserva'] = 'El código de cupón ingresado no es válido.'
                return render(request, 'core/reservas.html', contexto)
            if unidad['categoria'] != 'Cabañas':
                contexto['error_reserva'] = 'El cupón promocional solo es válido para cabañas.'
                return render(request, 'core/reservas.html', contexto)
            descuento_pct = 0.15

        # Recálculo real del precio en el servidor (ignora el campo oculto precio_final)
        if unidad['tipo'] == 'Por_Exclusividad':
            subtotal = unidad['precio'] * dias
        else:
            subtotal = unidad['precio'] * personas * dias

        total_real = int(round(subtotal * (1 - descuento_pct)))
        total_fmt = f"${total_real:,}".replace(',', '.')

        # Registrar también la reserva en el panel del emprendedor dueño
        correo_emp = unidad.get('correo_emp')
        if correo_emp and correo_emp in EMPRENDEDORES_DEMO:
            reservas_emp = EMPRENDEDORES_DEMO[correo_emp]['emprendimiento'].setdefault('reservas', [])
            nuevo_rid = max([r['id'] for r in reservas_emp], default=400) + 1
            nueva_res = {
                'id': nuevo_rid,
                'viajero': request.session.get('nombre_viajero'),
                'unidad': unidad['nombre_unidad'],
                'fecha_inicio': fecha_inicio,
                'fecha_fin': fecha_fin,
                'personas': personas,
                'total_fmt': total_fmt,
                'estado': 'Pendiente_Pago',
            }
            reservas_emp.insert(0, nueva_res)

            if request.session.get('correo_emprendedor') == correo_emp:
                request.session['ultimo_emprendimiento'] = deepcopy(
                    EMPRENDEDORES_DEMO[correo_emp]['emprendimiento']
                )
                request.session.modified = True

        contexto['reserva_confirmada'] = {
            'viajero': request.session.get('nombre_viajero'),
            'unidad': unidad['nombre'],
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin,
            'personas': personas,
            'cupon': cupon,
            'total': total_fmt,
        }

    return render(request, 'core/reservas.html', contexto)


# ==============================================================================
# 4. MÓDULO EMPRENDEDORES (REGISTRO / LOGIN / PUBLICACIÓN / PANEL)
# ==============================================================================

def emprendedor_registro(request):
    contexto = {}

    if request.method == 'POST':
        accion = request.POST.get('accion', 'registro')

        # Inicio de sesión momentáneo (sin BD)
        if accion == 'login':
            contexto['tab_activa'] = 'login'
            intentos = request.session.get('intentos_emp', 0)

            if intentos >= 3:
                contexto['error_login'] = 'Acceso bloqueado temporalmente tras 3 intentos fallidos.'
                return render(request, 'core/emprendedor_registro.html', contexto)

            correo = request.POST.get('correo_login', '').strip().lower()
            password = request.POST.get('password_login', '')
            cuenta = EMPRENDEDORES_DEMO.get(correo)

            if not cuenta or cuenta['password'] != password:
                request.session['intentos_emp'] = intentos + 1
                contexto['error_login'] = f'Correo o contraseña incorrectos (intento {intentos + 1} de 3).'
                return render(request, 'core/emprendedor_registro.html', contexto)

            request.session['intentos_emp'] = 0
            request.session['nombre_emprendedor'] = cuenta['nombre']
            request.session['correo_emprendedor'] = correo
            request.session['ultimo_emprendimiento'] = deepcopy(cuenta['emprendimiento'])
            request.session.modified = True
            return redirect('emprendedor_panel')

        # Registro (Paso 1)
        nombre = request.POST.get('nombre', 'Emprendedor').strip() or 'Emprendedor'
        correo = request.POST.get('correo', '').strip().lower()
        password = request.POST.get('password', '')

        request.session['nombre_emprendedor'] = nombre
        if correo:
            request.session['correo_emprendedor'] = correo
        if password:
            request.session['password_emprendedor'] = password
        return redirect('emprendimiento_registro')

    return render(request, 'core/emprendedor_registro.html', contexto)



def emprendimiento_registro(request):
    nombre = request.session.get('nombre_emprendedor', 'Emprendedor')
    contexto = {
        'nombre_emprendedor': nombre,
    }

    if request.method == 'POST':
        estado_raw = request.POST.get('estado_publicacion', 'publicado').strip().lower()
        es_borrador = (estado_raw == 'borrador')
        estado_label = 'Borrador' if es_borrador else 'Publicado'

        # ------------------------------------------------------------------
        # PASO 1: LUGAR TURÍSTICO
        # ------------------------------------------------------------------
        nombre_lugar = request.POST.get('nombre_lugar', '').strip()
        comuna_id = request.POST.get('id_comuna', '2')
        sector = request.POST.get('sector', '').strip()
        ubicacion = request.POST.get('ubicacion', '').strip()
        telefono_lugar = request.POST.get('telefono_lugar', '').strip()
        categorias = request.POST.getlist('categorias')
        descripcion = request.POST.get('descripcion', '').strip()
        foto_general_url = request.POST.get('foto_general_url', '').strip()
        video_url = request.POST.get('video_url', '').strip()

        if not nombre_lugar or not descripcion:
            contexto['error_publicacion'] = 'En el Paso 1 debes completar el nombre y la descripción de tu lugar.'
            return render(request, 'core/emprendimiento_registro.html', contexto)

        if not es_borrador and (not ubicacion or not telefono_lugar or not foto_general_url):
            contexto['error_publicacion'] = 'En el Paso 1 completa la dirección, el teléfono de contacto y la foto principal del lugar.'
            return render(request, 'core/emprendimiento_registro.html', contexto)

        # ------------------------------------------------------------------
        # PASO 2: UNIDADES RESERVABLES (Alojamientos / Espacios)
        # ------------------------------------------------------------------
        posee_alojamientos = request.POST.get('posee_alojamientos', 'si') == 'si'
        indices_u_raw = request.POST.get('indices_unidades', '')
        indices_u = [i.strip() for i in indices_u_raw.split(',') if i.strip()] if posee_alojamientos else []

        unidades_creadas = []
        mapa_idx_a_unidad_id = {}
        next_unit_id = 1

        for idx in indices_u:
            nombre_u = request.POST.get(f'unidad_{idx}_nombre', '').strip()
            if not nombre_u:
                continue

            tipo_servicio_u = request.POST.get(f'unidad_{idx}_tipo_servicio', 'Cabaña').strip()
            tipo_ocup = request.POST.get(f'unidad_{idx}_tipo_ocupacion', 'ocupacion_completa')
            if tipo_ocup == 'por_cupos':
                tipo_reserva = 'Por_cupos'
                tipo_reserva_label = f'{tipo_servicio_u} • Por Cupos'
            else:
                tipo_reserva = 'Por_Exclusividad'
                tipo_reserva_label = f'{tipo_servicio_u} • Espacio completo'

            try:
                capacidad = int(request.POST.get(f'unidad_{idx}_capacidad', '1'))
                precio = int(request.POST.get(f'unidad_{idx}_precio', '0'))
            except ValueError:
                contexto['error_publicacion'] = f'Revisa la capacidad y el valor en "{nombre_u}".'
                return render(request, 'core/emprendimiento_registro.html', contexto)

            if capacidad < 1 or precio < 1000:
                contexto['error_publicacion'] = f'"{nombre_u}" debe tener capacidad mínima de 1 persona y valor desde $1.000.'
                return render(request, 'core/emprendimiento_registro.html', contexto)

            url_archivo = request.POST.get(f'unidad_{idx}_url_archivo', '').strip()
            if not es_borrador and not url_archivo:
                contexto['error_publicacion'] = f'Debes agregar una foto para "{nombre_u}".'
                return render(request, 'core/emprendimiento_registro.html', contexto)

            desc_u = request.POST.get(f'unidad_{idx}_descripcion', '').strip()

            # Bloqueo de fechas inicial opcional (con motivo)
            b_inicio = request.POST.get(f'unidad_{idx}_bloqueo_inicio', '').strip()
            b_fin = request.POST.get(f'unidad_{idx}_bloqueo_fin', '').strip()
            b_motivo = request.POST.get(f'unidad_{idx}_bloqueo_motivo', '').strip() or 'Bloqueo inicial'
            bloqueos = []
            if b_inicio or b_fin:
                if not (b_inicio and b_fin):
                    contexto['error_publicacion'] = f'En "{nombre_u}" debes indicar fecha de inicio y término para el bloqueo.'
                    return render(request, 'core/emprendimiento_registro.html', contexto)
                try:
                    d1 = datetime.strptime(b_inicio, '%Y-%m-%d').date()
                    d2 = datetime.strptime(b_fin, '%Y-%m-%d').date()
                except ValueError:
                    contexto['error_publicacion'] = f'Las fechas de bloqueo en "{nombre_u}" no son válidas.'
                    return render(request, 'core/emprendimiento_registro.html', contexto)
                if d2 < d1:
                    contexto['error_publicacion'] = f'En "{nombre_u}", la fecha de término del bloqueo no puede ser anterior al inicio.'
                    return render(request, 'core/emprendimiento_registro.html', contexto)
                bloqueos.append({
                    'id': 1,
                    'inicio': b_inicio,
                    'fin': b_fin,
                    'motivo': b_motivo,
                })

            unidades_creadas.append({
                'id': next_unit_id,
                'origen': 'unidad_reservable',
                'tipo_servicio': tipo_servicio_u,
                'nombre_unidad': nombre_u,
                'tipo_reserva': tipo_reserva,
                'tipo_reserva_label': tipo_reserva_label,
                'capacidad': capacidad,
                'precio': precio,
                'precio_fmt': f"${precio:,}".replace(',', '.'),
                'descripcion_camas': desc_u,
                'servicios': [],
                'bloqueos': bloqueos,
                'multimedia': {'tipo': 'Imagen', 'url': url_archivo or foto_general_url},
                'activa': request.POST.get(f'unidad_{idx}_activa') == 'on',
            })
            mapa_idx_a_unidad_id[idx] = next_unit_id
            next_unit_id += 1

        # ------------------------------------------------------------------
        # PASO 3: SERVICIOS (fijos, adicionales pagados y fechas especiales)
        # ------------------------------------------------------------------
        posee_servicios = request.POST.get('posee_servicios', 'no') == 'si'
        servicios_creados = []
        next_serv_id = 1

        if posee_servicios:
            # 3.1 Comodidades rápidas incluidas en todo el lugar
            for nombre_gen in request.POST.getlist('servicios_incluidos_generales'):
                servicios_creados.append({
                    'id': next_serv_id,
                    'unidad_id': None,
                    'nombre': nombre_gen,
                    'descripcion': '',
                    'es_adicional': False,
                    'precio': 0,
                    'precio_fmt': '$0',
                    'tipo_cobro': 'incluido',
                    'fecha_inicio': None,
                    'fecha_fin': None,
                    'activo': True,
                })
                next_serv_id += 1

            # 3.2 Servicios puntuales (por cabaña, adicionales pagados o fechas especiales)
            indices_s_raw = request.POST.get('indices_servicios', '')
            indices_s = [i.strip() for i in indices_s_raw.split(',') if i.strip()]

            for idx in indices_s:
                nombre_s = request.POST.get(f'servicio_{idx}_nombre', '').strip()
                if not nombre_s:
                    continue

                unidad_ref_raw = request.POST.get(f'servicio_{idx}_unidad_ref', '').strip()
                unidad_id_asociada = mapa_idx_a_unidad_id.get(unidad_ref_raw) if unidad_ref_raw else None

                tipo_cobro = request.POST.get(f'servicio_{idx}_tipo_cobro', 'incluido')
                if tipo_cobro not in ('incluido', 'por_reserva', 'por_persona', 'por_noche'):
                    tipo_cobro = 'incluido'

                es_adicional = (tipo_cobro != 'incluido')
                if es_adicional:
                    try:
                        precio_s = int(request.POST.get(f'servicio_{idx}_precio', '0'))
                    except ValueError:
                        contexto['error_publicacion'] = f'Revisa el valor del servicio "{nombre_s}".'
                        return render(request, 'core/emprendimiento_registro.html', contexto)
                    if precio_s < 1000:
                        contexto['error_publicacion'] = f'El servicio adicional "{nombre_s}" debe tener un valor desde $1.000.'
                        return render(request, 'core/emprendimiento_registro.html', contexto)
                else:
                    precio_s = 0

                desc_s = request.POST.get(f'servicio_{idx}_descripcion', '').strip()
                es_fecha_esp = request.POST.get(f'servicio_{idx}_es_fecha_especial') == 'on'
                f_inicio = None
                f_fin = None

                if es_fecha_esp:
                    f_inicio = request.POST.get(f'servicio_{idx}_fecha_inicio', '').strip()
                    f_fin = request.POST.get(f'servicio_{idx}_fecha_fin', '').strip()
                    try:
                        d1 = datetime.strptime(f_inicio, '%Y-%m-%d').date()
                        d2 = datetime.strptime(f_fin, '%Y-%m-%d').date()
                    except ValueError:
                        contexto['error_publicacion'] = f'Ingresa fechas válidas para el servicio especial "{nombre_s}".'
                        return render(request, 'core/emprendimiento_registro.html', contexto)
                    if d2 < d1:
                        contexto['error_publicacion'] = f'En "{nombre_s}", la fecha de término no puede ser anterior al inicio.'
                        return render(request, 'core/emprendimiento_registro.html', contexto)

                servicios_creados.append({
                    'id': next_serv_id,
                    'unidad_id': unidad_id_asociada,
                    'nombre': nombre_s,
                    'descripcion': desc_s,
                    'es_adicional': es_adicional,
                    'precio': precio_s,
                    'precio_fmt': f"${precio_s:,}".replace(',', '.'),
                    'tipo_cobro': tipo_cobro,
                    'fecha_inicio': f_inicio,
                    'fecha_fin': f_fin,
                    'activo': True,
                })
                next_serv_id += 1

        # Vincular etiquetas legibles de servicios a cada alojamiento para mostrarlas en el panel actual
        for s in servicios_creados:
            etiqueta = s['nombre']
            if s['es_adicional']:
                etiqueta += f" (+{s['precio_fmt']})"
            if s['fecha_inicio']:
                etiqueta += f" [{s['fecha_inicio']} al {s['fecha_fin']}]"

            for u in unidades_creadas:
                if s['unidad_id'] is None or s['unidad_id'] == u['id']:
                    u['servicios'].append(etiqueta)

        # ------------------------------------------------------------------
        # PASO 4: SERVICIOS RECREATIVOS (Actividades con duración y horario)
        # ------------------------------------------------------------------
        posee_recreativos = request.POST.get('posee_recreativos', 'no') == 'si'
        indices_r_raw = request.POST.get('indices_recreativos', '')
        indices_r = [i.strip() for i in indices_r_raw.split(',') if i.strip()] if posee_recreativos else []

        recreativos_creados = []
        next_rec_id = 1

        for idx in indices_r:
            nombre_r = request.POST.get(f'recreativo_{idx}_nombre', '').strip()
            if not nombre_r:
                continue

            tipo_srv_r = request.POST.get(f'recreativo_{idx}_tipo_servicio', 'Actividad recreativa').strip()
            try:
                capacidad_r = int(request.POST.get(f'recreativo_{idx}_capacidad', '1'))
                duracion_r = int(request.POST.get(f'recreativo_{idx}_duracion', '60'))
                precio_r = int(request.POST.get(f'recreativo_{idx}_precio', '0'))
            except ValueError:
                contexto['error_publicacion'] = f'Revisa cupos, duración y valor en la actividad "{nombre_r}".'
                return render(request, 'core/emprendimiento_registro.html', contexto)

            if capacidad_r < 1 or duracion_r < 15 or precio_r < 1000:
                contexto['error_publicacion'] = f'"{nombre_r}" debe tener mínimo 1 cupo, 15 minutos de duración y valor desde $1.000.'
                return render(request, 'core/emprendimiento_registro.html', contexto)

            hora_inicio = request.POST.get(f'recreativo_{idx}_hora_inicio', '').strip()
            hora_fin = request.POST.get(f'recreativo_{idx}_hora_fin', '').strip()
            try:
                h1 = datetime.strptime(hora_inicio, '%H:%M')
                h2 = datetime.strptime(hora_fin, '%H:%M')
            except ValueError:
                contexto['error_publicacion'] = f'Ingresa horarios válidos de inicio y término para "{nombre_r}".'
                return render(request, 'core/emprendimiento_registro.html', contexto)

            if h2 <= h1:
                contexto['error_publicacion'] = f'En "{nombre_r}", el horario de término debe ser posterior al de inicio.'
                return render(request, 'core/emprendimiento_registro.html', contexto)

            url_r = request.POST.get(f'recreativo_{idx}_url_archivo', '').strip()
            if not es_borrador and not url_r:
                contexto['error_publicacion'] = f'Debes agregar una foto para la actividad "{nombre_r}".'
                return render(request, 'core/emprendimiento_registro.html', contexto)

            desc_r = request.POST.get(f'recreativo_{idx}_descripcion', '').strip()
            activa_r = request.POST.get(f'recreativo_{idx}_activa') == 'on'

            rec_item = {
                'id': next_rec_id,
                'tipo_servicio': tipo_srv_r,
                'nombre': nombre_r,
                'descripcion': desc_r,
                'tipo_ocupacion': 'por_cupos',
                'capacidad': capacidad_r,
                'duracion_minutos': duracion_r,
                'hora_inicio': hora_inicio,
                'hora_fin': hora_fin,
                'precio': precio_r,
                'precio_fmt': f"${precio_r:,}".replace(',', '.'),
                'multimedia': {'tipo': 'Imagen', 'url': url_r or foto_general_url},
                'activa': activa_r,
            }
            recreativos_creados.append(rec_item)
            next_rec_id += 1

            # También se refleja en `unidades_creadas` para que el panel y /reservas/ la muestren de inmediato
            unidades_creadas.append({
                'id': next_unit_id,
                'origen': 'servicio_recreativo',
                'tipo_servicio': tipo_srv_r,
                'nombre_unidad': nombre_r,
                'tipo_reserva': 'Por_cupos',
                'tipo_reserva_label': f'Actividad • {duracion_r} min ({hora_inicio}–{hora_fin})',
                'capacidad': capacidad_r,
                'precio': precio_r,
                'precio_fmt': f"${precio_r:,}".replace(',', '.'),
                'descripcion_camas': desc_r,
                'duracion_minutos': duracion_r,
                'hora_inicio': hora_inicio,
                'hora_fin': hora_fin,
                'servicios': [],
                'bloqueos': [],
                'multimedia': {'tipo': 'Imagen', 'url': url_r or foto_general_url},
                'activa': activa_r,
            })
            next_unit_id += 1

        if not es_borrador and not unidades_creadas:
            contexto['error_publicacion'] = 'Debes registrar al menos un alojamiento (Paso 2) o una actividad recreativa (Paso 4).'
            return render(request, 'core/emprendimiento_registro.html', contexto)

        # ------------------------------------------------------------------
        # PASO 5: POLÍTICA DE CANCELACIÓN, DATOS BANCARIOS Y GOOGLE
        # ------------------------------------------------------------------
        politica_id = request.POST.get('politica_cancelacion_id', '1')
        banco = request.POST.get('banco', '').strip()
        tipo_cuenta = request.POST.get('tipo_cuenta', '').strip()
        numero_cuenta = request.POST.get('numero_cuenta', '').strip()
        titular = request.POST.get('titular', '').strip()
        rut_titular = request.POST.get('rut_titular', '').strip()
        google_place_id = request.POST.get('google_place_id', '').strip()

        if not es_borrador and not all([banco, tipo_cuenta, numero_cuenta, titular, rut_titular]):
            contexto['error_publicacion'] = 'En el Paso 5 completa tus datos bancarios para recibir las transferencias.'
            return render(request, 'core/emprendimiento_registro.html', contexto)

        categoria_resumen = ', '.join(categorias) if categorias else 'Turismo Biobío'

        emprendimiento = {
            'emprendedor': nombre,
            'nombre_lugar': nombre_lugar,
            'categoria': categoria_resumen,
            'categorias': categorias,
            'comuna_id': comuna_id,
            'comuna': COMUNAS_DEMO.get(comuna_id, 'Santa Bárbara'),
            'sector': sector,
            'ubicacion': ubicacion,
            'telefono': telefono_lugar,
            'descripcion': descripcion,
            'foto_general_url': foto_general_url,
            'video_url': video_url,
            'politica_cancelacion_id': politica_id,
            'politica_cancelacion': POLITICAS_CANCELACION_DEMO.get(politica_id, POLITICAS_CANCELACION_DEMO['1']),
            'google_place_id': google_place_id,
            'datos_bancarios': {
                'banco': banco,
                'tipo_cuenta': tipo_cuenta,
                'numero_cuenta': numero_cuenta,
                'titular': titular,
                'rut_titular': rut_titular,
            },
            'estado': estado_label,
            'promedio_calificacion': None,
            'penalizacion_activa': False,
            'unidades': unidades_creadas,
            'servicios': servicios_creados,
            'servicios_recreativos': recreativos_creados,
            'reservas': [] if es_borrador else _crear_reservas_demo(unidades_creadas),
        }

        correo_emp = request.session.get('correo_emprendedor')
        if not correo_emp:
            slug = nombre_lugar.lower().replace(' ', '_')
            correo_emp = f"{slug}@demo.cl"
            request.session['correo_emprendedor'] = correo_emp

        EMPRENDEDORES_DEMO[correo_emp] = {
            'nombre': nombre,
            'password': request.session.get('password_emprendedor', 'biotur2026'),
            'emprendimiento': deepcopy(emprendimiento),
        }

        request.session['ultimo_emprendimiento'] = emprendimiento
        request.session['recien_publicado'] = True
        request.session.modified = True
        return redirect('emprendedor_panel')

    return render(request, 'core/emprendimiento_registro.html', contexto)

def emprendedor_panel(request):
    emprendimiento = request.session.get('ultimo_emprendimiento')

    if not emprendimiento:
        return redirect('emprendimiento_registro')

    # Valores por defecto seguros para cuentas precargadas (Pilar, Claudia)
    emprendimiento.setdefault('politica_cancelacion_id', '1')
    emprendimiento.setdefault(
        'politica_cancelacion',
        POLITICAS_CANCELACION_DEMO.get(emprendimiento['politica_cancelacion_id'], POLITICAS_CANCELACION_DEMO['1']),
    )
    emprendimiento.setdefault('datos_bancarios', {})
    emprendimiento.setdefault('servicios', [])
    emprendimiento.setdefault('servicios_recreativos', [])
    emprendimiento.setdefault('google_calendar_conectado', False)

    mensaje_ok = None
    mensaje_error = None
    tab_activa = 'unidades'

    if request.session.pop('recien_publicado', False):
        if emprendimiento.get('estado') == 'Borrador':
            mensaje_ok = f'Tu emprendimiento "{emprendimiento["nombre_lugar"]}" se guardó como Borrador. Cuando estés listo, publícalo con el botón verde de arriba.'
        else:
            mensaje_ok = f'¡Tu emprendimiento "{emprendimiento["nombre_lugar"]}" ya está publicado en BioTour! Desde aquí puedes administrarlo.'

    if request.method == 'POST':
        accion = request.POST.get('accion', '')

        # 1. Cambiar estado general del lugar (Borrador / Publicado / Pausado)
        if accion == 'cambiar_estado_lugar':
            nuevo_estado = request.POST.get('nuevo_estado_lugar', '')
            if nuevo_estado in ('Publicado', 'Pausado'):
                emprendimiento['estado'] = nuevo_estado
                if nuevo_estado == 'Publicado':
                    mensaje_ok = f'"{emprendimiento["nombre_lugar"]}" ahora está publicado y visible para los viajeros.'
                else:
                    mensaje_ok = f'"{emprendimiento["nombre_lugar"]}" fue pausado temporalmente. Nadie podrá reservar hasta que lo vuelvas a publicar.'

        # 2. Editar información general del lugar
        elif accion == 'editar_lugar':
            tab_activa = 'config'
            nombre_lugar = request.POST.get('nombre_lugar', '').strip()
            comuna_id = request.POST.get('id_comuna', emprendimiento.get('comuna_id', '2'))
            ubicacion = request.POST.get('ubicacion', '').strip()
            telefono = request.POST.get('telefono', '').strip()
            descripcion = request.POST.get('descripcion', '').strip()

            if not nombre_lugar or not descripcion:
                mensaje_error = 'El nombre y la descripción del lugar no pueden quedar vacíos.'
            else:
                emprendimiento['nombre_lugar'] = nombre_lugar
                emprendimiento['comuna_id'] = comuna_id
                emprendimiento['comuna'] = COMUNAS_DEMO.get(comuna_id, 'Santa Bárbara')
                emprendimiento['ubicacion'] = ubicacion
                emprendimiento['telefono'] = telefono
                emprendimiento['descripcion'] = descripcion
                mensaje_ok = 'Datos generales de tu lugar actualizados correctamente.'

        # 3. Editar política de cancelación, datos bancarios y Google Maps
        elif accion == 'editar_politica_pagos':
            tab_activa = 'config'
            pol_id = request.POST.get('politica_cancelacion_id', '1')
            emprendimiento['politica_cancelacion_id'] = pol_id
            emprendimiento['politica_cancelacion'] = POLITICAS_CANCELACION_DEMO.get(
                pol_id, POLITICAS_CANCELACION_DEMO['1']
            )
            emprendimiento['datos_bancarios'] = {
                'banco': request.POST.get('banco', '').strip(),
                'tipo_cuenta': request.POST.get('tipo_cuenta', '').strip(),
                'numero_cuenta': request.POST.get('numero_cuenta', '').strip(),
                'titular': request.POST.get('titular', '').strip(),
                'rut_titular': request.POST.get('rut_titular', '').strip(),
            }
            emprendimiento['google_place_id'] = request.POST.get('google_place_id', '').strip()
            mensaje_ok = 'Política de cancelación, cuenta bancaria y enlace de Google Maps guardados.'

        # 4. Conectar / desconectar Google Calendar (simulación de prototipo)
        elif accion == 'toggle_google_calendar':
            tab_activa = 'config'
            nuevo = not emprendimiento.get('google_calendar_conectado', False)
            emprendimiento['google_calendar_conectado'] = nuevo
            mensaje_ok = (
                'Calendario de Google conectado en modo demostración.'
                if nuevo
                else 'Calendario de Google desconectado.'
            )

        # 5. Activar o pausar una unidad o actividad
        elif accion == 'toggle_unidad':
            try:
                uid = int(request.POST.get('unidad_id', '0'))
            except ValueError:
                uid = 0
            for u in emprendimiento['unidades']:
                if u['id'] == uid:
                    u['activa'] = not u['activa']
                    estado_txt = 'activada nuevamente' if u['activa'] else 'pausada temporalmente'
                    mensaje_ok = f'"{u["nombre_unidad"]}" fue {estado_txt}.'
                    break

        # 6. Editar precio, capacidad y horarios de una unidad o actividad
        elif accion == 'editar_unidad':
            try:
                uid = int(request.POST.get('unidad_id', '0'))
                nuevo_precio = int(request.POST.get('precio', '0'))
                nueva_cap = int(request.POST.get('capacidad', '0'))
            except ValueError:
                uid, nuevo_precio, nueva_cap = 0, 0, 0

            if nuevo_precio < 1000 or nueva_cap < 1:
                mensaje_error = 'El valor debe ser desde $1.000 y la capacidad mínima de 1 persona.'
            else:
                for u in emprendimiento['unidades']:
                    if u['id'] == uid:
                        u['precio'] = nuevo_precio
                        u['precio_fmt'] = f"${nuevo_precio:,}".replace(',', '.')
                        u['capacidad'] = nueva_cap
                        h_ini = request.POST.get('hora_inicio', '').strip()
                        h_fin = request.POST.get('hora_fin', '').strip()
                        if h_ini and h_fin:
                            u['hora_inicio'] = h_ini
                            u['hora_fin'] = h_fin
                            dur = u.get('duracion_minutos', 60)
                            u['tipo_reserva_label'] = f'Actividad • {dur} min ({h_ini}–{h_fin})'
                        mensaje_ok = f'Se actualizaron los datos de "{u["nombre_unidad"]}".'
                        break

        # 7. Agregar nuevo alojamiento / espacio
        elif accion == 'agregar_unidad':
            nombre_u = request.POST.get('nombre_unidad', '').strip()
            tipo_reserva = request.POST.get('tipo_reserva', 'Por_Exclusividad')
            url_archivo = request.POST.get('url_archivo', '').strip()
            camas = request.POST.get('descripcion_camas', '').strip() if tipo_reserva == 'Por_Exclusividad' else ''
            try:
                capacidad = int(request.POST.get('capacidad', '1'))
                precio = int(request.POST.get('precio', '0'))
            except ValueError:
                capacidad, precio = 0, 0

            if not nombre_u or not url_archivo or capacidad < 1 or precio < 1000:
                mensaje_error = 'Completa nombre, foto obligatoria, capacidad mínima (1) y valor desde $1.000.'
            else:
                nuevo_id = max([u['id'] for u in emprendimiento['unidades']], default=0) + 1
                emprendimiento['unidades'].append({
                    'id': nuevo_id,
                    'origen': 'unidad_reservable',
                    'nombre_unidad': nombre_u,
                    'tipo_reserva': tipo_reserva,
                    'tipo_reserva_label': 'Espacio completo' if tipo_reserva == 'Por_Exclusividad' else 'Por Cupos',
                    'capacidad': capacidad,
                    'precio': precio,
                    'precio_fmt': f"${precio:,}".replace(',', '.'),
                    'descripcion_camas': camas,
                    'servicios': [],
                    'bloqueos': [],
                    'multimedia': {'tipo': 'Imagen', 'url': url_archivo},
                    'activa': True,
                })
                mensaje_ok = f'Se agregó "{nombre_u}" a tu emprendimiento.'

        # 8. Agregar nueva actividad recreativa (servicio_recreativo)
        elif accion == 'agregar_recreativo':
            nombre_r = request.POST.get('nombre_recreativo', '').strip()
            url_r = request.POST.get('url_archivo', '').strip()
            desc_r = request.POST.get('descripcion', '').strip()
            h_ini = request.POST.get('hora_inicio', '').strip()
            h_fin = request.POST.get('hora_fin', '').strip()
            try:
                capacidad = int(request.POST.get('capacidad', '1'))
                duracion = int(request.POST.get('duracion_minutos', '60'))
                precio = int(request.POST.get('precio', '0'))
                t1 = datetime.strptime(h_ini, '%H:%M')
                t2 = datetime.strptime(h_fin, '%H:%M')
            except ValueError:
                capacidad, duracion, precio, t1, t2 = 0, 0, 0, None, None

            if not nombre_r or not url_r or capacidad < 1 or duracion < 15 or precio < 1000 or not t1 or t2 <= t1:
                mensaje_error = 'Revisa nombre, foto, cupos, duración (mín. 15 min), valor y que la hora de término sea posterior al inicio.'
            else:
                nuevo_id = max([u['id'] for u in emprendimiento['unidades']], default=0) + 1
                emprendimiento['unidades'].append({
                    'id': nuevo_id,
                    'origen': 'servicio_recreativo',
                    'nombre_unidad': nombre_r,
                    'tipo_reserva': 'Por_cupos',
                    'tipo_reserva_label': f'Actividad • {duracion} min ({h_ini}–{h_fin})',
                    'capacidad': capacidad,
                    'duracion_minutos': duracion,
                    'hora_inicio': h_ini,
                    'hora_fin': h_fin,
                    'precio': precio,
                    'precio_fmt': f"${precio:,}".replace(',', '.'),
                    'descripcion_camas': desc_r,
                    'servicios': [],
                    'bloqueos': [],
                    'multimedia': {'tipo': 'Imagen', 'url': url_r},
                    'activa': True,
                })
                mensaje_ok = f'Se agregó la actividad "{nombre_r}" ({h_ini} a {h_fin}).'

        # 9. Agregar servicio (incluido, adicional pagado o fecha especial)
        elif accion == 'agregar_servicio':
            tab_activa = 'servicios'
            nombre_s = request.POST.get('nombre_servicio', '').strip()
            uid_raw = request.POST.get('unidad_id', '').strip()
            tipo_cobro = request.POST.get('tipo_cobro', 'incluido')
            desc_s = request.POST.get('descripcion_servicio', '').strip()
            es_fecha_esp = request.POST.get('es_fecha_especial') == 'on'
            es_adicional = (tipo_cobro != 'incluido')

            precio_s = 0
            if es_adicional:
                try:
                    precio_s = int(request.POST.get('precio_servicio', '0'))
                except ValueError:
                    precio_s = 0

            f_ini = request.POST.get('fecha_inicio', '').strip() if es_fecha_esp else None
            f_fin = request.POST.get('fecha_fin', '').strip() if es_fecha_esp else None
            fechas_validas = True
            if es_fecha_esp:
                try:
                    d1 = datetime.strptime(f_ini, '%Y-%m-%d').date()
                    d2 = datetime.strptime(f_fin, '%Y-%m-%d').date()
                    if d2 < d1:
                        fechas_validas = False
                except ValueError:
                    fechas_validas = False

            if not nombre_s:
                mensaje_error = 'Escribe un nombre para el servicio.'
            elif es_adicional and precio_s < 1000:
                mensaje_error = 'Los servicios adicionales con cobro deben tener un valor desde $1.000.'
            elif not fechas_validas:
                mensaje_error = 'Revisa las fechas de inicio y término del servicio especial.'
            else:
                uid_int = int(uid_raw) if uid_raw.isdigit() else None
                alcance = 'Todo el lugar'
                if uid_int is not None:
                    for u in emprendimiento['unidades']:
                        if u['id'] == uid_int:
                            alcance = u['nombre_unidad']
                            break

                next_sid = max([s['id'] for s in emprendimiento['servicios']], default=0) + 1
                precio_fmt = f"${precio_s:,}".replace(',', '.')
                emprendimiento['servicios'].append({
                    'id': next_sid,
                    'unidad_id': uid_int,
                    'alcance_label': alcance,
                    'nombre': nombre_s,
                    'descripcion': desc_s,
                    'es_adicional': es_adicional,
                    'precio': precio_s,
                    'precio_fmt': precio_fmt,
                    'tipo_cobro': tipo_cobro,
                    'fecha_inicio': f_ini,
                    'fecha_fin': f_fin,
                    'activo': True,
                })

                etiqueta = nombre_s + (f' (+{precio_fmt})' if es_adicional else '')
                for u in emprendimiento['unidades']:
                    if uid_int is None or u['id'] == uid_int:
                        if etiqueta not in u['servicios']:
                            u['servicios'].append(etiqueta)

                mensaje_ok = f'Servicio "{nombre_s}" guardado correctamente.'

        # 10. Pausar / activar o eliminar un servicio
        elif accion == 'toggle_servicio':
            tab_activa = 'servicios'
            try:
                sid = int(request.POST.get('servicio_id', '0'))
            except ValueError:
                sid = 0
            for s in emprendimiento['servicios']:
                if s['id'] == sid:
                    s['activo'] = not s['activo']
                    mensaje_ok = f'Servicio "{s["nombre"]}" actualizado.'
                    break

        elif accion == 'eliminar_servicio':
            tab_activa = 'servicios'
            try:
                sid = int(request.POST.get('servicio_id', '0'))
            except ValueError:
                sid = 0
            emprendimiento['servicios'] = [s for s in emprendimiento['servicios'] if s['id'] != sid]
            mensaje_ok = 'Servicio eliminado.'

        # 11. Registrar o liberar bloqueo de fechas
        elif accion == 'agregar_bloqueo':
            tab_activa = 'bloqueos'
            try:
                uid = int(request.POST.get('unidad_id', '0'))
            except ValueError:
                uid = 0
            b_inicio = request.POST.get('bloqueo_inicio', '').strip()
            b_fin = request.POST.get('bloqueo_fin', '').strip()
            motivo = request.POST.get('motivo', '').strip() or 'Cerrado manualmente'

            try:
                d1 = datetime.strptime(b_inicio, '%Y-%m-%d').date()
                d2 = datetime.strptime(b_fin, '%Y-%m-%d').date()
            except ValueError:
                mensaje_error = 'Ingresa fechas válidas de inicio y término.'
            else:
                if d2 < d1:
                    mensaje_error = 'La fecha de término no puede ser anterior a la de inicio.'
                else:
                    for u in emprendimiento['unidades']:
                        if u['id'] == uid:
                            next_bid = max([b['id'] for b in u['bloqueos']], default=0) + 1
                            u['bloqueos'].append({
                                'id': next_bid,
                                'inicio': b_inicio,
                                'fin': b_fin,
                                'motivo': motivo,
                            })
                            mensaje_ok = f'Fechas cerradas en "{u["nombre_unidad"]}" ({b_inicio} al {b_fin}).'
                            break

        elif accion == 'eliminar_bloqueo':
            tab_activa = 'bloqueos'
            try:
                uid = int(request.POST.get('unidad_id', '0'))
                bid = int(request.POST.get('bloqueo_id', '0'))
            except ValueError:
                uid, bid = 0, 0
            for u in emprendimiento['unidades']:
                if u['id'] == uid:
                    u['bloqueos'] = [b for b in u['bloqueos'] if b['id'] != bid]
                    mensaje_ok = 'Fechas abiertas nuevamente.'
                    break

        # 12. Confirmar o cancelar reserva (guardando motivo_cancelacion)
        elif accion == 'cambiar_estado_reserva':
            tab_activa = 'reservas'
            try:
                rid = int(request.POST.get('reserva_id', '0'))
            except ValueError:
                rid = 0
            nuevo_estado = request.POST.get('nuevo_estado', '')
            motivo_canc = request.POST.get('motivo_cancelacion', '').strip()

            if nuevo_estado == 'Cancelada' and not motivo_canc:
                mensaje_error = 'Debes indicar el motivo de cancelación.'
            elif nuevo_estado in ('Confirmada', 'Cancelada'):
                for r in emprendimiento.get('reservas', []):
                    if r['id'] == rid:
                        r['estado'] = nuevo_estado
                        if nuevo_estado == 'Cancelada':
                            r['motivo_cancelacion'] = motivo_canc
                        mensaje_ok = f'Reserva #{rid} actualizada a "{nuevo_estado}".'
                        break

        # 13. Evaluar al viajero (reseña bidireccional emprendedor_a_viajero)
        elif accion == 'evaluar_viajero':
            tab_activa = 'reservas'
            try:
                rid = int(request.POST.get('reserva_id', '0'))
                estrellas = int(request.POST.get('estrellas', '5'))
            except ValueError:
                rid, estrellas = 0, 5
            comentario = request.POST.get('comentario', '').strip()

            if estrellas < 1 or estrellas > 5:
                mensaje_error = 'La calificación debe estar entre 1 y 5 estrellas.'
            else:
                for r in emprendimiento.get('reservas', []):
                    if r['id'] == rid and r['estado'] == 'Confirmada':
                        r['resena_al_viajero'] = {
                            'estrellas': estrellas,
                            'comentario': comentario,
                        }
                        mensaje_ok = f'Evaluación enviada para {r["viajero"]} ({estrellas}/5 estrellas).'
                        break

        request.session['ultimo_emprendimiento'] = emprendimiento
        correo_emp = request.session.get('correo_emprendedor')
        if correo_emp and correo_emp in EMPRENDEDORES_DEMO:
            EMPRENDEDORES_DEMO[correo_emp]['emprendimiento'] = deepcopy(emprendimiento)
        request.session.modified = True

    # Etiquetas de alcance para servicios que vinieron del registro
    mapa_nombres_u = {u['id']: u['nombre_unidad'] for u in emprendimiento['unidades']}
    for s in emprendimiento.get('servicios', []):
        if 'alcance_label' not in s:
            s['alcance_label'] = mapa_nombres_u.get(s.get('unidad_id'), 'Todo el lugar')

    unidades_activas = sum(1 for u in emprendimiento['unidades'] if u['activa'])
    total_servicios = sum(1 for s in emprendimiento.get('servicios', []) if s.get('activo', True))
    total_bloqueos = sum(len(u.get('bloqueos', [])) for u in emprendimiento['unidades'])
    reservas_pendientes = sum(
        1 for r in emprendimiento.get('reservas', []) if r['estado'] == 'Pendiente_Pago'
    )

    return render(request, 'core/emprendedor_panel.html', {
        'emp': emprendimiento,
        'comunas_demo': COMUNAS_DEMO,
        'politicas_demo': POLITICAS_CANCELACION_DEMO,
        'unidades_activas': unidades_activas,
        'total_servicios': total_servicios,
        'total_bloqueos': total_bloqueos,
        'reservas_pendientes': reservas_pendientes,
        'mensaje_ok': mensaje_ok,
        'mensaje_error': mensaje_error,
        'tab_activa': tab_activa,
    })


def emprendedor_logout(request):
    for clave in (
        'nombre_emprendedor',
        'correo_emprendedor',
        'password_emprendedor',
        'ultimo_emprendimiento',
        'intentos_emp',
    ):
        request.session.pop(clave, None)
    return redirect('emprendedor_registro')