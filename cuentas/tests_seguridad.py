"""
Pruebas de seguridad de BioTour (plan de pruebas del informe de la Unidad 3, casos SEG-01 a SEG-16).
Revisan que las protecciones más comunes (OWASP Top 10) funcionen en el proyecto unido de los equipos A y B:
CSRF, control de acceso por rol y por dueño, inyección SQL, XSS, contraseñas, archivos, encabezados HTTP,
bloqueo por intentos fallidos y enlaces de verificación.
Adaptadas del proyecto del equipo B a las rutas de esta versión. Se corren con: python manage.py test
"""
from unittest import mock

from django.contrib.auth.hashers import identify_hasher
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from cuentas.models import Usuario
from cuentas.verificacion import generador_verificacion
from fichas.models import LugarFavorito, LugarTuristico
from reservas.models import Reserva

CLAVE = 'BioTour.Demo2026'


class SeguridadTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        cls.nativo = LugarTuristico.objects.get(nombre_lugar__startswith='Complejo Turístico Nativo')
        cls.reserva_de_nativo = Reserva.objects.filter(lugar=cls.nativo).first()
        cls.viajero_de_la_reserva = cls.reserva_de_nativo.viajero.usuario
        cls.otro_viajero = Usuario.objects.filter(rol_usuario='viajero').exclude(pk=cls.viajero_de_la_reserva.pk) \
            .filter(correo_usuario__in=['camila@correo.cl', 'diego@correo.cl']).first()

    def setUp(self):
        cache.clear()

    def entrar(self, correo):
        self.assertTrue(self.client.login(username=correo, password=CLAVE))

    # SEG-01 · CSRF: un formulario enviado sin el token de seguridad se rechaza
    def test_seg01_formulario_sin_token_csrf_se_rechaza(self):
        cliente = Client(enforce_csrf_checks=True)
        respuesta = cliente.post(reverse('cuentas:ingresar'), {'username': 'camila@correo.cl', 'password': CLAVE})
        self.assertEqual(respuesta.status_code, 403)

    # SEG-02 · Autenticación: las páginas privadas piden iniciar sesión
    def test_seg02_paginas_privadas_piden_iniciar_sesion(self):
        for nombre in ('reservas:mis_reservas', 'reservas:mis_favoritos', 'fichas:panel', 'fichas:reservas_recibidas',
                       'fichas:calendario', 'cuentas:mi_perfil', 'cuentas:mis_avisos'):
            respuesta = self.client.get(reverse(nombre))
            self.assertEqual(respuesta.status_code, 302, nombre)
            self.assertIn(reverse('cuentas:ingresar'), respuesta['Location'], nombre)

    # SEG-03 · Autorización por rol: un viajero no entra al panel del emprendedor, ni al revés, ni al de la administradora
    def test_seg03_cada_rol_solo_entra_a_lo_suyo(self):
        self.entrar('camila@correo.cl')
        self.assertRedirects(self.client.get(reverse('fichas:panel')), reverse('portal:inicio'), fetch_redirect_response=False)
        self.assertRedirects(self.client.get(reverse('fichas:reservas_recibidas')), reverse('portal:inicio'), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('panel:inicio')).status_code, 403)
        self.client.logout()
        self.entrar('pilar@nativo.cl')
        self.assertRedirects(self.client.get(reverse('reservas:mis_reservas')), reverse('portal:inicio'), fetch_redirect_response=False)

    # SEG-04 · Acceso a datos ajenos (IDOR): no se ven reservas ni lugares de otra persona cambiando la URL
    def test_seg04_no_se_ven_datos_de_otra_persona_cambiando_la_url(self):
        codigo = self.reserva_de_nativo.codigo_reserva
        self.client.force_login(self.otro_viajero)
        self.assertEqual(self.client.get(reverse('reservas:detalle', args=[codigo])).status_code, 404)
        self.client.logout()
        self.entrar('claudia@huicalafquen.cl')   # emprendedora de otro lugar
        self.assertEqual(self.client.get(reverse('reservas:detalle', args=[codigo])).status_code, 404)
        self.assertEqual(self.client.get(reverse('fichas:lugar_editar', args=[self.nativo.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('fichas:aceptar_reserva', args=[codigo])).status_code, 404)
        self.reserva_de_nativo.refresh_from_db()

    # SEG-05 · Inyección SQL: el texto del buscador se trata como texto, no como SQL
    def test_seg05_inyeccion_sql_en_el_buscador_no_tiene_efecto(self):
        total_antes = Usuario.objects.count()
        for ataque in ("' OR '1'='1", "'; DROP TABLE usuarios; --", '" OR 1=1 --'):
            respuesta = self.client.get(reverse('portal:buscar'), {'que': ataque, 'comuna': '1 OR 1=1'})
            self.assertEqual(respuesta.status_code, 200)
            self.assertEqual(len(respuesta.context['lugares']), 0)
        self.assertEqual(Usuario.objects.count(), total_antes)

    # SEG-06 · XSS: lo que escribe una persona se muestra como texto y no se ejecuta
    def test_seg06_xss_el_codigo_escrito_por_usuarios_se_escapa(self):
        self.entrar('camila@correo.cl')
        ataque = '<script>alert("xss")</script>'
        self.client.post(reverse('cuentas:mi_perfil'), {
            'nombre_viajero': ataque, 'apellido_paterno_viajero': 'Rojas', 'apellido_materno_viajero': 'Soto', 'telefono_viajero': '',
        })
        respuesta = self.client.get(reverse('cuentas:mi_perfil'))
        self.assertNotContains(respuesta, ataque)
        self.assertContains(respuesta, '&lt;script&gt;')

    # SEG-07 · Contraseñas: se guardan cifradas con PBKDF2 (nunca en texto plano)
    def test_seg07_contrasenas_cifradas_con_pbkdf2(self):
        usuario = Usuario.objects.get(correo_usuario='camila@correo.cl')
        self.assertNotIn(CLAVE, usuario.password)
        self.assertEqual(identify_hasher(usuario.password).algorithm, 'pbkdf2_sha256')

    # SEG-08 · Contraseñas débiles: se rechazan al crear la cuenta
    def test_seg08_contrasena_debil_se_rechaza(self):
        datos = {
            'nombre_viajero': 'Ana', 'apellido_paterno_viajero': 'Pérez', 'apellido_materno_viajero': 'Soto',
            'correo_usuario': 'ana@correo.cl', 'telefono_viajero': '', 'acepta_terminos': 'on',
        }
        for debil in ('12345678', 'password', 'abc'):
            respuesta = self.client.post(reverse('cuentas:registro_viajero'), {**datos, 'password1': debil, 'password2': debil})
            self.assertEqual(respuesta.status_code, 200, debil)
            self.assertTrue(respuesta.context['form'].errors, debil)
        self.assertFalse(Usuario.objects.filter(correo_usuario='ana@correo.cl').exists())

    # SEG-09 · Ingreso: con la contraseña equivocada no entra y el mensaje no dice cuál dato falló
    def test_seg09_ingreso_fallido_no_revela_que_dato_esta_mal(self):
        respuesta = self.client.post(reverse('cuentas:ingresar'), {'username': 'camila@correo.cl', 'password': 'otra-clave'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'El correo o la contraseña no son correctos')
        self.assertNotIn('_auth_user_id', self.client.session)

    # SEG-10 · Salir: cerrar sesión solo funciona con POST (un enlace o imagen maliciosa no puede cerrarla)
    def test_seg10_cerrar_sesion_solo_con_post(self):
        self.entrar('camila@correo.cl')
        self.assertEqual(self.client.get(reverse('cuentas:salir')).status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)
        self.client.post(reverse('cuentas:salir'))
        self.assertNotIn('_auth_user_id', self.client.session)

    # SEG-11 · Archivos: un archivo que no es imagen, aunque se llame .jpg, se rechaza
    def test_seg11_archivo_disfrazado_de_imagen_se_rechaza(self):
        self.entrar('pilar@nativo.cl')
        fotos_antes = self.nativo.fotos.count()
        falso = SimpleUploadedFile('foto.jpg', b'<?php system($_GET["c"]); ?>', content_type='image/jpeg')
        respuesta = self.client.post(reverse('fichas:fotos', args=[self.nativo.pk]), {'archivo_foto': falso})
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('archivo_foto', respuesta.context['form'].errors)
        self.assertEqual(self.nativo.fotos.count(), fotos_antes)

    # SEG-12 · Encabezados HTTP de seguridad en todas las respuestas
    def test_seg12_encabezados_de_seguridad(self):
        respuesta = self.client.get(reverse('portal:inicio'))
        self.assertIn(respuesta['X-Frame-Options'], ('DENY', 'SAMEORIGIN'))   # clickjacking
        self.assertEqual(respuesta['X-Content-Type-Options'], 'nosniff')      # tipo de archivo
        self.assertEqual(respuesta['Referrer-Policy'], 'same-origin')
        self.assertEqual(respuesta['Cross-Origin-Opener-Policy'], 'same-origin')

    # SEG-13 · Fuerza bruta: 5 intentos fallidos con el mismo correo bloquean el ingreso por 15 minutos,
    # y mientras dura el bloqueo ni siquiera se revisa la contraseña (no gasta la base ni el cifrado)
    def test_seg13_bloqueo_por_intentos_fallidos(self):
        url = reverse('cuentas:ingresar')
        for _ in range(5):
            self.client.post(url, {'username': 'camila@correo.cl', 'password': 'otra-clave'})
        with mock.patch('django.contrib.auth.forms.authenticate') as autenticar:
            respuesta = self.client.post(url, {'username': 'camila@correo.cl', 'password': CLAVE})
        self.assertEqual(autenticar.call_count, 0)
        self.assertContains(respuesta, 'Demasiados intentos fallidos')
        self.assertContains(respuesta, 'value="camila@correo.cl"')   # el correo escrito se mantiene
        self.assertNotIn('_auth_user_id', self.client.session)
        # El bloqueo es por correo: otra cuenta sigue pudiendo entrar
        self.assertEqual(self.client.post(url, {'username': 'diego@correo.cl', 'password': CLAVE}).status_code, 302)

    # SEG-14 · El enlace para verificar el correo no sirve para crear una contraseña y vale una sola vez
    def test_seg14_enlace_de_verificacion_no_sirve_para_otra_cosa(self):
        usuario = Usuario.objects.create_user('nuevo@correo.cl', 'ClaveSegura.2027', 'viajero')
        uid = urlsafe_base64_encode(force_bytes(usuario.pk))
        token = generador_verificacion.make_token(usuario)
        respuesta = self.client.get(reverse('cuentas:crear_contrasena', args=[uid, token]), follow=True)
        self.assertFalse(respuesta.context.get('validlink', False))   # no abre el formulario de contraseña
        self.client.get(reverse('cuentas:verificar_correo', args=[uid, token]))
        usuario.refresh_from_db()
        self.assertTrue(usuario.correo_verificado)
        self.assertFalse(generador_verificacion.check_token(usuario, token))   # ya no sirve

    # SEG-15 · Favoritos: solo con POST y token CSRF, y solo para viajeros
    def test_seg15_favoritos_solo_post_con_csrf_y_para_viajeros(self):
        url = reverse('reservas:favorito', args=[self.nativo.pk])
        self.entrar('camila@correo.cl')
        self.assertEqual(self.client.get(url).status_code, 405)
        cliente = Client(enforce_csrf_checks=True)
        cliente.login(username='camila@correo.cl', password=CLAVE)
        self.assertEqual(cliente.post(url).status_code, 403)
        self.client.logout()
        self.entrar('pilar@nativo.cl')
        antes = LugarFavorito.objects.count()
        self.client.post(url)
        self.assertEqual(LugarFavorito.objects.count(), antes)

    # SEG-16 · El panel de la administradora solo lo ve la administradora
    def test_seg16_panel_de_la_administradora_solo_para_ella(self):
        self.assertIn(reverse('cuentas:ingresar'), self.client.get(reverse('panel:inicio'))['Location'])
        self.entrar('pilar@nativo.cl')
        self.assertEqual(self.client.get(reverse('panel:inicio')).status_code, 403)
        self.client.logout()
        self.entrar('admin@biotour.cl')
        self.assertEqual(self.client.get(reverse('panel:inicio')).status_code, 200)
