"""
Carga datos de DEMOSTRACIÓN para que cada integrante pueda probar su parte.

    python manage.py cargar_demo

Crea una administradora, dos emprendedoras aprobadas, una viajera, tres lugares
(uno solo de publicidad), cabañas, actividades, adicionales con compatibilidad,
fotos de ejemplo, reservas y evaluaciones publicadas.
Solo para desarrollo: NO ejecutar en la base real.
"""
import datetime
import io

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw

from catalogos import opciones
from catalogos.models import Categoria, Comodidad, Comuna, CriterioEvaluacion, PlanSuscripcion, PoliticaCancelacion, TipoServicio
from contenido.models import VersionTerminos
from contenido.opciones import PublicoDeTerminos
from cuentas.models import Emprendedor, Usuario, Viajero
from cuentas.opciones import CategoriaTributaria, EstadoPermisos, TratamientoIva
from fichas.models import (
    CategoriaDelLugar, CuentaBancaria, FotoDelLugar, LugarTuristico, ServicioComplementario,
    ServicioComplementarioCompatible, ServicioRecreativo, UnidadReservable,
)
from reservas.models import CalificacionPorCriterio, Evaluacion, Reserva

CLAVE_DEMO = 'BioTour.Demo2026'


def _foto(texto, color_arriba, color_abajo):
    """Imagen de ejemplo (degradado con un texto) para no depender de internet."""
    ancho, alto = 960, 720
    imagen = Image.new('RGB', (ancho, alto))
    dibujo = ImageDraw.Draw(imagen)
    for y in range(alto):
        t = y / alto
        color = tuple(int(color_arriba[i] * (1 - t) + color_abajo[i] * t) for i in range(3))
        dibujo.line([(0, y), (ancho, y)], fill=color)
    dibujo.text((40, alto - 80), texto, fill=(255, 255, 255))
    salida = io.BytesIO()
    imagen.save(salida, 'JPEG', quality=80)
    return ContentFile(salida.getvalue(), name=f'demo_{texto.lower().replace(" ", "_")}.jpg')


