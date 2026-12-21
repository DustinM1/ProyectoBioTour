"""Pruebas de lo que Catalina ahora hace en su panel, sin entrar al administrador de Django (20 dic)."""
import datetime

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogos import opciones
from catalogos.models import Categoria, PlanSuscripcion, PoliticaCancelacion
from contenido.models import CampanaDescuento
from cuentas.models import Emprendedor, Usuario
from fichas.models import LugarTuristico
from gestion.models import Cupon, SancionDeLugar, SolicitudReincorporacion


class PruebasPanelSinDjango(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        cls.admin = Usuario.objects.get(correo_usuario='administradora@ejemplo.cl')
        cls.pilar = Usuario.objects.get(correo_usuario='pilar@nativo.cl')
        cls.lugar = LugarTuristico.objects.get(nombre_lugar='Complejo Turístico Nativo')

    def setUp(self):
        self.client.force_login(self.admin)

    def test_el_menu_no_lleva_a_django(self):
        self.assertNotContains(self.client.get(reverse('panel:inicio')), '/admin/')

    def test_todas_las_secciones_abren(self):
        for seccion in ['planes', 'cupones', 'comunas', 'categorias', 'tipos', 'comodidades', 'criterios', 'campanas']:
            self.assertEqual(self.client.get(reverse('panel:contenido_lista', args=[seccion])).status_code, 200, seccion)
        for nombre in ['panel:lugares', 'panel:politicas', 'panel:politica_nueva', 'panel:videos']:
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)
        self.assertEqual(self.client.get(reverse('panel:detalle_lugar', args=[self.lugar.pk])).status_code, 200)

    def test_los_planes_no_se_agregan_pero_se_editan(self):
        self.assertEqual(self.client.get(reverse('panel:contenido_crear', args=['planes'])).status_code, 404)
        plan = PlanSuscripcion.objects.get(codigo_plan='digital')
        self.client.post(reverse('panel:contenido_editar', args=['planes', plan.pk]), {
            'nombre_comercial_plan': plan.nombre_comercial_plan, 'descripcion_plan': plan.descripcion_plan,
            'precio_mensual_pesos': 25990, 'beneficios_plan': plan.beneficios_plan, 'videos_mensuales_incluidos': 0,
            'orden_en_formulario': 1, 'disponible_al_postular': 'on',
        })
        plan.refresh_from_db()
        self.assertEqual(plan.precio_mensual_pesos, 25990)

    def test_desactivar_una_categoria(self):
        categoria = Categoria.objects.get(nombre_categoria='Nieve')
        self.client.post(reverse('panel:contenido_editar', args=['categorias', categoria.pk]), {'nombre_categoria': 'Nieve'})
        categoria.refresh_from_db()
        self.assertFalse(categoria.categoria_activa)

    def test_crear_cupon(self):
        self.client.post(reverse('panel:contenido_crear', args=['cupones']), {
            'codigo_cupon': 'verano27', 'tipo_descuento': 'porcentaje', 'valor_descuento': 10,
            # Equipo B: ya no existe "todas las cabañas de BioTour"; un cupón es de una pyme, que lo acepta en su panel
            'alcance_cupon': 'todas_las_cabanas_de_un_emprendedor', 'emprendedor': Emprendedor.objects.filter(estado_postulacion='aprobada').first().pk,
            'fecha_hora_inicio_cupon': '2026-12-01T00:00', 'cupon_activo': 'on',
        })
        cupon = Cupon.objects.get(codigo_cupon='VERANO27')
        self.assertEqual(cupon.administradora, self.admin)

    def test_cupon_porcentaje_mayor_que_100(self):
        r = self.client.post(reverse('panel:contenido_crear', args=['cupones']), {
            'codigo_cupon': 'MAL', 'tipo_descuento': 'porcentaje', 'valor_descuento': 150,
            'alcance_cupon': 'todas_las_cabanas_de_biotour', 'fecha_hora_inicio_cupon': '2026-12-01T00:00',
        })
        self.assertContains(r, 'Un porcentaje no puede ser mayor que 100')

    def test_lugares_en_una_campana_aparecen_en_ofertas(self):
        ahora = timezone.localtime()
        self.client.post(reverse('panel:contenido_crear', args=['campanas']), {
            'nombre_campana': 'Verano en el Biobío', 'tipo_descuento': 'porcentaje', 'valor_descuento': 15,
            'fecha_hora_inicio_campana': (ahora - datetime.timedelta(days=1)).strftime('%Y-%m-%dT%H:%M'),
            'fecha_hora_fin_campana': (ahora + datetime.timedelta(days=30)).strftime('%Y-%m-%dT%H:%M'),
            'campana_activa': 'on', 'lugares': [self.lugar.pk],
        })
        campana = CampanaDescuento.objects.get(nombre_campana='Verano en el Biobío')
        self.assertTrue(campana.lugares_en_campana.filter(lugar=self.lugar).exists())
        # Equipo B: marcarlo en el panel es una invitación; el lugar aparece cuando la pyme acepta (el descuento lo asume ella)
        self.assertNotContains(self.client.get(reverse('portal:ofertas')), self.lugar.nombre_lugar)
        campana.lugares_en_campana.filter(lugar=self.lugar).update(estado_participacion='aceptada')
        respuesta = self.client.get(reverse('portal:ofertas'))
        self.assertContains(respuesta, 'Verano en el Biobío')
        self.assertContains(respuesta, self.lugar.nombre_lugar)

    def test_verificado_en_persona(self):
        self.lugar.verificado_en_visita = False
        self.lugar.save()
        self.client.post(reverse('panel:verificar_lugar', args=[self.lugar.pk]))
        self.lugar.refresh_from_db()
        self.assertTrue(self.lugar.verificado_en_visita)

    def test_sancion_solicitud_y_vuelta(self):
        self.client.post(reverse('panel:sancionar', args=[self.lugar.pk]), {'tipo_sancion': 'penalizacion', 'motivo': 'Reclamos repetidos'})
        self.lugar.refresh_from_db()
        self.assertEqual(self.lugar.estado_lugar, opciones.EstadoLugar.BAJADO_POR_PENALIZACION)
        self.assertNotContains(self.client.get(reverse('portal:buscar')), self.lugar.nombre_lugar)
        # La pyme pide volver antes de 30 días: solo se puede si marca que fue un error
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:pedir_volver', args=[self.lugar.pk]), {'antecedentes': 'Cambiamos la atención'})
        self.assertFalse(SolicitudReincorporacion.objects.exists())
        self.client.post(reverse('fichas:pedir_volver', args=[self.lugar.pk]), {'antecedentes': 'Fue otro lugar', 'es_error': 'on'})
        solicitud = SolicitudReincorporacion.objects.get()
        # Catalina aprueba
        self.client.force_login(self.admin)
        self.client.post(reverse('panel:responder_solicitud', args=[solicitud.pk]), {'accion': 'aprobar', 'motivo': 'Revisado'})
        self.lugar.refresh_from_db()
        solicitud.refresh_from_db()
        self.assertEqual(self.lugar.estado_lugar, opciones.EstadoLugar.PUBLICADO)
        self.assertEqual(solicitud.fecha_fin_seguimiento, timezone.localdate() + datetime.timedelta(days=90))
        self.assertIsNotNone(SancionDeLugar.objects.get().fecha_hora_fin_sancion)

    def test_politica_nueva_con_tramos(self):
        self.client.post(reverse('panel:politica_nueva'), {
            'nombre_politica': 'Moderada 2027', 'detalle_reembolso': 'Prueba', 'politica_activa': 'on',
            'tramo-TOTAL_FORMS': '3', 'tramo-INITIAL_FORMS': '0', 'tramo-MIN_NUM_FORMS': '0', 'tramo-MAX_NUM_FORMS': '6',
            'tramo-0-dias': '7', 'tramo-0-porcentaje': '100', 'tramo-1-dias': '2', 'tramo-1-porcentaje': '50',
            'tramo-2-dias': '0', 'tramo-2-porcentaje': '0',
        })
        politica = PoliticaCancelacion.objects.get(nombre_politica='Moderada 2027')
        self.assertEqual(list(politica.tramos.values_list('horas_minimas_anticipacion', flat=True)), [168, 48, 0])

    def test_politica_usada_no_cambia_sus_tramos(self):
        politica = self.lugar.politica_cancelacion  # la usan las reservas de la demostración
        antes = list(politica.tramos.values_list('horas_minimas_anticipacion', 'porcentaje_devolucion'))
        self.client.post(reverse('panel:politica_editar', args=[politica.pk]), {
            'nombre_politica': 'Otra', 'tramo-TOTAL_FORMS': '1', 'tramo-INITIAL_FORMS': '0',
            'tramo-0-dias': '0', 'tramo-0-porcentaje': '100',
        })
        politica.refresh_from_db()
        self.assertEqual(list(politica.tramos.values_list('horas_minimas_anticipacion', 'porcentaje_devolucion')), antes)
        self.assertNotEqual(politica.nombre_politica, 'Otra')
