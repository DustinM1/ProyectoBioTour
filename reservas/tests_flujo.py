"""Pruebas del flujo completo de una reserva (equipo B, Integrantes 3 y 4).

Viajera reserva en 3 pasos → sube el comprobante → la pyme acepta → voucher →
después de la estadía evalúa → la administradora publica → se ve en la ficha.
También: cancelar con devolución, actividad con lista de horas, fechas cerradas y privacidad (regla 34).
"""
import datetime

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogos import opciones
from cuentas.models import Usuario
from fichas.models import FechaBloqueada, ServicioRecreativo, UnidadReservable
from gestion.models import Aviso

from . import servicios
from .models import Evaluacion, Reserva

E = opciones.EstadoReserva


def pdf():
    return SimpleUploadedFile('comprobante.pdf', b'%PDF-1.4 prueba', content_type='application/pdf')


class PruebasFlujoDeReserva(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        cls.robles = UnidadReservable.objects.get(nombre_unidad__startswith='Cabaña Los Robles')
        cls.trekking = ServicioRecreativo.objects.get(nombre_servicio_recreativo__startswith='Trekking')
        cls.camila = Usuario.objects.get(correo_usuario='camila@correo.cl')
        cls.pilar = Usuario.objects.get(correo_usuario='pilar@nativo.cl')
        cls.llegada = timezone.localdate() + datetime.timedelta(days=90)

    def reservar_cabana(self, llegada=None, noches=2):
        llegada = llegada or self.llegada
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:nueva_unidad', args=[self.robles.pk]), {
            'llegada': llegada.isoformat(), 'salida': (llegada + datetime.timedelta(days=noches)).isoformat(),
            'adultos': 2, 'ninos': 0,
        })
        self.assertEqual(r.status_code, 302)
        if r.url == reverse('reservas:paso_adicionales'):
            self.client.post(reverse('reservas:paso_adicionales'), {})
        r = self.client.post(reverse('reservas:paso_revisar'), {'acepto': 'on', 'confirmar': '1'})
        self.assertEqual(r.status_code, 302)
        return Reserva.objects.filter(viajero__usuario=self.camila).latest('fecha_hora_solicitud_reserva')

    def test_reserva_completa_hasta_el_voucher(self):
        reserva = self.reservar_cabana()
        self.assertEqual(reserva.estado_reserva, E.ESPERANDO_PAGO)
        self.assertEqual(reserva.precio_total_pesos, self.robles.precio_base_pesos * 2)  # calculado en el servidor
        self.assertEqual(reserva.politica_cancelacion_al_reservar, self.robles.lugar.politica_cancelacion)  # congelada
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.pilar, tipo_aviso='reserva_nueva').exists())
        # Sube el comprobante
        self.client.post(reverse('reservas:comprobante', args=[reserva.codigo_reserva]), {'comprobante': pdf()})
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.PENDIENTE_CONFIRMACION)
        self.assertContains(self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])),
                            'Pago recibido, pendiente de confirmación de la pyme')
        # La pyme acepta
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:aceptar_reserva', args=[reserva.codigo_reserva]))
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.ACEPTADA)
        self.assertIsNotNone(reserva.fecha_limite_evaluacion)
        self.client.force_login(self.camila)
        respuesta = self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva]))
        self.assertContains(respuesta, 'Este voucher no es un documento tributario')
        self.assertContains(respuesta, reserva.codigo_reserva)

    def test_no_se_puede_reservar_fechas_ocupadas(self):
        self.reservar_cabana()
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:nueva_unidad', args=[self.robles.pk]), {
            'llegada': self.llegada.isoformat(), 'salida': (self.llegada + datetime.timedelta(days=1)).isoformat(),
            'adultos': 2, 'ninos': 0,
        })
        self.assertContains(r, 'Esas fechas no están disponibles')

    def test_fechas_cerradas_no_se_pueden_reservar(self):
        FechaBloqueada.objects.create(unidad_reservable=self.robles, fecha_inicio_bloqueo=self.llegada,
                                      fecha_fin_bloqueo=self.llegada, motivo_bloqueo='Mantención')
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:nueva_unidad', args=[self.robles.pk]), {
            'llegada': self.llegada.isoformat(), 'salida': (self.llegada + datetime.timedelta(days=2)).isoformat(),
            'adultos': 2, 'ninos': 0,
        })
        self.assertContains(r, 'Esas fechas no están disponibles')

    def test_capacidad_maxima(self):
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:nueva_unidad', args=[self.robles.pk]), {
            'llegada': self.llegada.isoformat(), 'salida': (self.llegada + datetime.timedelta(days=2)).isoformat(),
            'adultos': self.robles.capacidad_personas + 1, 'ninos': 0,
        })
        self.assertContains(r, 'Caben como máximo')

    def test_actividad_solo_con_horas_de_la_lista(self):
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:nueva_actividad', args=[self.trekking.pk]), {
            'fecha': self.llegada.isoformat(), 'hora': '23:59', 'adultos': 2, 'ninos': 0,
        })
        self.assertEqual(r.status_code, 200)  # hora fuera de la lista: no avanza
        self.assertFalse(r.context['form'].is_valid())

    def test_viajera_cancela_con_devolucion_segun_politica(self):
        reserva = self.reservar_cabana()
        self.client.post(reverse('reservas:comprobante', args=[reserva.codigo_reserva]), {'comprobante': pdf()})
        self.client.post(reverse('reservas:cancelar', args=[reserva.codigo_reserva]), {'motivo': 'Cambio de planes', 'confirmo': 'on'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.CANCELADA)
        self.assertEqual(reserva.cancelada_por, opciones.QuienCancelaReserva.VIAJERO)
        self.assertEqual(reserva.porcentaje_devolucion_aplicado, 100)  # Flexible, 90 días antes
        self.assertEqual(reserva.monto_devolucion_pesos, reserva.precio_total_pesos)

    def test_pyme_cancela_y_registra_la_devolucion(self):
        reserva = self.reservar_cabana()
        self.client.post(reverse('reservas:comprobante', args=[reserva.codigo_reserva]), {'comprobante': pdf()})
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:cancelar_reserva', args=[reserva.codigo_reserva]), {'motivo': 'Corte de camino'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.porcentaje_devolucion_aplicado, 100)
        self.client.post(reverse('fichas:registrar_devolucion', args=[reserva.codigo_reserva]), {'comprobante': pdf()})
        reserva.refresh_from_db()
        self.assertIsNotNone(reserva.fecha_hora_devolucion)
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.camila, tipo_aviso='devolucion_registrada').exists())

    def test_la_administradora_no_ve_reservas(self):
        reserva = self.reservar_cabana()
        self.client.force_login(Usuario.objects.get(correo_usuario='admin@biotour.cl'))
        self.assertEqual(self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])).status_code, 404)

    def test_otro_viajero_no_ve_la_reserva(self):
        reserva = self.reservar_cabana()
        self.client.force_login(Usuario.objects.get(correo_usuario='diego@correo.cl'))
        self.assertEqual(self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])).status_code, 404)

    def test_reserva_sin_comprobante_vence(self):
        reserva = self.reservar_cabana()
        self.assertEqual(servicios.expirar_sin_comprobante(timezone.now() + datetime.timedelta(days=3)), 1)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.EXPIRADA)  # v11: una reserva sin pago a tiempo queda "expirada"

    def test_evaluar_despues_de_la_estadia_y_publicar(self):
        pasada = timezone.localdate() - datetime.timedelta(days=5)
        reserva = Reserva.objects.create(
            unidad_reservable=self.robles, lugar=self.robles.lugar, viajero=self.camila.viajero,
            medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA,
            politica_cancelacion_al_reservar=self.robles.lugar.politica_cancelacion,
            fecha_llegada=pasada, fecha_salida=pasada + datetime.timedelta(days=1),
            hora_ingreso_reserva=self.robles.hora_ingreso, hora_salida_reserva=self.robles.hora_salida,
            cantidad_adultos=2, cantidad_ninos=0, precio_total_pesos=1000, estado_reserva=E.ACEPTADA,
            fecha_hora_solicitud_reserva=timezone.now(), fecha_limite_evaluacion=timezone.localdate() + datetime.timedelta(days=10),
        )
        self.client.force_login(self.camila)
        self.assertContains(self.client.get(reverse('reservas:mis_reservas')), 'Evaluar')
        self.client.post(reverse('reservas:evaluar', args=[reserva.codigo_reserva]), {'estrellas': '5', 'texto': 'Hermoso lugar de prueba'})
        evaluacion = Evaluacion.objects.get(reserva=reserva)
        self.assertEqual(evaluacion.estado_evaluacion, opciones.EstadoEvaluacion.POR_REVISAR)
        self.assertNotContains(self.client.get(reverse('portal:ficha_lugar', args=[self.robles.lugar.pk])), 'Hermoso lugar de prueba')
        self.client.force_login(Usuario.objects.get(correo_usuario='admin@biotour.cl'))
        self.client.post(reverse('panel:revisar_evaluacion', args=[evaluacion.pk]), {'accion': 'publicar'})
        self.assertContains(self.client.get(reverse('portal:ficha_lugar', args=[self.robles.lugar.pk])), 'Hermoso lugar de prueba')

    def test_no_publicar_sin_motivo(self):
        reserva = Reserva.objects.filter(evaluaciones__isnull=False).first()
        evaluacion = reserva.evaluaciones.first()
        evaluacion.estado_evaluacion = opciones.EstadoEvaluacion.POR_REVISAR
        evaluacion.save()
        self.client.force_login(Usuario.objects.get(correo_usuario='admin@biotour.cl'))
        self.client.post(reverse('panel:revisar_evaluacion', args=[evaluacion.pk]), {'accion': 'no_publicar'})
        evaluacion.refresh_from_db()
        self.assertEqual(evaluacion.estado_evaluacion, opciones.EstadoEvaluacion.POR_REVISAR)

    def test_favoritos(self):
        self.client.force_login(self.camila)
        self.client.post(reverse('reservas:favorito', args=[self.robles.lugar.pk]))
        self.assertContains(self.client.get(reverse('reservas:mis_favoritos')), self.robles.lugar.nombre_lugar)
