from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from fichas.models import LugarTuristico
from portal.templatetags.biotour import nota, pesos, rango_calificacion


class PortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_demo', verbosity=0)

    def test_paginas_publicas(self):
        for nombre in ('portal:inicio', 'portal:buscar', 'portal:postula', 'cuentas:ingresar', 'cuentas:registro_viajero'):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)

    def test_ficha_nuevo_en_biotour_y_contacto_oculto(self):
        huica = LugarTuristico.objects.get(nombre_lugar__contains='Huicalafquén')
        respuesta = self.client.get(reverse('portal:ficha_lugar', args=[huica.pk]))
        self.assertContains(respuesta, 'Nuevo en BioTour')
        self.assertNotContains(respuesta, huica.telefono_lugar)

    def test_ficha_solo_publicidad_sin_boton_reservar(self):
        rosa = LugarTuristico.objects.get(nombre_lugar__contains='Doña Rosa')
        respuesta = self.client.get(reverse('portal:ficha_lugar', args=[rosa.pk]))
        self.assertContains(respuesta, 'Solo publicidad')
        self.assertNotContains(respuesta, '/reservas/nueva/')

    def test_formatos_chilenos(self):
        self.assertEqual(pesos(119990), '$119.990')
        self.assertEqual(nota(2.96), '2,9')          # se trunca: no se muestra 3,0 a un lugar bajo 3
        self.assertEqual(rango_calificacion(4.5), 'Excelente')
        self.assertEqual(rango_calificacion(None), 'Nuevo en BioTour')
