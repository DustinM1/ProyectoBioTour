from django.db import IntegrityError
from django.test import TestCase

from .models import PoliticaCancelacion, TramoPoliticaCancelacion


class PruebasPoliticaCancelacion(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Política Moderada de los términos (punto 11). UNIÓN: ya la carga la migración de datos iniciales.
        cls.moderada = PoliticaCancelacion.objects.get(nombre_politica="Moderada")

    def test_con_6_dias_de_anticipacion_devuelve_100(self):
        self.assertEqual(self.moderada.porcentaje_devolucion_para(144), 100)

    def test_con_30_horas_de_anticipacion_devuelve_50(self):
        self.assertEqual(self.moderada.porcentaje_devolucion_para(30), 50)

    def test_con_10_horas_de_anticipacion_no_devuelve(self):
        self.assertEqual(self.moderada.porcentaje_devolucion_para(10), 0)

    def test_no_se_puede_repetir_un_tramo(self):
        with self.assertRaises(IntegrityError):
            TramoPoliticaCancelacion.objects.create(
                politica_cancelacion=self.moderada,
                horas_minimas_anticipacion=24,
                porcentaje_devolucion=30,
            )
