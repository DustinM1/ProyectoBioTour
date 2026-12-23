import datetime
import io
import random
import unicodedata

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from PIL import Image

from catalogos import opciones
from catalogos.models import Categoria, Comodidad, Comuna, CriterioEvaluacion, PlanSuscripcion, PoliticaCancelacion, TipoServicio
from contenido.models import AceptacionTerminos, VersionTerminos
from contenido.opciones import PublicoDeTerminos
from cuentas.models import Emprendedor, Usuario, Viajero
from cuentas.opciones import CategoriaTributaria, EstadoPermisos, TratamientoIva
from fichas.models import (
    CategoriaDelLugar, CuentaBancaria, FotoDelLugar, LugarTuristico, ServicioComplementario, ServicioRecreativo, UnidadReservable,
)
from gestion import calificacion
from reservas.models import CalificacionPorCriterio, ComprobanteTransferencia, Evaluacion, Reserva

from .cargar_demo import _foto

CLAVE = 'BioTour.Demo2026'
MARCA = 'javiera.gonzalez.1@ejemplo.cl'

NOMBRES_MUJER = [
    'Javiera', 'Constanza', 'Valentina', 'Francisca', 'Fernanda', 'Daniela', 'Josefa', 'María José', 'Antonia',
    'Isidora', 'Martina', 'Florencia', 'Paula', 'Carolina', 'Andrea', 'Claudia', 'Paola', 'Marcela', 'Patricia',
    'Verónica', 'Ximena', 'Lorena', 'Macarena', 'Bárbara', 'Gabriela', 'Alejandra', 'Natalia', 'Rocío', 'Sofía',
    'Trinidad', 'Ignacia', 'Amanda', 'Emilia', 'Agustina', 'Belén', 'Karina', 'Pamela', 'Jacqueline', 'Gloria', 'Margarita',
]
NOMBRES_HOMBRE = [
    'Matías', 'Sebastián', 'Benjamín', 'Vicente', 'Joaquín', 'Tomás', 'Agustín', 'Cristóbal', 'Diego', 'Nicolás',
    'Felipe', 'Ignacio', 'Martín', 'Gonzalo', 'Rodrigo', 'Cristián', 'Mauricio', 'Pablo', 'Francisco', 'Juan Pablo',
    'José Luis', 'Luis', 'Jorge', 'Carlos', 'Patricio', 'Claudio', 'Héctor', 'Manuel', 'Andrés', 'Álvaro',
    'Bastián', 'Maximiliano', 'Fabián', 'Esteban', 'Marcelo', 'Ricardo', 'Hugo', 'Raúl', 'Sergio', 'Juan Carlos',
]
APELLIDOS = [
    'González', 'Muñoz', 'Rojas', 'Díaz', 'Pérez', 'Soto', 'Contreras', 'Silva', 'Martínez', 'Sepúlveda',
    'Morales', 'Rodríguez', 'López', 'Fuentes', 'Hernández', 'Torres', 'Araya', 'Flores', 'Espinoza', 'Valenzuela',
    'Castillo', 'Tapia', 'Reyes', 'Gutiérrez', 'Castro', 'Pizarro', 'Álvarez', 'Vásquez', 'Sánchez', 'Fernández',
    'Ramírez', 'Carrasco', 'Gómez', 'Cortés', 'Herrera', 'Núñez', 'Jara', 'Vergara', 'Rivera', 'Figueroa',
    'Riquelme', 'García', 'Miranda', 'Bravo', 'Vera', 'Molina', 'Vega', 'Campos', 'Sandoval', 'Orellana',
    'Cárcamo', 'Zúñiga', 'Olivares', 'Alarcón', 'Gallardo', 'Ortiz', 'Garrido', 'Salazar', 'Guzmán', 'Henríquez',
    'Saavedra', 'Navarro', 'Aguilera', 'Parra', 'Romero', 'Aravena', 'Vidal', 'Moreno', 'Pino', 'Leiva',
    'Lagos', 'Cáceres', 'Mella', 'Toledo', 'Ulloa', 'Jiménez', 'Bustos', 'Medina', 'Poblete', 'Inostroza',
]
LUGARES_NATURALEZA = [
    'Los Maitenes', 'El Avellano', 'Los Coihues', 'Las Araucarias', 'El Roble', 'Los Canelos', 'Río Claro', 'El Litre',
    'Las Quilas', 'Los Boldos', 'El Peumo', 'Laguna Verde', 'Piedra Blanca', 'Los Notros', 'Las Vertientes',
    'El Huemul', 'Los Copihues', 'La Quebrada', 'El Pangue', 'Las Totoras', 'Los Pellines', 'El Radal',
    'Los Quillayes', 'Valle Hermoso', 'El Arrayán', 'Los Ñirres', 'La Cascada', 'El Manzano', 'Las Lumas', 'Los Lingues',
]
TEXTOS_BUENOS = [
    'Todo impecable y la atención muy cercana. Volveremos.', 'Lugar precioso, muy tranquilo y limpio.',
    'Nos recibieron con mucha amabilidad. La vista es increíble.', 'Muy buena experiencia en familia.',
    'Cumplió todo lo que ofrecía. Recomendado.', 'El guía sabía mucho de la zona, lo pasamos muy bien.',
]
TEXTOS_REGULARES = [
    'Bonito lugar, pero faltaba agua caliente en la tarde.', 'Bien en general, el camino de acceso está en mal estado.',
    'La cabaña estaba bien, aunque le faltaba mantención.', 'Correcto, nada especial.',
]
TEXTOS_MALOS = [
    'No estaba limpio y nadie respondió los mensajes.', 'Muy distinto a las fotos.', 'Llegamos y no había nadie para recibirnos.',
]


