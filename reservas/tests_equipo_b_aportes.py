"""
Pruebas de las funciones del equipo B que se integraron en la base del equipo A (21 de diciembre):
- Bloqueo después de 5 intentos fallidos de ingreso (Javier).
- Avisos importantes también por correo (Javier) y voucher por correo al aceptar (Luis Torres).
- Cierre de actividades por horas, calendario semanal y recordatorio para evaluar (Seba).
- Mapa para marcar el lugar en el paso 1 de la ficha.
"""
import datetime
from io import StringIO

from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from catalogos import opciones
from cuentas.models import Usuario
from fichas.models import FechaBloqueada, ServicioRecreativo, UnidadReservable
from gestion.models import Aviso

from . import reglas
from .models import Reserva

E = opciones.EstadoReserva
CLAVE = 'BioTour.Demo2026'


def pdf():
    return SimpleUploadedFile('comprobante.pdf', b'%PDF-1.4 prueba', content_type='application/pdf')


class BaseAportes(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        cls.robles = UnidadReservable.objects.get(nombre_unidad__startswith='Cabaña Los Robles')
        cls.trekking = ServicioRecreativo.objects.get(nombre_servicio_recreativo__startswith='Trekking')
        cls.camila = Usuario.objects.get(correo_usuario='camila@correo.cl')
        cls.pilar = Usuario.objects.get(correo_usuario='pilar@nativo.cl')
        cls.dia = timezone.localdate() + datetime.timedelta(days=60)

    def setUp(self):
        cache.clear()

    def reserva_pasada(self, dias_para_evaluar):
        llegada = timezone.localdate() - datetime.timedelta(days=10)
        return Reserva.objects.create(
            unidad_reservable=self.robles, viajero=self.camila.viajero, lugar=self.robles.lugar,
            medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA, cantidad_adultos=2, cantidad_ninos=0,
            precio_total_pesos=140000, estado_reserva=E.ACEPTADA, fecha_llegada=llegada,
            politica_cancelacion_al_reservar=self.robles.lugar.politica_cancelacion,
            fecha_salida=llegada + datetime.timedelta(days=2), hora_ingreso_reserva=datetime.time(15),
            hora_salida_reserva=datetime.time(11),
            fecha_limite_evaluacion=timezone.localdate() + datetime.timedelta(days=dias_para_evaluar))

    def reservar_cabana(self, llegada=None):
        llegada = llegada or self.dia
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:nueva_unidad', args=[self.robles.pk]), {
            'llegada': llegada.isoformat(), 'salida': (llegada + datetime.timedelta(days=2)).isoformat(), 'adultos': 2, 'ninos': 0})
        if r.url == reverse('reservas:paso_adicionales'):
            self.client.post(reverse('reservas:paso_adicionales'), {})
        self.client.post(reverse('reservas:paso_revisar'), {'acepto': 'on', 'confirmar': '1'})
        return Reserva.objects.filter(viajero__usuario=self.camila).latest('fecha_hora_solicitud_reserva')


