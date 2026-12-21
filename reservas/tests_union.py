"""Pruebas de la corrección hecha al unir los proyectos (docs/UNION.md, punto 4).

Antes, /reservas/nueva/... abría el formulario aunque el lugar estuviera en borrador
o la pyme no pudiera recibir reservas. Ahora responde 404 en esos casos.
"""
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from catalogos import opciones
from cuentas.models import Usuario
from fichas.models import ServicioRecreativo, UnidadReservable


class PruebasReservaSoloEnLugaresVisibles(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("cargar_datos_ejemplo", verbosity=0)  # términos vigentes
        call_command("cargar_demo", verbosity=0)
        cls.robles = UnidadReservable.objects.get(nombre_unidad__startswith="Cabaña Los Robles")
        cls.trekking = ServicioRecreativo.objects.get(nombre_servicio_recreativo__startswith="Trekking")

    def setUp(self):
        self.client.force_login(Usuario.objects.get(correo_usuario="camila@correo.cl"))

    def test_lugar_publicado_abre_el_formulario(self):
        respuesta = self.client.get(reverse("reservas:nueva_unidad", args=[self.robles.pk]))
        self.assertEqual(respuesta.status_code, 200)

    def test_lugar_en_borrador_no_se_puede_reservar(self):
        lugar = self.robles.lugar
        lugar.estado_lugar = opciones.EstadoLugar.BORRADOR
        lugar.save(update_fields=["estado_lugar"])
        self.assertEqual(self.client.get(reverse("reservas:nueva_unidad", args=[self.robles.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("reservas:nueva_actividad", args=[self.trekking.pk])).status_code, 404)

    def test_pyme_sin_plan_vigente_no_recibe_reservas(self):
        emprendedor = self.robles.lugar.emprendedor
        emprendedor.dias_prueba_asignados = 0  # se le terminó la prueba y no ha pagado
        emprendedor.save(update_fields=["dias_prueba_asignados"])
        self.assertEqual(self.client.get(reverse("reservas:nueva_unidad", args=[self.robles.pk])).status_code, 404)

    def test_lugar_sin_plan_vigente_no_aparece_en_el_portal(self):
        emprendedor = self.robles.lugar.emprendedor
        emprendedor.dias_prueba_asignados = 0
        emprendedor.save(update_fields=["dias_prueba_asignados"])
        self.assertEqual(self.client.get(reverse("portal:ficha_lugar", args=[self.robles.lugar.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("portal:buscar")), self.robles.lugar.nombre_lugar)