def _ascii(texto):
    return ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn').lower().replace(' ', '')


def _rut(azar, minimo=8_000_000, maximo=24_000_000):
    numero = azar.randint(minimo, maximo)
    suma, factor = 0, 2
    for digito in reversed(str(numero)):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    dv = 11 - suma % 11
    return f"{numero}-{'0' if dv == 11 else 'K' if dv == 10 else dv}"


def _telefono(azar):
    return f'+56 9 {azar.randint(1000, 9999)} {azar.randint(1000, 9999)}'


def _comprobante():
    salida = io.BytesIO()
    Image.new('RGB', (300, 180), (235, 240, 230)).save(salida, 'PNG')
    return ContentFile(salida.getvalue(), name='comprobante_ejemplo.png')


class Command(BaseCommand):
    help = 'Carga muchos datos de prueba con nombres chilenos (solo para probar en el computador).'

    def handle(self, *args, **opciones_cmd):
        if not Usuario.objects.filter(correo_usuario='pilar@nativo.cl').exists():
            raise CommandError('Primero carguen los datos de ejemplo: python manage.py cargar_datos_ejemplo y python manage.py cargar_demo')
        if Usuario.objects.filter(correo_usuario=MARCA).exists():
            self.stdout.write(self.style.WARNING('Los muchos datos ya estaban cargados.'))
            return
        with transaction.atomic():
            resumen = self._cargar()
        suspendidas = calificacion.revisar_todos()
        self.stdout.write(self.style.SUCCESS('Muchos datos de prueba cargados (todo inventado).'))
        for linea in resumen:
            self.stdout.write('  ' + linea)
        self.stdout.write(f'  Pymes suspendidas solas por calificación bajo 3,0 (regla 6): {suspendidas}')
        self.stdout.write(f'Contraseña de todas estas cuentas: {CLAVE}')
        self.stdout.write(f'  Por ejemplo, la viajera {MARCA}')

    def _cargar(self):
        azar = random.Random(2026)
        ahora = timezone.now()
        hoy = timezone.localdate()
        comunas = list(Comuna.objects.filter(comuna_activa=True)) or list(Comuna.objects.all())
        planes = list(PlanSuscripcion.objects.order_by('pk'))
        politicas = list(PoliticaCancelacion.objects.filter(politica_activa=True))
        tipo = {t.nombre_tipo_servicio: t for t in TipoServicio.objects.all()}
        categoria = {c.nombre_categoria: c for c in Categoria.objects.all()}
        comodidad = {c.nombre_comodidad: c for c in Comodidad.objects.all()}
        criterios = list(CriterioEvaluacion.objects.all())
        terminos = VersionTerminos.vigente(PublicoDeTerminos.PRESTADORES)
        correos_usados = set(Usuario.objects.values_list('correo_usuario', flat=True))

        def persona():
            mujer = azar.random() < 0.5
            nombre = azar.choice(NOMBRES_MUJER if mujer else NOMBRES_HOMBRE)
            paterno, materno = azar.sample(APELLIDOS, 2)
            return nombre, paterno, materno

        def correo_para(nombre, paterno):
            base = f'{_ascii(nombre.split()[0])}.{_ascii(paterno)}'
            n = 1
            while f'{base}.{n}@ejemplo.cl' in correos_usados:
                n += 1
            correo = f'{base}.{n}@ejemplo.cl'
            correos_usados.add(correo)
            return correo

        viajeros = []
        for i in range(80):
            nombre, paterno, materno = ('Javiera', 'González', 'Muñoz') if i == 0 else persona()
            cuenta = Usuario.objects.create_user(correo_para(nombre, paterno), CLAVE, opciones.RolUsuario.VIAJERO, correo_verificado=True)
            viajeros.append(Viajero.objects.create(
                usuario=cuenta, nombre_viajero=nombre, apellido_paterno_viajero=paterno, apellido_materno_viajero=materno,
                telefono_viajero=_telefono(azar) if azar.random() < 0.7 else '',
            ))

        nombres_lugar = LUGARES_NATURALEZA[:]
        azar.shuffle(nombres_lugar)
        clases = (
            ('Cabañas', ['Cabaña'], [], ['Descanso y familia', 'Naturaleza']),
            ('Cabañas', ['Cabaña'], ['Trekking o senderismo'], ['Naturaleza', 'Descanso y familia']),
            ('Domos', ['Domo o glamping'], [], ['Naturaleza']),
            ('Camping', ['Camping'], ['Pesca recreativa'], ['Río y piscina', 'Naturaleza']),
            ('Refugio', ['Cabaña', 'Hostal'], ['Ski o deportes de nieve'], ['Nieve', 'Aventura']),
            ('Hostal', ['Hostal'], [], ['Descanso y familia']),
            ('Tinajas', ['Cabaña'], [], ['Termas y tinajas', 'Descanso y familia']),
            ('Aventura', [], ['Kayak', 'Rafting'], ['Aventura', 'Río y piscina']),
            ('Cabalgatas', [], ['Cabalgata'], ['Aventura', 'Naturaleza']),
            ('Canopy', [], ['Canopy', 'Trekking o senderismo'], ['Aventura']),
        )
        con_reservas = [i for i in range(30) if i % 7 != 6]
        elegidas = azar.sample(con_reservas, 5)
        niveles = ['bien'] * 30
        niveles[elegidas[0]], niveles[elegidas[1]] = 'cerca', 'baja'
        for i in elegidas[2:]:
            niveles[i] = 'regular'

        lugares = []
        for i in range(30):
            nombre, paterno, materno = persona()
            correo = correo_para(nombre, paterno)
            prefijo, tipos_unidad, tipos_act, cats = clases[i % len(clases)]
            nombre_lugar = f'{prefijo} {nombres_lugar[i]}'
            comuna = azar.choice(comunas)
            solo_publicidad = i % 7 == 6
            empresa = not solo_publicidad and azar.random() < 0.4
            cuenta = Usuario.objects.create_user(correo, CLAVE, opciones.RolUsuario.EMPRENDEDOR, correo_verificado=True)
            datos = dict(
                usuario=cuenta, nombre_emprendimiento=nombre_lugar, comuna=comuna, nombre_contacto=nombre,
                apellido_paterno_contacto=paterno, apellido_materno_contacto=materno, correo_postulacion=correo,
                telefono_contacto=_telefono(azar).replace(' ', ''), plan_suscripcion_postulacion=azar.choice(planes[:2]),
                estado_postulacion=opciones.EstadoPostulacion.APROBADA,
                fecha_hora_postulacion=ahora - datetime.timedelta(days=azar.randint(60, 200)),
                fecha_hora_respuesta_postulacion=ahora - datetime.timedelta(days=azar.randint(20, 50)),
                fecha_visita_realizada=hoy - datetime.timedelta(days=azar.randint(50, 60)),
                fecha_hora_inicio_prueba=ahora - datetime.timedelta(days=10), dias_prueba_asignados=90,
                version_terminos_al_postular=terminos, fecha_hora_aceptacion_terminos_postulacion=ahora,
                descripcion_emprendimiento='Emprendimiento de ejemplo para pruebas.',
            )
            if solo_publicidad:
                datos.update(situacion_tributaria=opciones.SituacionTributaria.NO_FORMALIZADO,
                             estado_revision_tributaria=opciones.EstadoRevisionTributaria.NO_APLICA,
                             fecha_hora_aceptacion_aviso_sin_formalizar=ahora, publicidad_autorizada=True)
            else:
                rut = _rut(azar, 76_000_000, 77_999_999) if empresa else _rut(azar)
                datos.update(
                    situacion_tributaria=opciones.SituacionTributaria.EMPRESA if empresa else opciones.SituacionTributaria.PERSONA_CON_INICIO_ACTIVIDADES,
                    rut_emprendimiento=rut, razon_social=f'{nombre_lugar} SpA' if empresa else f'{nombre} {paterno} {materno}',
                    representante_legal=f'{nombre} {paterno} {materno}' if empresa else '',
                    estado_revision_tributaria=opciones.EstadoRevisionTributaria.APROBADA,
                    categoria_tributaria=CategoriaTributaria.PRIMERA, tratamiento_iva=TratamientoIva.AFECTO,
                    estado_permisos=EstadoPermisos.VALIDADO, giro_tributario='Turismo (ejemplo)',
                )
            pyme = Emprendedor.objects.create(**datos)
            pyme.full_clean()
            if terminos:
                AceptacionTerminos.objects.get_or_create(usuario=cuenta, version_terminos=terminos)

            politica = azar.choice(politicas)
            lugar = LugarTuristico.objects.create(
                emprendedor=pyme, nombre_lugar=nombre_lugar, comuna=comuna,
                sector_lugar=f'Sector {azar.choice(LUGARES_NATURALEZA)}',
                descripcion_lugar=f'{prefijo} en {comuna}, rodeado de naturaleza. Lugar de ejemplo para pruebas: no existe.',
                telefono_lugar=pyme.telefono_contacto, whatsapp_lugar=pyme.telefono_contacto.lstrip('+'),
                reservas_habilitadas=not solo_publicidad, politica_cancelacion=None if solo_publicidad else politica,
                estado_lugar=opciones.EstadoLugar.PUBLICADO, verificado_en_visita=azar.random() < 0.6,
                fecha_hora_primera_publicacion=ahora - datetime.timedelta(days=azar.randint(1, 40)),
            )
            if not solo_publicidad:
                CuentaBancaria.objects.update_or_create(emprendedor=pyme, defaults=dict(
                    banco_cuenta=azar.choice(['BancoEstado', 'Banco de Chile', 'Banco Santander', 'Banco BCI', 'Scotiabank']),
                    tipo_cuenta_bancaria=azar.choice(['Cuenta Corriente', 'Cuenta Vista', 'CuentaRUT']),
                    numero_cuenta_bancaria=str(azar.randint(10_000_000, 99_999_999)),
                    titular_cuenta_bancaria=pyme.razon_social, rut_titular_cuenta=pyme.rut_emprendimiento,
                ))
            for c in cats:
                CategoriaDelLugar.objects.create(lugar=lugar, categoria=categoria[c])
            color = (azar.randint(30, 120), azar.randint(70, 140), azar.randint(30, 110))
            oscuro = tuple(max(0, x - 60) for x in color)
            FotoDelLugar.objects.create(lugar=lugar, archivo_foto=_foto(nombre_lugar, color, oscuro), orden_en_galeria=0)

            unidades, actividades = [], []
            if not solo_publicidad:
                for j, nombre_tipo in enumerate(tipos_unidad):
                    for k in range(azar.randint(1, 3)):
                        capacidad = azar.choice([2, 4, 5, 6, 8])
                        unidades.append(UnidadReservable.objects.create(
                            lugar=lugar, tipo_servicio=tipo[nombre_tipo],
                            nombre_unidad=f'{nombre_tipo} {azar.choice(LUGARES_NATURALEZA).split()[-1]} {k + 1} ({capacidad} personas)',
                            capacidad_personas=capacidad, precio_base_pesos=azar.randrange(30000, 120001, 5000),
                        ))
                for nombre_tipo in tipos_act:
                    actividades.append(ServicioRecreativo.objects.create(
                        lugar=lugar, tipo_servicio=tipo[nombre_tipo], nombre_servicio_recreativo=f'{nombre_tipo} en {nombres_lugar[i]}',
                        capacidad_personas=azar.choice([8, 10, 12, 15]), duracion_minutos=azar.choice([60, 90, 120, 180]),
                        hora_inicio_operacion=datetime.time(9, 0), hora_fin_operacion=datetime.time(19, 0),
                        precio_base_pesos=azar.randrange(10000, 40001, 1000),
                    ))
                ServicioComplementario.objects.create(lugar=lugar, comodidad=comodidad['Estacionamiento'], nombre_servicio_complementario='Estacionamiento')
                if azar.random() < 0.7:
                    ServicioComplementario.objects.create(lugar=lugar, comodidad=comodidad['Wifi'], nombre_servicio_complementario='Wifi')
                if unidades and azar.random() < 0.6:
                    ServicioComplementario.objects.create(
                        lugar=lugar, nombre_servicio_complementario='Desayuno casero', es_adicional_pagado=True,
                        precio_servicio_pesos=azar.randrange(5000, 10001, 500), tipo_cobro_servicio=opciones.TipoCobroServicio.POR_PERSONA,
                    )
            lugares.append((lugar, unidades, actividades, niveles[i]))

        E = opciones.EstadoPostulacion
        for estado in [E.RECIBIDA] * 3 + [E.VISITA_POR_AGENDAR] * 2 + [E.VISITA_AGENDADA] * 2 + [E.VISITA_REALIZADA, E.RECHAZADA, E.RECHAZADA]:
            nombre, paterno, materno = persona()
            extra = {}
            if estado == E.VISITA_AGENDADA:
                extra['fecha_hora_visita'] = ahora + datetime.timedelta(days=azar.randint(1, 10), hours=azar.randint(0, 6))
            if estado == E.VISITA_REALIZADA:
                extra['fecha_visita_realizada'] = hoy - datetime.timedelta(days=1)
            if estado == E.RECHAZADA:
                extra.update(motivo_rechazo_postulacion='En la visita, el lugar no tenía las condiciones de seguridad mínimas (ejemplo).',
                             fecha_hora_respuesta_postulacion=ahora - datetime.timedelta(days=azar.randint(3, 30)))
            pyme = Emprendedor.objects.create(
                nombre_emprendimiento=f'{azar.choice(["Cabañas", "Domos", "Camping", "Turismo"])} {azar.choice(LUGARES_NATURALEZA)} (postulación)',
                comuna=azar.choice(comunas), nombre_contacto=nombre, apellido_paterno_contacto=paterno,
                apellido_materno_contacto=materno, correo_postulacion=correo_para(nombre, paterno),
                telefono_contacto=_telefono(azar).replace(' ', ''), plan_suscripcion_postulacion=azar.choice(planes),
                situacion_tributaria=opciones.SituacionTributaria.NO_FORMALIZADO,
                estado_revision_tributaria=opciones.EstadoRevisionTributaria.NO_APLICA,
                fecha_hora_aceptacion_aviso_sin_formalizar=ahora, version_terminos_al_postular=terminos,
                fecha_hora_aceptacion_terminos_postulacion=ahora, estado_postulacion=estado,
                fecha_hora_postulacion=ahora - datetime.timedelta(days=azar.randint(1, 25)),
                descripcion_emprendimiento='Postulación de ejemplo para pruebas.', **extra,
            )
            pyme.full_clean()

        ER = opciones.EstadoReserva
        estrellas_por_nivel = {
            'bien': [5, 5, 5, 4, 4, 5, 4, 5],
            'regular': [4, 3, 4, 4, 3, 5, 3, 4],
            'cerca': [4, 3, 3, 3, 4, 2, 3],
            'baja': [2, 3, 2, 1, 3, 2],
        }
        total_reservas = total_evaluaciones = 0
        for lugar, unidades, actividades, nivel in lugares:
            if not lugar.reservas_habilitadas:
                continue
            estrellas = estrellas_por_nivel[nivel][:]
            azar.shuffle(estrellas)
            cuantas_pasadas = len(estrellas) if nivel in ('cerca', 'baja') else azar.randint(2, 7)
            opciones_reserva = [('u', u) for u in unidades] + [('a', a) for a in actividades]
            cursor = {id(m): hoy - datetime.timedelta(days=150) for _, m in opciones_reserva}

            def nueva(clase, modalidad, inicio, estado):
                viajero = azar.choice(viajeros)
                adultos = max(1, min(modalidad.capacidad_personas, azar.randint(1, 4)))
                base = dict(viajero=viajero, lugar=lugar, medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA,
                            politica_cancelacion_al_reservar=lugar.politica_cancelacion, cantidad_adultos=adultos,
                            estado_reserva=estado, fecha_hora_solicitud_reserva=timezone.make_aware(
                                datetime.datetime.combine(inicio - datetime.timedelta(days=azar.randint(3, 30)), datetime.time(12))))
                if clase == 'u':
                    noches = azar.randint(1, 4)
                    base.update(unidad_reservable=modalidad, fecha_llegada=inicio, fecha_salida=inicio + datetime.timedelta(days=noches),
                                hora_ingreso_reserva=modalidad.hora_ingreso, hora_salida_reserva=modalidad.hora_salida,
                                precio_total_pesos=modalidad.precio_base_pesos * noches)
                    fin = inicio + datetime.timedelta(days=noches)
                else:
                    hora = datetime.time(azar.choice([10, 11, 15]), 0)
                    base.update(servicio_recreativo=modalidad, fecha_actividad=inicio, hora_inicio_actividad=hora,
                                hora_fin_actividad=modalidad.hora_termino(hora), precio_total_pesos=modalidad.precio_base_pesos * adultos)
                    fin = inicio + datetime.timedelta(days=1)
                if estado in (ER.PENDIENTE_CONFIRMACION, ER.ACEPTADA):
                    base.update(archivo_comprobante_transferencia=_comprobante(), fecha_hora_subida_comprobante=base['fecha_hora_solicitud_reserva'])
                if estado == ER.ACEPTADA:
                    base['fecha_hora_respuesta_pyme'] = base['fecha_hora_solicitud_reserva'] + datetime.timedelta(hours=5)
                if estado == ER.ESPERANDO_PAGO:
                    base['plazo_subir_comprobante'] = ahora + datetime.timedelta(hours=20)
                if estado == ER.CANCELADA:
                    base.update(cancelada_por=opciones.QuienCancelaReserva.VIAJERO, motivo_cancelacion='Cambio de planes (ejemplo).',
                                fecha_hora_solicitud_cancelacion=base['fecha_hora_solicitud_reserva'] + datetime.timedelta(days=1),
                                porcentaje_devolucion_aplicado=100, monto_devolucion_pesos=base['precio_total_pesos'])
                cuenta = lugar.cuenta_bancaria
                if cuenta:
                    base['datos_cuenta_bancaria_al_reservar'] = cuenta.como_datos()
                reserva = Reserva.objects.create(**base)
                if reserva.archivo_comprobante_transferencia:
                    ComprobanteTransferencia.objects.create(
                        reserva=reserva, archivo_comprobante=reserva.archivo_comprobante_transferencia,
                        huella_archivo=f'ejemplo-{reserva.pk}', numero_operacion=str(azar.randint(1_000_000, 9_999_999)),
                        titular_transferencia=reserva.viajero.nombre_completo,
                        fecha_hora_subida_comprobante=reserva.fecha_hora_subida_comprobante,
                        estado_comprobante=('aprobado' if estado == ER.ACEPTADA else 'pendiente'))
                return reserva, fin

            for n in range(cuantas_pasadas):
                clase, modalidad = azar.choice(opciones_reserva)
                inicio = cursor[id(modalidad)] + datetime.timedelta(days=azar.randint(2, 12))
                if inicio > hoy - datetime.timedelta(days=6):
                    continue
                reserva, fin = nueva(clase, modalidad, inicio, ER.ACEPTADA)
                cursor[id(modalidad)] = fin
                total_reservas += 1
                if n < len(estrellas):
                    valor = estrellas[n]
                    publicada = nivel in ('cerca', 'baja') or azar.random() < 0.85
                    texto = azar.choice(TEXTOS_BUENOS if valor >= 4 else TEXTOS_REGULARES if valor == 3 else TEXTOS_MALOS)
                    evaluacion = Evaluacion.objects.create(
                        reserva=reserva, usuario_autor=reserva.viajero.usuario, estrellas_generales=valor, texto_evaluacion=texto,
                        fecha_hora_evaluacion=timezone.make_aware(datetime.datetime.combine(fin + datetime.timedelta(days=1), datetime.time(18))),
                        estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA if publicada else opciones.EstadoEvaluacion.POR_REVISAR,
                        fecha_hora_revision_evaluacion=ahora if publicada else None,
                    )
                    for criterio in criterios[:3]:
                        CalificacionPorCriterio.objects.create(evaluacion=evaluacion, criterio_evaluacion=criterio,
                                                               estrellas_criterio=max(1, min(5, valor + azar.choice([-1, 0, 0, 1]))))
                    reserva.estado_aviso_evaluacion = opciones.EstadoAvisoEvaluacion.RESPONDIDO
                    reserva.save(update_fields=['estado_aviso_evaluacion'])
                    total_evaluaciones += 1

            if azar.random() < 0.4:
                clase, modalidad = azar.choice(opciones_reserva)
                inicio = cursor[id(modalidad)] + datetime.timedelta(days=3)
                if inicio < hoy:
                    _, fin = nueva(clase, modalidad, inicio, ER.CANCELADA)
                    total_reservas += 1

            for _, modalidad in opciones_reserva:
                cursor[id(modalidad)] = max(cursor[id(modalidad)], hoy + datetime.timedelta(days=2))
            for estado in azar.sample([ER.ESPERANDO_PAGO, ER.PENDIENTE_CONFIRMACION, ER.ACEPTADA, ER.ACEPTADA, ER.ACEPTADA, ER.CANCELADA],
                                      k=azar.randint(2, 6)):
                clase, modalidad = azar.choice(opciones_reserva)
                inicio = cursor[id(modalidad)] + datetime.timedelta(days=azar.randint(1, 15))
                _, fin = nueva(clase, modalidad, inicio, estado)
                if estado != ER.CANCELADA:
                    cursor[id(modalidad)] = fin
                total_reservas += 1

        return [
            f'Viajeros: {len(viajeros)}',
            f'Pymes aprobadas con su lugar: {len(lugares)} (algunas solo publicidad)',
            'Postulaciones en curso o rechazadas: 10',
            f'Reservas: {total_reservas}',
            f'Evaluaciones: {total_evaluaciones} (algunas por revisar)',
        ]
