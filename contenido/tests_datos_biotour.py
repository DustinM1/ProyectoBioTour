from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Usuario


class PruebasDatosBioTour(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        cls.admin = Usuario.objects.get(correo_usuario='administradora@ejemplo.cl')
        cls.viajero = Usuario.objects.get(correo_usuario='viajero@ejemplo.cl')

    def test_datos_de_ejemplo_traen_instagram_y_facebook(self):
        # Pedido del 22-12: el pie muestra redes de ejemplo que Catalina reemplaza en el panel.
        respuesta = self.client.get(reverse('portal:inicio'))
        self.assertContains(respuesta, 'Síguenos')
        self.assertContains(respuesta, 'BioTour en Instagram')
        self.assertContains(respuesta, 'BioTour en Facebook')

    def test_vacio_no_muestra_nada_inventado(self):
        from contenido.models import DatosBioTour
        DatosBioTour.objects.update(instagram_biotour='', facebook_biotour='')
        respuesta = self.client.get(reverse('portal:inicio'))
        self.assertNotContains(respuesta, 'Síguenos')
        self.assertNotContains(respuesta, 'wa.me/')

    def test_la_administradora_los_escribe_y_se_ven_en_el_pie(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('panel:datos_biotour'), {
            'telefono_biotour': '+56 9 1111 2222', 'whatsapp_biotour': '56911112222', 'correo_biotour': 'hola@ejemplo.cl',
            'instagram_biotour': 'https://www.instagram.com/ejemplo',
        }, follow=True)
        self.assertContains(respuesta, 'Ya se ve en el pie')
        pie = self.client.get(reverse('portal:inicio'))
        self.assertContains(pie, 'href="tel:+56911112222"')
        self.assertContains(pie, 'https://wa.me/56911112222')
        self.assertContains(pie, 'mailto:hola@ejemplo.cl')
        self.assertContains(pie, 'href="https://www.instagram.com/ejemplo"')
        self.assertContains(pie, 'Síguenos')
        self.assertNotContains(pie, '>Facebook<')

    def test_whatsapp_solo_numeros(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('panel:datos_biotour'), {'whatsapp_biotour': '+56 9 1111'})
        self.assertContains(respuesta, 'Escribe solo números')

    def test_solo_la_administradora(self):
        self.client.force_login(self.viajero)
        self.assertEqual(self.client.get(reverse('panel:datos_biotour')).status_code, 403)
