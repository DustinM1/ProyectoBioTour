import datetime

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogos import opciones
from cuentas.models import Usuario, Viajero
from fichas.models import LugarTuristico, UnidadReservable
from gestion import calificacion
from gestion.models import Aviso, SancionDeLugar
from reservas.models import Evaluacion, Reserva


class PruebasRegla6(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        cls.robles = UnidadReservable.objects.get(nombre_unidad__startswith='Cabaña Los Robles')
        cls.nativo = cls.robles.lugar
        cls.pilar = cls.nativo.emprendedor
        cls.admin = Usuario.objects.get(correo_usuario='administradora@ejemplo.cl')
        cls.diego = Viajero.objects.get(nombre_viajero='Diego')

    def _evaluacion_por_revisar(self, estrellas, unidad=None, dias_atras=5):
        unidad = unidad or self.robles
        llegada = timezone.localdate() - datetime.timedelta(days=dias_atras + 2)
        reserva = Reserva.objects.create(
            unidad_reservable=unidad, viajero=self.diego, lugar=unidad.lugar,
            medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA,
            politica_cancelacion_al_reservar=unidad.lugar.politica_cancelacion, fecha_llegada=llegada,
            fecha_salida=llegada + datetime.timedelta(days=1), hora_ingreso_reserva=unidad.hora_ingreso,
            hora_salida_reserva=unidad.hora_salida, cantidad_adultos=2, precio_total_pesos=unidad.precio_base_pesos,
            estado_reserva=opciones.EstadoReserva.ACEPTADA,
        )
        return Evaluacion.objects.create(reserva=reserva, usuario_autor=self.diego.usuario, estrellas_generales=estrellas,
                                         texto_evaluacion='Prueba')

    def _publicar(self, evaluacion):
        self.client.force_login(self.admin)
        return self.client.post(reverse('panel:revisar_evaluacion', args=[evaluacion.pk]), {'accion': 'publicar'}, follow=True)

    def test_bajo_3_con_5_evaluaciones_se_suspende_solo(self):
        for _ in range(2):
            self._publicar(self._evaluacion_por_revisar(1))
        self.nativo.refresh_from_db()
        self.assertEqual(self.nativo.estado_lugar, opciones.EstadoLugar.PUBLICADO)
        respuesta = self._publicar(self._evaluacion_por_revisar(1))
        self.assertContains(respuesta, 'se suspendieron solos')
        self.nativo.refresh_from_db()
        self.pilar.refresh_from_db()
        self.assertEqual(self.nativo.estado_lugar, opciones.EstadoLugar.SUSPENDIDO_POR_CALIFICACION)
        self.assertTrue(SancionDeLugar.objects.filter(lugar=self.nativo, tipo_sancion='baja_calificacion').exists())
        self.assertFalse(self.pilar.renovacion_suscripcion_activa)
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.pilar.usuario, tipo_aviso='suspension_por_calificacion').exists())
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.admin, tipo_aviso='suspension_por_calificacion').exists())
        self.assertNotContains(self.client.get(reverse('portal:inicio')), 'Complejo Turístico Nativo')

    def test_con_menos_de_5_no_se_suspende(self):
        for _ in range(2):
            self._publicar(self._evaluacion_por_revisar(1))
        self.assertEqual(calificacion.situacion(self.pilar)[0], calificacion.BIEN)
        self.nativo.refresh_from_db()
        self.assertEqual(self.nativo.estado_lugar, opciones.EstadoLugar.PUBLICADO)

    def test_cerca_de_3_le_avisa_a_catalina(self):
        for _ in range(3):
            respuesta = self._publicar(self._evaluacion_por_revisar(2))
        self.assertContains(respuesta, 'cerca del mínimo')
        self.nativo.refresh_from_db()
        self.assertEqual(self.nativo.estado_lugar, opciones.EstadoLugar.PUBLICADO)
        self.assertEqual(Aviso.objects.filter(usuario_destinatario=self.admin, tipo_aviso='alerta_baja_calificacion').count(), 1)
        self.assertContains(self.client.get(reverse('panel:inicio')), 'Complejo Turístico Nativo está cerca del mínimo')

    def test_el_promedio_junta_todos_los_lugares_de_la_pyme(self):
        otro = LugarTuristico.objects.create(
            emprendedor=self.pilar, nombre_lugar='Segundo lugar de Pilar', comuna=self.nativo.comuna,
            descripcion_lugar='Prueba', estado_lugar=opciones.EstadoLugar.PUBLICADO, reservas_habilitadas=True,
            politica_cancelacion=self.nativo.politica_cancelacion,
        )
        unidad = UnidadReservable.objects.create(lugar=otro, tipo_servicio=self.robles.tipo_servicio, nombre_unidad='Domo',
                                                 capacidad_personas=2, precio_base_pesos=40000)
        for estrellas in (5, 5, 5):
            self._publicar(self._evaluacion_por_revisar(estrellas, unidad))
        self._publicar(self._evaluacion_por_revisar(1))
        self.assertEqual(calificacion.promedio_emprendedor(self.pilar), (calificacion.truncar('4.16'), 6))
        self.assertEqual(calificacion.situacion(self.pilar)[0], calificacion.BIEN)

    def test_el_promedio_se_trunca(self):
        self.assertEqual(str(calificacion.truncar('2.96')), '2.9')
