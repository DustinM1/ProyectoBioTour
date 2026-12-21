from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import LugarTuristico, ServicioComplementarioCompatible, ServicioRecreativo, UnidadReservable


class FichasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_demo', verbosity=0)
        cls.nativo = LugarTuristico.objects.get(nombre_lugar='Complejo Turístico Nativo')

    def test_lugares_visibles(self):
        self.assertEqual(LugarTuristico.objects.visibles_en_portal().count(), 3)

    def test_adicionales_segun_compatibilidad(self):
        robles = UnidadReservable.objects.get(nombre_unidad__startswith='Cabaña Los Robles')
        trekking = ServicioRecreativo.objects.get(nombre_servicio_recreativo__startswith='Trekking')
        para_cabana = set(self.nativo.servicios_para(unidad=robles, solo_pagados=True).values_list('nombre_servicio_complementario', flat=True))
        para_trekking = set(self.nativo.servicios_para(actividad=trekking, solo_pagados=True).values_list('nombre_servicio_complementario', flat=True))
        self.assertEqual(para_cabana, {'Tinaja caliente privada', 'Desayuno campestre'})
        self.assertEqual(para_trekking, {'Arriendo de bastones', 'Desayuno campestre'})

    def test_compatibilidad_con_unidad_y_actividad_a_la_vez_no_se_permite(self):
        robles = UnidadReservable.objects.get(nombre_unidad__startswith='Cabaña Los Robles')
        trekking = ServicioRecreativo.objects.get(nombre_servicio_recreativo__startswith='Trekking')
        servicio = self.nativo.servicios_complementarios.get(nombre_servicio_complementario='Desayuno campestre')
        with self.assertRaises(IntegrityError), transaction.atomic():
            ServicioComplementarioCompatible.objects.create(servicio_complementario=servicio, unidad_reservable=robles, servicio_recreativo=trekking)

    def test_promedio_sin_redondear(self):
        promedio, total = self.nativo.calificacion_biotour()
        self.assertEqual(total, 2)
        self.assertEqual(str(promedio), '4.5')
