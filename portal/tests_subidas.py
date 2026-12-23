import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from catalogos import opciones
from cuentas.models import Usuario, Viajero
from fichas.models import LugarTuristico
from gestion.models import ArchivoSolicitudReincorporacion, SancionDeLugar
from reservas.models import Evaluacion


class PruebasSubidas(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)

    def test_pyme_sancionada_adjunta_un_archivo_y_la_administradora_lo_ve(self):
        admin = Usuario.objects.get(correo_usuario='administradora@ejemplo.cl')
        lugar = LugarTuristico.objects.get(nombre_lugar__contains='Huicalafquén')
        self.client.force_login(admin)
        self.client.post(reverse('panel:sancionar', args=[lugar.pk]), {'tipo_sancion': 'penalizacion', 'motivo': 'Prueba'})
        self.assertTrue(SancionDeLugar.objects.filter(lugar=lugar).exists())
        self.client.force_login(lugar.emprendedor.usuario)
        archivo = SimpleUploadedFile('mejoras.pdf', b'%PDF-1.4 prueba', content_type='application/pdf')
        self.client.post(reverse('fichas:pedir_volver', args=[lugar.pk]),
                         {'antecedentes': 'Arreglamos el acceso', 'es_error': 'on', 'archivo': archivo})
        adjunto = ArchivoSolicitudReincorporacion.objects.get()
        self.assertTrue(adjunto.archivo_adjunto.name.endswith('.pdf'))
        enlace = reverse('fichas:archivo_reincorporacion', args=[adjunto.pk])
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse('panel:detalle_lugar', args=[lugar.pk])), enlace)
        respuesta = self.client.get(enlace)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta['Content-Type'], 'application/pdf')
        self.client.logout()
        self.assertNotEqual(self.client.get(enlace).status_code, 200)
        otra_pyme = Usuario.objects.filter(rol_usuario='emprendedor').exclude(pk=lugar.emprendedor.usuario_id).first()
        self.client.force_login(otra_pyme)
        self.assertEqual(self.client.get(enlace).status_code, 404)


class PruebasMuchosDatos(TestCase):
    def test_carga_y_cumple_las_reglas(self):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        call_command('cargar_muchos_datos', stdout=io.StringIO())
        self.assertGreaterEqual(Viajero.objects.count(), 80)
        self.assertGreaterEqual(LugarTuristico.objects.count(), 30)
        self.assertTrue(Usuario.objects.filter(correo_usuario__endswith='@ejemplo.cl').count() > 100)
        self.assertTrue(Evaluacion.objects.filter(estado_evaluacion=opciones.EstadoEvaluacion.POR_REVISAR).exists())
        self.assertTrue(LugarTuristico.objects.filter(estado_lugar=opciones.EstadoLugar.SUSPENDIDO_POR_CALIFICACION).exists())
        salida = io.StringIO()
        call_command('revisar_datos', stdout=salida)
        self.assertIn('Sin problemas', salida.getvalue())
        antes = Viajero.objects.count()
        call_command('cargar_muchos_datos', stdout=io.StringIO())
        self.assertEqual(Viajero.objects.count(), antes)
