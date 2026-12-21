from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Emprendedor, Usuario
from catalogos.models import Categoria, TramoPoliticaCancelacion


class PruebasPaginas(TestCase):
    def test_inicio_responde(self):
        respuesta = self.client.get(reverse("portal:inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Descubre el Biobío")

    def test_pagina_de_inicio_de_sesion_responde(self):
        respuesta = self.client.get(reverse("cuentas:ingresar"))
        self.assertEqual(respuesta.status_code, 200)

    def test_se_inicia_sesion_con_el_correo(self):
        Usuario.objects.create_user("ana@ejemplo.cl", "Clave.segura1")
        respuesta = self.client.post(
            reverse("cuentas:ingresar"), {"username": "ANA@ejemplo.cl", "password": "Clave.segura1"}
        )
        # UNIÓN: después de ingresar, cada rol va a su pantalla (vista del equipo B)
        self.assertRedirects(respuesta, reverse("cuentas:despues_de_ingresar"), fetch_redirect_response=False)


class PruebasDatosDeEjemplo(TestCase):
    def test_el_comando_carga_datos_y_no_duplica_si_se_corre_dos_veces(self):
        call_command("cargar_datos_ejemplo", stdout=StringIO())
        call_command("cargar_datos_ejemplo", stdout=StringIO())
        self.assertEqual(Categoria.objects.filter(categoria_activa=True).count(), 6)  # Las 6 de datos_iniciales
        self.assertEqual(Emprendedor.objects.count(), 3)
        self.assertEqual(TramoPoliticaCancelacion.objects.count(), 8)
        self.assertTrue(
            Usuario.objects.get(correo_usuario="administradora@ejemplo.cl").es_administradora
        )