class BloqueoDeIngresoTests(BaseAportes):
    url = property(lambda self: reverse('cuentas:ingresar'))

    def test_cinco_intentos_fallidos_bloquean_aunque_despues_la_clave_sea_correcta(self):
        for _ in range(5):
            self.client.post(self.url, {'username': 'camila@correo.cl', 'password': 'otra-clave'})
        r = self.client.post(self.url, {'username': 'camila@correo.cl', 'password': CLAVE})
        self.assertContains(r, 'Demasiados intentos fallidos')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_el_bloqueo_es_por_correo_y_un_ingreso_correcto_reinicia_la_cuenta(self):
        for _ in range(5):
            self.client.post(self.url, {'username': 'camila@correo.cl', 'password': 'otra-clave'})
        r = self.client.post(self.url, {'username': 'pilar@nativo.cl', 'password': CLAVE})
        self.assertEqual(r.status_code, 302)  # otra persona sigue pudiendo entrar
        self.client.logout()
        cache.clear()
        for _ in range(4):
            self.client.post(self.url, {'username': 'camila@correo.cl', 'password': 'otra-clave'})
        self.client.post(self.url, {'username': 'camila@correo.cl', 'password': CLAVE})
        self.client.logout()
        for _ in range(4):
            self.client.post(self.url, {'username': 'camila@correo.cl', 'password': 'otra-clave'})
        r = self.client.post(self.url, {'username': 'camila@correo.cl', 'password': CLAVE})
        self.assertEqual(r.status_code, 302)  # el ingreso correcto anterior borró los intentos

    @override_settings(BIOTOUR_MAX_INTENTOS_INGRESO=2)
    def test_el_limite_se_puede_cambiar_en_los_ajustes(self):
        for _ in range(2):
            self.client.post(self.url, {'username': 'camila@correo.cl', 'password': 'otra-clave'})
        self.assertContains(self.client.post(self.url, {'username': 'camila@correo.cl', 'password': CLAVE}), 'Demasiados intentos')


class CorreosTests(BaseAportes):
    def test_aceptar_manda_un_solo_correo_con_el_voucher(self):
        reserva = self.reservar_cabana()
        self.client.post(reverse('reservas:comprobante', args=[reserva.codigo_reserva]), {'comprobante': pdf()})
        mail.outbox.clear()
        self.client.force_login(self.pilar)
        r = self.client.post(reverse('fichas:aceptar_reserva', args=[reserva.codigo_reserva]), follow=True)
        self.assertContains(r, 'se lo enviamos por correo')
        al_viajero = [m for m in mail.outbox if 'camila@correo.cl' in m.to]
        self.assertEqual(len(al_viajero), 1)
        self.assertIn(reserva.codigo_reserva, al_viajero[0].subject)
        self.assertIn('Cabaña Los Robles', al_viajero[0].body)
        self.assertIn(reverse('reservas:detalle', args=[reserva.codigo_reserva]), al_viajero[0].body)
        self.assertIn('no es un documento tributario', al_viajero[0].body)

    def test_si_el_correo_falla_la_reserva_igual_queda_aceptada(self):
        reserva = self.reservar_cabana()
        self.client.post(reverse('reservas:comprobante', args=[reserva.codigo_reserva]), {'comprobante': pdf()})
        self.client.force_login(self.pilar)
        with self.settings(EMAIL_BACKEND='reservas.tests_equipo_b_aportes.CorreoCaido'), \
                self.assertLogs('reservas.correos', level='WARNING'):
            r = self.client.post(reverse('fichas:aceptar_reserva', args=[reserva.codigo_reserva]), follow=True)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.ACEPTADA)
        self.assertContains(r, 'No pudimos enviarle el voucher por correo')

    def test_avisos_importantes_llegan_por_correo(self):
        mail.outbox.clear()
        reserva = self.reservar_cabana()
        self.assertTrue(any('pilar@nativo.cl' in m.to and 'reserva nueva' in m.subject for m in mail.outbox))
        self.client.post(reverse('reservas:cancelar', args=[reserva.codigo_reserva]), {'motivo': 'Cambio de planes', 'confirmo': 'on'})
        self.assertTrue(any('pilar@nativo.cl' in m.to and 'cancelada' in m.subject for m in mail.outbox))

    def test_avisos_que_no_son_importantes_no_mandan_correo(self):
        from cuentas.avisos import crear_aviso
        mail.outbox.clear()
        crear_aviso(self.camila, 'evaluacion_publicada', 'Tu evaluación se publicó.')
        self.assertEqual(mail.outbox, [])
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.camila, tipo_aviso='evaluacion_publicada').exists())

    def test_recordatorio_para_evaluar_una_sola_vez(self):
        reserva = self.reserva_pasada(2)
        mail.outbox.clear()
        salida = StringIO()
        call_command('recordar_evaluaciones', stdout=salida)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(reverse('reservas:evaluar', args=[reserva.codigo_reserva]), mail.outbox[0].body)
        self.assertTrue(Aviso.objects.filter(reserva=reserva, tipo_aviso='recordatorio_evaluacion').exists())
        call_command('recordar_evaluaciones', stdout=StringIO())
        self.assertEqual(len(mail.outbox), 1)  # no se repite

    def test_recordatorio_simulado_no_manda_nada(self):
        reserva = self.reserva_pasada(1)
        mail.outbox.clear()
        salida = StringIO()
        call_command('recordar_evaluaciones', '--simular', stdout=salida)
        self.assertEqual(mail.outbox, [])
        self.assertIn(reserva.codigo_reserva, salida.getvalue())


