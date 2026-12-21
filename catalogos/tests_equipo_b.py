from django.test import TestCase

from .models import Comuna, CriterioEvaluacion, PlanSuscripcion, PoliticaCancelacion


class DatosInicialesTests(TestCase):
    """La migración 0002 deja las listas de Catalina cargadas en cualquier base nueva."""

    def test_comunas_de_la_provincia(self):
        self.assertEqual(Comuna.objects.count(), 14)
        self.assertTrue(Comuna.objects.get(nombre_comuna='Santa Bárbara').comuna_activa)

    def test_planes_y_criterios(self):
        self.assertEqual(PlanSuscripcion.objects.count(), 3)
        self.assertIsNone(PlanSuscripcion.objects.get(nombre_plan='Plan 3').precio_mensual_pesos)
        self.assertEqual(CriterioEvaluacion.objects.count(), 5)

    def test_tramos_de_las_politicas(self):
        moderada = PoliticaCancelacion.objects.get(nombre_politica='Moderada')
        self.assertEqual(moderada.porcentaje_para(200), 100)   # más de 5 días
        self.assertEqual(moderada.porcentaje_para(120), 100)   # justo 5 días
        self.assertEqual(moderada.porcentaje_para(48), 50)     # 2 días
        self.assertEqual(moderada.porcentaje_para(10), 0)      # menos de 24 horas
        estricta = PoliticaCancelacion.objects.get(nombre_politica='Estricta')
        self.assertEqual(estricta.porcentaje_para(24 * 10), 50)
        self.assertEqual(estricta.porcentaje_para(24 * 6), 0)
