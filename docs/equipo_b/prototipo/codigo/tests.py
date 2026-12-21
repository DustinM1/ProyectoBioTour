from datetime import date
from django.core.exceptions import ValidationError
from django.test import TestCase, Client
from django.urls import reverse
from inicio.reglas import (
    calcular_precio_final,
    verificar_penalizacion,
    hay_bloqueo_fechas,
)


class PruebasFuncionalesPF01(TestCase):
    """1. Pruebas funcionales: cada regla individual por separado."""

    def test_01_cabana_exclusiva_con_persona_extra_y_cupon(self):
        total = calcular_precio_final(
            tipo_reserva="Por_Exclusividad",
            categoria="Cabañas",
            precio_base=40000,
            dias=2,
            personas=4,
            capacidad_maxima=4,
            capacidad_base=3,
            precio_persona_extra=5000,
            cupon_porcentaje=15,
        )
        self.assertEqual(total, 76500)

    def test_02_rechaza_exceso_de_capacidad(self):
        with self.assertRaises(ValidationError):
            calcular_precio_final(
                tipo_reserva="Por_Exclusividad",
                categoria="Cabañas",
                precio_base=40000,
                dias=2,
                personas=5,
                capacidad_maxima=4,
                capacidad_base=3,
                precio_persona_extra=5000,
            )

    def test_03_rechaza_cupon_en_categoria_camping(self):
        with self.assertRaises(ValidationError):
            calcular_precio_final(
                tipo_reserva="Por_cupos",
                categoria="Camping",
                precio_base=12000,
                dias=1,
                personas=3,
                capacidad_maxima=30,
                cupon_porcentaje=15,
            )


class PruebasIntegracionPI01(TestCase):
    """2. Pruebas de integración: vistas, sesiones y reglas trabajando juntas."""

    def setUp(self):
        self.client = Client()

    def test_01_integracion_registro_viajero_a_reservas(self):
        respuesta = self.client.post(
            reverse("viajero_acceso"),
            {
                "accion": "registro",
                "nombre": "Camila",
                "apellido_paterno": "Rojas",
                "correo": "camila@correo.cl",
                "telefono": "+56912345678",
                "password": "ClaveSegura123",
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.client.session.get("nombre_viajero"), "Camila Rojas")

    def test_02_integracion_emprendedor_paso1_a_paso2(self):
        respuesta = self.client.post(
            reverse("emprendedor_registro"),
            {
                "nombre": "Juan Pérez",
                "correo": "juan@parcela.cl",
                "telefono": "+56912345678",
                "fecha_nacimiento": "1990-05-10",
                "password": "ClaveSegura123",
            },
            follow=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Juan Pérez")

    def test_03_integracion_bloqueo_y_penalizacion(self):
        bloqueos = [(date(2026, 12, 24), date(2026, 12, 26))]
        self.assertTrue(hay_bloqueo_fechas(date(2026, 12, 23), date(2026, 12, 25), bloqueos))
        penalizado, promedio = verificar_penalizacion([1, 2, 2])
        self.assertTrue(penalizado)
        self.assertEqual(promedio, 1.67)


class PruebasSeguridadPS01(TestCase):
    """3. Pruebas de seguridad automatizadas: acceso, XSS e inyección."""

    def setUp(self):
        self.client = Client()

    def test_01_bloqueo_acceso_sin_sesion(self):
        respuesta = self.client.get(reverse("reservas"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/acceso/", respuesta.url)

    def test_02_proteccion_xss_en_formulario(self):
        payload = "<script>alert('xss')</script>"
        respuesta = self.client.post(
            reverse("emprendedor_registro"),
            {
                "nombre": payload,
                "correo": "test@parcela.cl",
                "telefono": "+56912345678",
                "fecha_nacimiento": "1995-01-01",
                "password": "ClaveSegura123",
            },
            follow=True,
        )
        self.assertNotContains(respuesta, payload)
        self.assertContains(respuesta, "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;")