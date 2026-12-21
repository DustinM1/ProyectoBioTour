import datetime

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from catalogos import opciones
from fichas.models import ServicioRecreativo, UnidadReservable

from . import reglas
from .models import Reserva


class ReservaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_demo', verbosity=0)
        cls.robles = UnidadReservable.objects.get(nombre_unidad__startswith='Cabaña Los Robles')
        cls.trekking = ServicioRecreativo.objects.get(nombre_servicio_recreativo__startswith='Trekking')

    def test_codigo_de_reserva(self):
        for reserva in Reserva.objects.all():
            self.assertRegex(reserva.codigo_reserva, r'^BT-[A-HJ-NP-Z2-9]{6}$')

    def test_no_se_puede_reservar_unidad_y_actividad_juntas(self):
        reserva = Reserva.objects.filter(unidad_reservable__isnull=False).first()
        reserva.servicio_recreativo = self.trekking
        with self.assertRaises(IntegrityError), transaction.atomic():
            reserva.save()

    def test_hora_de_termino_de_la_actividad(self):
        self.assertEqual(self.trekking.hora_termino(datetime.time(10, 0)), datetime.time(12, 0))

    def test_devolucion_segun_politica_congelada(self):
        reserva = Reserva.objects.filter(estado_reserva=opciones.EstadoReserva.PENDIENTE_CONFIRMACION).first()
        inicio = reglas.inicio_del_servicio(reserva)
        # Flexible: con 2 días de anticipación se devuelve todo; con 10 horas, nada.
        self.assertEqual(reglas.devolucion_por_cancelacion(reserva, 'viajero', inicio - datetime.timedelta(days=2))[0], 100)
        self.assertEqual(reglas.devolucion_por_cancelacion(reserva, 'viajero', inicio - datetime.timedelta(hours=10)), (0, 0))
        # Si cancela la pyme, siempre 100 %.
        self.assertEqual(reglas.devolucion_por_cancelacion(reserva, 'emprendedor', inicio - datetime.timedelta(hours=1))[0], 100)

    def test_subtotal_adicional(self):
        desayuno = self.robles.lugar.servicios_complementarios.get(nombre_servicio_complementario='Desayuno campestre')
        self.assertEqual(reglas.subtotal_adicional(desayuno, cantidad_personas=4), 32000)

    # ------------------------------------------------------------------
    # Reglas que eran del Integrante 3 (ya hechas).
    # ------------------------------------------------------------------

    def test_unidad_ocupada_no_disponible(self):
        ocupada = Reserva.objects.get(estado_reserva=opciones.EstadoReserva.PENDIENTE_CONFIRMACION)
        self.assertFalse(reglas.unidad_disponible(self.robles, ocupada.fecha_llegada, ocupada.fecha_salida))
        # El día de salida de una reserva puede ser el día de llegada de otra.
        self.assertTrue(reglas.unidad_disponible(self.robles, ocupada.fecha_salida, ocupada.fecha_salida + datetime.timedelta(days=1)))

    def test_cupos_de_la_actividad(self):
        reserva = Reserva.objects.get(servicio_recreativo=self.trekking)
        self.assertEqual(reglas.cupos_disponibles_actividad(self.trekking, reserva.fecha_actividad, reserva.hora_inicio_actividad), 12)

    def test_horario_de_la_actividad(self):
        self.assertTrue(reglas.hora_dentro_del_horario(self.trekking, datetime.time(15, 0)))   # termina 17:00
        self.assertFalse(reglas.hora_dentro_del_horario(self.trekking, datetime.time(16, 30)))  # terminaría 18:30