class CorreoCaido:
    """Servidor de correo que siempre falla (para probar que la acción no se detiene)."""
    def __init__(self, *args, **kwargs):
        pass

    def send_messages(self, mensajes):
        raise OSError('Servidor de correo caído')


class CierrePorHorasTests(BaseAportes):
    def cerrar(self, **datos):
        self.client.force_login(self.pilar)
        base = {'que': f'a{self.trekking.pk}', 'fecha_inicio_bloqueo': self.dia.isoformat(),
                'fecha_fin_bloqueo': self.dia.isoformat(), 'motivo_bloqueo': 'Mantención del sendero'}
        base.update(datos)
        return self.client.post(reverse('fichas:bloqueos'), base, follow=True)

    def test_cerrar_unas_horas_solo_bloquea_ese_horario(self):
        r = self.cerrar(hora_inicio_bloqueo='10:00', hora_fin_bloqueo='12:00')
        self.assertContains(r, 'de 10:00 a 12:00')
        self.assertEqual(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(10, 0)), 0)
        self.assertEqual(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(11, 30)), 0)
        self.assertEqual(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(9, 0)), 0)  # 9 a 11: se topa
        self.assertGreater(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(8, 0)), 0)  # 8 a 10: justo antes
        self.assertGreater(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(14, 0)), 0)

    def test_no_se_cierra_dos_veces_lo_mismo(self):
        self.cerrar(hora_inicio_bloqueo='10:00', hora_fin_bloqueo='12:00')
        self.assertContains(self.cerrar(hora_inicio_bloqueo='11:00', hora_fin_bloqueo='13:00'), 'Eso ya estaba cerrado')
        self.assertEqual(FechaBloqueada.objects.filter(servicio_recreativo=self.trekking).count(), 1)
        self.cerrar(hora_inicio_bloqueo='14:00', hora_fin_bloqueo='15:00')  # otro horario sí se puede
        self.assertEqual(FechaBloqueada.objects.filter(servicio_recreativo=self.trekking).count(), 2)

    def test_cerrar_el_dia_completo_sigue_funcionando(self):
        self.cerrar()
        self.assertEqual(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(14, 0)), 0)

    def test_horas_mal_escritas_se_rechazan(self):
        self.assertContains(self.cerrar(hora_inicio_bloqueo='12:00', hora_fin_bloqueo='10:00'), 'tiene que ser después')
        self.assertContains(self.cerrar(hora_inicio_bloqueo='10:00'), 'Escribe las dos horas')
        r = self.cerrar(que=f'u{self.robles.pk}', hora_inicio_bloqueo='10:00', hora_fin_bloqueo='12:00')
        self.assertContains(r, 'son solo para actividades')
        self.assertFalse(FechaBloqueada.objects.filter(hora_inicio_bloqueo__isnull=False).exists())

    def test_la_base_de_datos_rechaza_horas_invalidas(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            FechaBloqueada.objects.create(unidad_reservable=self.robles, fecha_inicio_bloqueo=self.dia, fecha_fin_bloqueo=self.dia,
                                          hora_inicio_bloqueo=datetime.time(10), hora_fin_bloqueo=datetime.time(12))
        with self.assertRaises(IntegrityError), transaction.atomic():
            FechaBloqueada.objects.create(servicio_recreativo=self.trekking, fecha_inicio_bloqueo=self.dia, fecha_fin_bloqueo=self.dia,
                                          hora_inicio_bloqueo=datetime.time(12), hora_fin_bloqueo=datetime.time(10))

    def test_un_cierre_de_horas_no_saca_la_actividad_del_buscador(self):
        self.cerrar(hora_inicio_bloqueo='10:00', hora_fin_bloqueo='12:00')
        from portal.views import _disponible
        FechaBloqueada.objects.create(unidad_reservable=self.robles, fecha_inicio_bloqueo=self.dia, fecha_fin_bloqueo=self.dia, motivo_bloqueo='x')
        for unidad in self.trekking.lugar.unidades.exclude(pk=self.robles.pk):
            FechaBloqueada.objects.create(unidad_reservable=unidad, fecha_inicio_bloqueo=self.dia, fecha_fin_bloqueo=self.dia, motivo_bloqueo='x')
        # Con las cabañas cerradas, el lugar aparece solo gracias a la actividad, que está abierta fuera de 10:00 a 12:00
        self.assertTrue(_disponible(self.trekking.lugar, self.dia, self.dia + datetime.timedelta(days=1), 1))
        FechaBloqueada.objects.create(servicio_recreativo=self.trekking, fecha_inicio_bloqueo=self.dia, fecha_fin_bloqueo=self.dia, motivo_bloqueo='x')
        self.assertFalse(_disponible(self.trekking.lugar, self.dia, self.dia + datetime.timedelta(days=1), 1))

    def test_no_se_puede_cerrar_horas_con_reservas(self):
        from reservas.models import Reserva as R
        hora = reglas.horas_de_inicio_validas(self.trekking)[0]
        R.objects.create(servicio_recreativo=self.trekking, viajero=self.camila.viajero, lugar=self.trekking.lugar,
                         medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA, cantidad_adultos=1, cantidad_ninos=0,
                         precio_total_pesos=1000, estado_reserva=E.ACEPTADA, fecha_actividad=self.dia,
                         politica_cancelacion_al_reservar=self.trekking.lugar.politica_cancelacion,
                         hora_inicio_actividad=hora, hora_fin_actividad=self.trekking.hora_termino(hora))
        r = self.cerrar(hora_inicio_bloqueo=hora.strftime('%H:%M'), hora_fin_bloqueo=self.trekking.hora_termino(hora).strftime('%H:%M'))
        self.assertContains(r, 'ya tienen reservas')


class CalendarioYMapaTests(BaseAportes):
    def test_calendario_semanal_muestra_llegadas_de_hoy_y_cierres_por_horas(self):
        hoy = timezone.localdate()
        reserva = self.reservar_cabana(llegada=hoy)
        FechaBloqueada.objects.create(servicio_recreativo=self.trekking, fecha_inicio_bloqueo=hoy, fecha_fin_bloqueo=hoy,
                                      hora_inicio_bloqueo=datetime.time(10), hora_fin_bloqueo=datetime.time(12), motivo_bloqueo='x')
        self.client.force_login(self.pilar)
        r = self.client.get(reverse('fichas:calendario') + '?vista=semana')
        self.assertContains(r, 'Llegan hoy (1)')
        self.assertContains(r, reserva.codigo_reserva)
        self.assertContains(r, 'Cerrado de 10:00 a 12:00')
        siguiente = self.client.get(reverse('fichas:calendario') + f'?vista=semana&semana={(hoy + datetime.timedelta(days=7)).isoformat()}')
        self.assertEqual(siguiente.status_code, 200)

    def test_calendario_mensual_no_marca_cerrado_el_dia_por_un_cierre_de_horas(self):
        FechaBloqueada.objects.create(servicio_recreativo=self.trekking, fecha_inicio_bloqueo=self.dia, fecha_fin_bloqueo=self.dia,
                                      hora_inicio_bloqueo=datetime.time(10), hora_fin_bloqueo=datetime.time(12), motivo_bloqueo='x')
        self.client.force_login(self.pilar)
        r = self.client.get(reverse('fichas:calendario'), {'ver': f'a{self.trekking.pk}', 'mes': f'{self.dia.year}-{self.dia.month}'})
        self.assertContains(r, 'Cerrado de 10:00 a 12:00')
        dia = next(d for semana in r.context['semanas'] for d in semana if d and d['fecha'] == self.dia)
        self.assertEqual(dia['estado'], 'libre')

    def test_calendario_semanal_solo_para_emprendedores(self):
        self.client.force_login(self.camila)
        self.assertNotEqual(self.client.get(reverse('fichas:calendario') + '?vista=semana').status_code, 200)

    def test_paso_1_trae_el_mapa_y_guarda_las_coordenadas(self):
        self.client.force_login(self.pilar)
        lugar = self.robles.lugar
        r = self.client.get(reverse('fichas:lugar_editar', args=[lugar.pk]))
        self.assertContains(r, 'data-mapa-lugar')
        self.assertContains(r, 'js/mapa_lugar.js')
        self.assertContains(r, 'name="latitud_lugar"')


class TerminosReales(BaseAportes):
    """Los PDF de términos se publican desde el panel de la administradora y el sistema los usa en todos lados."""
    def publicar(self, publico):
        admin = Usuario.objects.filter(rol_usuario='administradora').first()
        self.client.force_login(admin)
        archivo = SimpleUploadedFile(f'BioTour_Terminos_{publico}.pdf', b'%PDF-1.4 terminos', content_type='application/pdf')
        r = self.client.post(reverse('panel:nueva_version_terminos'), {
            'publico_de_terminos': publico, 'numero_version': '1.0', 'archivo_pdf_terminos': archivo,
            'fecha_hora_vigencia_terminos': (timezone.localtime() - datetime.timedelta(minutes=1)).strftime('%Y-%m-%dT%H:%M'),
            'pedir_nueva_aceptacion': 'on'})
        self.assertEqual(r.status_code, 302)
        self.client.logout()

    def test_publicar_terminos_y_pedir_nueva_aceptacion(self):
        self.publicar('viajeros')
        self.publicar('prestadores')
        self.assertContains(self.client.get(reverse('portal:terminos', args=['viajeros'])), 'Versión 1.0')
        self.assertContains(self.client.get(reverse('cuentas:registro_viajero')), reverse('portal:terminos', args=['viajeros']))
        self.client.force_login(self.camila)
        self.assertIsNotNone(self.client.get(reverse('reservas:mis_reservas')).context['terminos_por_aceptar'])
        self.client.post(reverse('portal:aceptar_terminos'), {'acepto': 'on'})
        self.assertIsNone(self.client.get(reverse('reservas:mis_reservas')).context['terminos_por_aceptar'])
        self.client.logout()
        self.client.post(reverse('cuentas:registro_viajero'), {
            'nombre_viajero': 'Tomás Andrés', 'apellido_paterno_viajero': 'Fuentealba', 'apellido_materno_viajero': 'Vera',
            'correo_usuario': 'tomas.fuentealba@ejemplo.cl', 'telefono_viajero': '', 'password1': 'Araucaria.Nevada.2027',
            'password2': 'Araucaria.Nevada.2027', 'acepta_terminos': 'on'})
        from contenido.models import AceptacionTerminos
        acepto = AceptacionTerminos.objects.get(usuario__correo_usuario='tomas.fuentealba@ejemplo.cl')
        self.assertEqual(acepto.version_terminos.numero_version, '1.0')