class Command(BaseCommand):
    help = 'Carga datos de demostración (solo desarrollo).'

    @transaction.atomic
    def handle(self, *args, **opciones_cmd):
        if Usuario.objects.filter(correo_usuario='pilar@nativo.cl').exists():
            self.stdout.write(self.style.WARNING('Los datos de demostración ya estaban cargados.'))
            return

        santa_barbara = Comuna.objects.get(nombre_comuna='Santa Bárbara')
        plan_1 = PlanSuscripcion.objects.get(nombre_plan='Plan 1')
        flexible = PoliticaCancelacion.objects.get(nombre_politica='Flexible')
        moderada = PoliticaCancelacion.objects.get(nombre_politica='Moderada')
        tipo = {t.nombre_tipo_servicio: t for t in TipoServicio.objects.all()}
        categoria = {c.nombre_categoria: c for c in Categoria.objects.all()}
        comodidad = {c.nombre_comodidad: c for c in Comodidad.objects.all()}
        ahora = timezone.now()
        hoy = timezone.localdate()

        # ---------------- Cuentas
        Usuario.objects.create_superuser('admin@biotour.cl', CLAVE_DEMO)
        cuenta_pilar = Usuario.objects.create_user('pilar@nativo.cl', CLAVE_DEMO, opciones.RolUsuario.EMPRENDEDOR, correo_verificado=True)
        cuenta_claudia = Usuario.objects.create_user('claudia@huicalafquen.cl', CLAVE_DEMO, opciones.RolUsuario.EMPRENDEDOR, correo_verificado=True)
        cuenta_rosa = Usuario.objects.create_user('rosa@quesos.cl', CLAVE_DEMO, opciones.RolUsuario.EMPRENDEDOR, correo_verificado=True)
        cuenta_camila = Usuario.objects.create_user('camila@correo.cl', CLAVE_DEMO, opciones.RolUsuario.VIAJERO, correo_verificado=True)
        cuenta_diego = Usuario.objects.create_user('diego@correo.cl', CLAVE_DEMO, opciones.RolUsuario.VIAJERO, correo_verificado=True)

        camila = Viajero.objects.create(usuario=cuenta_camila, nombre_viajero='Camila', apellido_paterno_viajero='Rojas',
                                        apellido_materno_viajero='Soto', telefono_viajero='+56 9 1234 5678')
        diego = Viajero.objects.create(usuario=cuenta_diego, nombre_viajero='Diego', apellido_paterno_viajero='Herrera',
                                       apellido_materno_viajero='Muñoz')

        # UNIÓN (base v11): plan elegido al postular, términos aceptados y una prueba gratis larga, solo para la demostración,
        # así los lugares se ven en el portal (regla 4) sin tener que pagar el plan.
        terminos = VersionTerminos.vigente(PublicoDeTerminos.PRESTADORES)
        comun = dict(comuna=santa_barbara, plan_suscripcion_postulacion=plan_1,
                     estado_postulacion=opciones.EstadoPostulacion.APROBADA,
                     fecha_hora_respuesta_postulacion=ahora, fecha_hora_inicio_prueba=ahora, dias_prueba_asignados=90,
                     version_terminos_al_postular=terminos, fecha_hora_aceptacion_terminos_postulacion=ahora)
        formal = dict(categoria_tributaria=CategoriaTributaria.PRIMERA, tratamiento_iva=TratamientoIva.AFECTO,
                      estado_permisos=EstadoPermisos.VALIDADO, giro_tributario='Alojamiento y turismo (demostración)')
        pilar = Emprendedor.objects.create(
            usuario=cuenta_pilar, nombre_emprendimiento='Complejo Turístico Nativo', nombre_contacto='Pilar',
            apellido_paterno_contacto='Meneses', apellido_materno_contacto='Vega', correo_postulacion='pilar@nativo.cl',
            telefono_contacto='+56987654321', situacion_tributaria=opciones.SituacionTributaria.PERSONA_CON_INICIO_ACTIVIDADES,
            rut_emprendimiento='14567890-0', razon_social='Pilar Meneses Vega',
            estado_revision_tributaria=opciones.EstadoRevisionTributaria.APROBADA, **comun, **formal,
        )
        claudia = Emprendedor.objects.create(
            usuario=cuenta_claudia, nombre_emprendimiento='Complejo Turístico Huicalafquén', nombre_contacto='Claudia',
            apellido_paterno_contacto='Núñez', apellido_materno_contacto='Pérez', correo_postulacion='claudia@huicalafquen.cl',
            telefono_contacto='+56976543210', situacion_tributaria=opciones.SituacionTributaria.EMPRESA,
            rut_emprendimiento='76123456-0', razon_social='Turismo Huicalafquén SpA', representante_legal='Claudia Núñez Pérez',
            estado_revision_tributaria=opciones.EstadoRevisionTributaria.APROBADA, **comun, **formal,
        )
        rosa = Emprendedor.objects.create(
            usuario=cuenta_rosa, nombre_emprendimiento='Quesos y Mermeladas Doña Rosa', nombre_contacto='Rosa',
            apellido_paterno_contacto='Sepúlveda', apellido_materno_contacto='Lagos', correo_postulacion='rosa@quesos.cl',
            telefono_contacto='+56965432109', situacion_tributaria=opciones.SituacionTributaria.NO_FORMALIZADO,
            estado_revision_tributaria=opciones.EstadoRevisionTributaria.NO_APLICA,
            fecha_hora_aceptacion_aviso_sin_formalizar=ahora, publicidad_autorizada=True, **comun,
        )

        # Cuentas bancarias (v11: una por pyme, tabla cuentas_bancarias)
        CuentaBancaria.objects.update_or_create(emprendedor=pilar, defaults=dict(
            banco_cuenta='BancoEstado', tipo_cuenta_bancaria='CuentaRUT', numero_cuenta_bancaria='14567890',
            titular_cuenta_bancaria='Pilar Meneses Vega', rut_titular_cuenta='14567890-0'))
        CuentaBancaria.objects.update_or_create(emprendedor=claudia, defaults=dict(
            banco_cuenta='Banco de Chile', tipo_cuenta_bancaria='Cuenta Vista', numero_cuenta_bancaria='98765432',
            titular_cuenta_bancaria='Turismo Huicalafquén SpA', rut_titular_cuenta='76123456-0'))

        # ---------------- Lugar 1: Complejo Turístico Nativo
        nativo = LugarTuristico.objects.create(
            emprendedor=pilar, nombre_lugar='Complejo Turístico Nativo', comuna=santa_barbara, sector_lugar='Camino a Ralco km 12',
            descripcion_lugar='Complejo familiar rodeado de bosque nativo, con cabañas equipadas, tinaja caliente y caminatas guiadas al mirador.',
            direccion_lugar='Parcela 8, Camino a Ralco km 12, Santa Bárbara', telefono_lugar='+56987654321', whatsapp_lugar='56987654321',
            latitud_lugar='-37.663000', longitud_lugar='-72.021000', reservas_habilitadas=True, politica_cancelacion=flexible,
            estado_lugar=opciones.EstadoLugar.PUBLICADO, verificado_en_visita=True,
            calificacion_google='4.7', total_resenas_google=38, fecha_hora_primera_publicacion=ahora,
        )
        for nombre in ('Naturaleza', 'Descanso y familia', 'Termas y tinajas'):
            CategoriaDelLugar.objects.create(lugar=nativo, categoria=categoria[nombre])
        FotoDelLugar.objects.create(lugar=nativo, archivo_foto=_foto('Complejo Nativo', (62, 90, 43), (24, 40, 20)), orden_en_galeria=0)
        FotoDelLugar.objects.create(lugar=nativo, archivo_foto=_foto('Bosque nativo', (90, 120, 60), (30, 50, 25)), orden_en_galeria=1)

        robles = UnidadReservable.objects.create(
            lugar=nativo, tipo_servicio=tipo['Cabaña'], nombre_unidad='Cabaña Los Robles (5 personas)',
            descripcion_unidad='1 cama matrimonial y 3 individuales. Cocina equipada y terraza con vista al bosque.',
            capacidad_personas=5, precio_base_pesos=70000,
        )
        coigues = UnidadReservable.objects.create(
            lugar=nativo, tipo_servicio=tipo['Cabaña'], nombre_unidad='Cabaña Los Coigües (2 personas)',
            descripcion_unidad='1 cama matrimonial. Ideal para parejas.', capacidad_personas=2, precio_base_pesos=55000,
        )
        trekking = ServicioRecreativo.objects.create(
            lugar=nativo, tipo_servicio=tipo['Trekking o senderismo'], nombre_servicio_recreativo='Trekking guiado al mirador',
            descripcion_servicio_recreativo='Caminata de dificultad baja con guía local y colación.',
            requisitos_participacion='Desde los 8 años. Zapatillas cómodas.', capacidad_personas=15, duracion_minutos=120,
            precio_base_pesos=15000,
        )
        FotoDelLugar.objects.create(lugar=nativo, unidad_reservable=robles, archivo_foto=_foto('Cabana Los Robles', (120, 80, 40), (50, 30, 15)))
        FotoDelLugar.objects.create(lugar=nativo, servicio_recreativo=trekking, archivo_foto=_foto('Trekking', (60, 110, 120), (20, 50, 60)))

        ServicioComplementario.objects.create(lugar=nativo, comodidad=comodidad['Wifi'], nombre_servicio_complementario='Wifi')
        ServicioComplementario.objects.create(lugar=nativo, comodidad=comodidad['Estacionamiento'], nombre_servicio_complementario='Estacionamiento')
        tinaja = ServicioComplementario.objects.create(
            lugar=nativo, comodidad=comodidad['Tinaja'], nombre_servicio_complementario='Tinaja caliente privada',
            descripcion_servicio_complementario='2 horas de agua caliente con vista al bosque.',
            es_adicional_pagado=True, precio_servicio_pesos=25000, tipo_cobro_servicio=opciones.TipoCobroServicio.POR_RESERVA,
        )
        ServicioComplementarioCompatible.objects.create(servicio_complementario=tinaja, unidad_reservable=robles)
        ServicioComplementarioCompatible.objects.create(servicio_complementario=tinaja, unidad_reservable=coigues)
        ServicioComplementario.objects.create(
            lugar=nativo, nombre_servicio_complementario='Desayuno campestre', descripcion_servicio_complementario='Pan amasado, huevos de campo y café.',
            es_adicional_pagado=True, precio_servicio_pesos=8000, tipo_cobro_servicio=opciones.TipoCobroServicio.POR_PERSONA,
        )
        bastones = ServicioComplementario.objects.create(
            lugar=nativo, nombre_servicio_complementario='Arriendo de bastones', es_adicional_pagado=True,
            precio_servicio_pesos=3000, tipo_cobro_servicio=opciones.TipoCobroServicio.POR_PERSONA,
        )
        ServicioComplementarioCompatible.objects.create(servicio_complementario=bastones, servicio_recreativo=trekking)

        # ---------------- Lugar 2: Huicalafquén (sin evaluaciones -> "Nuevo en BioTour")
        huica = LugarTuristico.objects.create(
            emprendedor=claudia, nombre_lugar='Complejo Turístico Huicalafquén', comuna=santa_barbara, sector_lugar='Sector Huicalafquén',
            descripcion_lugar='Espacio junto al río con cabañas, canopy y senderos.', telefono_lugar='+56976543210',
            reservas_habilitadas=True, politica_cancelacion=moderada,
            estado_lugar=opciones.EstadoLugar.PUBLICADO, fecha_hora_primera_publicacion=ahora - datetime.timedelta(days=2),
        )
        CategoriaDelLugar.objects.create(lugar=huica, categoria=categoria['Aventura'])
        CategoriaDelLugar.objects.create(lugar=huica, categoria=categoria['Río y piscina'])
        FotoDelLugar.objects.create(lugar=huica, archivo_foto=_foto('Huicalafquen', (40, 90, 120), (15, 40, 60)))
        UnidadReservable.objects.create(lugar=huica, tipo_servicio=tipo['Cabaña'], nombre_unidad='Cabaña Vista Río (4 personas)',
                                        capacidad_personas=4, precio_base_pesos=75000)
        ServicioRecreativo.objects.create(
            lugar=huica, tipo_servicio=tipo['Canopy'], nombre_servicio_recreativo='Circuito Canopy 300 m',
            capacidad_personas=10, duracion_minutos=60, hora_inicio_operacion=datetime.time(10, 0),
            hora_fin_operacion=datetime.time(18, 0), precio_base_pesos=18000,
            condiciones_seguridad='Uso obligatorio de casco y arnés. Se suspende con lluvia fuerte.',
        )

        # ---------------- Lugar 3: solo publicidad (pyme no formalizada)
        rosa_lugar = LugarTuristico.objects.create(
            emprendedor=rosa, nombre_lugar='Quesos y Mermeladas Doña Rosa', comuna=santa_barbara,
            descripcion_lugar='Venta de quesos de campo y mermeladas caseras. Visitas con aviso.', whatsapp_lugar='56965432109',
            estado_lugar=opciones.EstadoLugar.PUBLICADO, reservas_habilitadas=False, fecha_hora_primera_publicacion=ahora - datetime.timedelta(days=5),
        )
        FotoDelLugar.objects.create(lugar=rosa_lugar, archivo_foto=_foto('Dona Rosa', (150, 110, 50), (70, 45, 20)))

        # ---------------- Reservas y evaluaciones
        def reserva_unidad(viajero, unidad, llegada, noches, estado, adultos=2):
            return Reserva.objects.create(
                unidad_reservable=unidad, viajero=viajero, lugar=unidad.lugar, medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA,
                politica_cancelacion_al_reservar=unidad.lugar.politica_cancelacion, fecha_llegada=llegada,
                fecha_salida=llegada + datetime.timedelta(days=noches), hora_ingreso_reserva=unidad.hora_ingreso,
                hora_salida_reserva=unidad.hora_salida, cantidad_adultos=adultos,
                precio_total_pesos=unidad.precio_base_pesos * noches, estado_reserva=estado,
            )

        pasada_1 = reserva_unidad(camila, robles, hoy - datetime.timedelta(days=20), 2, opciones.EstadoReserva.ACEPTADA)
        pasada_2 = reserva_unidad(diego, coigues, hoy - datetime.timedelta(days=12), 1, opciones.EstadoReserva.ACEPTADA)
        reserva_unidad(camila, robles, hoy + datetime.timedelta(days=15), 3, opciones.EstadoReserva.PENDIENTE_CONFIRMACION, adultos=4)
        Reserva.objects.create(
            servicio_recreativo=trekking, viajero=diego, lugar=nativo, medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA,
            politica_cancelacion_al_reservar=flexible, fecha_actividad=hoy + datetime.timedelta(days=7),
            hora_inicio_actividad=datetime.time(10, 0), hora_fin_actividad=trekking.hora_termino(datetime.time(10, 0)),
            cantidad_adultos=3, precio_total_pesos=45000, estado_reserva=opciones.EstadoReserva.ESPERANDO_PAGO,
        )

        criterios = list(CriterioEvaluacion.objects.all())
        for reserva, autor, estrellas, texto in (
            (pasada_1, cuenta_camila, 5, 'Hermoso lugar, muy limpio y Pilar es muy atenta. La tinaja, increíble.'),
            (pasada_2, cuenta_diego, 4, 'Muy tranquilo. El camino de acceso es de ripio, conviene ir con calma.'),
        ):
            evaluacion = Evaluacion.objects.create(
                reserva=reserva, usuario_autor=autor, estrellas_generales=estrellas, texto_evaluacion=texto,
                estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA, fecha_hora_revision_evaluacion=ahora,
            )
            for criterio in criterios[:3]:
                CalificacionPorCriterio.objects.create(evaluacion=evaluacion, criterio_evaluacion=criterio, estrellas_criterio=estrellas)
            reserva.estado_aviso_evaluacion = opciones.EstadoAvisoEvaluacion.RESPONDIDO
            reserva.save(update_fields=['estado_aviso_evaluacion'])

        if opciones_cmd.get('verbosity', 1) == 0:
            return
        self.stdout.write(self.style.SUCCESS('Datos de demostración cargados.'))
        self.stdout.write(f'Contraseña de todas las cuentas de prueba: {CLAVE_DEMO}')
        self.stdout.write('  Administradora: admin@biotour.cl  (entra a /panel/)')
        self.stdout.write('  Emprendedoras:  pilar@nativo.cl · claudia@huicalafquen.cl · rosa@quesos.cl')
        self.stdout.write('  Viajeros:       camila@correo.cl · diego@correo.cl')
