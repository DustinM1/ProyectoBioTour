from django.test import TestCase
from django.urls import reverse

from catalogos import opciones

from .models import Usuario


class UsuarioTests(TestCase):
    def test_correo_en_minusculas_y_contrasena_cifrada(self):
        usuario = Usuario.objects.create_user('Ana@Correo.CL', 'unaClaveLarga123')
        self.assertEqual(usuario.correo_usuario, 'ana@correo.cl')
        self.assertNotEqual(usuario.password, 'unaClaveLarga123')
        self.assertTrue(usuario.check_password('unaClaveLarga123'))

    def test_emprendedor_recien_aprobado_sin_contrasena(self):
        usuario = Usuario.objects.create_user('pyme@correo.cl', None, opciones.RolUsuario.EMPRENDEDOR)
        self.assertFalse(usuario.has_usable_password())

    def test_cuenta_suspendida_no_ingresa(self):
        usuario = Usuario.objects.create_user('sus@correo.cl', 'unaClaveLarga123')
        usuario.estado_cuenta = opciones.EstadoCuenta.SUSPENDIDA
        usuario.save()
        self.assertFalse(self.client.login(username='sus@correo.cl', password='unaClaveLarga123'))

    def test_solo_la_administradora_entra_a_gestion(self):
        viajero = Usuario.objects.create_user('v@correo.cl', 'unaClaveLarga123')
        admin = Usuario.objects.create_superuser('a@biotour.cl', 'unaClaveLarga123')
        self.assertFalse(viajero.is_staff)
        self.assertTrue(admin.is_staff)


class RegistroViajeroTests(TestCase):
    datos = {
        'nombre_viajero': 'Camila', 'apellido_paterno_viajero': 'Rojas', 'apellido_materno_viajero': 'Soto',
        'correo_usuario': 'camila@correo.cl', 'telefono_viajero': '', 'password1': 'paseo por el rio 2027',
        'password2': 'paseo por el rio 2027', 'acepta_terminos': 'on',
    }

    def test_registro_crea_usuario_y_viajero_e_inicia_sesion(self):
        respuesta = self.client.post(reverse('cuentas:registro_viajero'), self.datos)
        self.assertRedirects(respuesta, reverse('portal:inicio'))
        usuario = Usuario.objects.get(correo_usuario='camila@correo.cl')
        self.assertEqual(usuario.rol_usuario, opciones.RolUsuario.VIAJERO)
        self.assertEqual(usuario.viajero.nombre_viajero, 'Camila')
        self.assertEqual(int(self.client.session['_auth_user_id']), usuario.pk)

    def test_contrasenas_distintas(self):
        datos = dict(self.datos, password2='otra cosa distinta 99')
        respuesta = self.client.post(reverse('cuentas:registro_viajero'), datos)
        self.assertContains(respuesta, 'no son iguales')
        self.assertFalse(Usuario.objects.exists())

    def test_ingresar_lleva_al_viajero_a_mis_reservas(self):
        self.client.post(reverse('cuentas:registro_viajero'), self.datos)
        self.client.post(reverse('cuentas:salir'))
        respuesta = self.client.post(reverse('cuentas:ingresar'), {'username': 'camila@correo.cl', 'password': 'paseo por el rio 2027'}, follow=True)
        self.assertEqual(respuesta.request['PATH_INFO'], reverse('reservas:mis_reservas'))
