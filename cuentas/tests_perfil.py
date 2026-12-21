"""Pruebas de Mi perfil, avisos, verificar el correo, olvidé mi contraseña y cerrar la cuenta (Integrante 1)."""
from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from catalogos import opciones

from .avisos import crear_aviso
from .models import Usuario
from .verificacion import generador_verificacion


class PruebasPerfil(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_demo', verbosity=0)
        cls.camila = Usuario.objects.get(correo_usuario='camila@correo.cl')

    def setUp(self):
        self.client.force_login(self.camila)

    def test_editar_mis_datos(self):
        self.client.post(reverse('cuentas:mi_perfil'), {
            'nombre_viajero': 'Camila', 'apellido_paterno_viajero': 'Rojas', 'apellido_materno_viajero': 'Soto',
            'telefono_viajero': '+56911112222',
        })
        self.camila.viajero.refresh_from_db()
        self.assertEqual(self.camila.viajero.apellido_paterno_viajero, 'Rojas')

    def test_avisos_se_marcan_leidos(self):
        crear_aviso(self.camila, 'prueba', 'Un aviso de prueba')
        self.assertContains(self.client.get(reverse('portal:inicio')), 'avisos sin leer')
        self.assertContains(self.client.get(reverse('cuentas:mis_avisos')), 'Un aviso de prueba')
        self.assertFalse(self.camila.avisos.filter(aviso_leido=False).exists())

    def test_verificar_correo(self):
        self.camila.correo_verificado = False
        self.camila.save()
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode
        uid = urlsafe_base64_encode(force_bytes(self.camila.pk))
        token = generador_verificacion.make_token(self.camila)
        self.client.get(reverse('cuentas:verificar_correo', args=[uid, token]))
        self.camila.refresh_from_db()
        self.assertTrue(self.camila.correo_verificado)

    def test_olvide_mi_contrasena_envia_correo(self):
        self.client.logout()
        self.client.post(reverse('cuentas:olvide_contrasena'), {'email': 'camila@correo.cl'})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/cuentas/crear-contrasena/', mail.outbox[0].body)

    def test_cerrar_cuenta(self):
        self.client.post(reverse('cuentas:cerrar_cuenta'), {'confirmo': 'on'})
        self.camila.refresh_from_db()
        self.assertEqual(self.camila.estado_cuenta, opciones.EstadoCuenta.CERRADA_POR_USUARIO)
        self.assertFalse(self.client.login(username='camila@correo.cl', password='BioTour.Demo2026'))
