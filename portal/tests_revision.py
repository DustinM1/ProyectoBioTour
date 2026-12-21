"""Pruebas de lo corregido en la revisión completa de la página (20 dic)."""
import datetime

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogos import opciones
from contenido.models import CampanaDescuento
from cuentas.models import Usuario
from fichas.models import FechaBloqueada, LugarTuristico, UnidadReservable
from gestion.models import LugarEnCampana, SancionDeLugar
from reservas import reglas
from reservas.models import Reserva


class PruebasRevision(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        cls.robles = UnidadReservable.objects.get(nombre_unidad__startswith='Cabaña Los Robles')
        cls.nativo = cls.robles.lugar
        cls.rosa = LugarTuristico.objects.get(nombre_lugar__startswith='Quesos')
        cls.admin = Usuario.objects.get(correo_usuario='administradora@ejemplo.cl')
        cls.dia = timezone.localdate() + datetime.timedelta(days=60)

    def test_buscar_usa_las_fechas(self):
        url = reverse('portal:buscar') + f'?llegada={self.dia}&salida={self.dia + datetime.timedelta(days=2)}&personas=2'
        self.assertContains(self.client.get(url), self.nativo.nombre_lugar)
        # Si todas sus cabañas están cerradas esos días, ya no aparece
        for unidad in self.nativo.unidades.all():
            FechaBloqueada.objects.create(unidad_reservable=unidad, fecha_inicio_bloqueo=self.dia,
                                          fecha_fin_bloqueo=self.dia + datetime.timedelta(days=5), motivo_bloqueo='x')
        for actividad in self.nativo.actividades.all():
            FechaBloqueada.objects.create(servicio_recreativo=actividad, fecha_inicio_bloqueo=self.dia,
                                          fecha_fin_bloqueo=self.dia + datetime.timedelta(days=5), motivo_bloqueo='x')
        self.assertNotContains(self.client.get(url), self.nativo.nombre_lugar)

    def test_buscar_por_personas(self):
        respuesta = self.client.get(reverse('portal:buscar') + '?personas=40')
        self.assertNotContains(respuesta, self.nativo.nombre_lugar)

    def test_titulo_sin_comuna_no_inventa_una(self):
        self.assertContains(self.client.get(reverse('portal:buscar')), 'en toda la provincia')

    def test_solo_publicidad_nunca_dice_nuevo(self):
        """Regla 17."""
        self.assertFalse(self.rosa.reservas_habilitadas)
        respuesta = self.client.get(reverse('portal:ficha_lugar', args=[self.rosa.pk]))
        self.assertNotContains(respuesta, 'Nuevo en BioTour')

    def test_la_busqueda_lleva_las_fechas_a_la_reserva(self):
        self.client.force_login(Usuario.objects.get(correo_usuario='camila@correo.cl'))
        respuesta = self.client.get(reverse('reservas:nueva_unidad', args=[self.robles.pk]) + f'?llegada={self.dia}&personas=3')
        self.assertEqual(respuesta.context['form'].initial['llegada'], str(self.dia))
        self.assertEqual(respuesta.context['form'].initial['adultos'], 3)

    def test_descuento_de_la_campana_se_aplica(self):
        ahora = timezone.now()
        campana = CampanaDescuento.objects.create(
            nombre_campana='Prueba', tipo_descuento='porcentaje', valor_descuento=20, administradora=self.admin,
            fecha_hora_inicio_campana=ahora - datetime.timedelta(days=1), fecha_hora_fin_campana=ahora + datetime.timedelta(days=90),
        )
        LugarEnCampana.objects.create(campana_descuento=campana, lugar=self.nativo)
        calculo = reglas.calcular_total(self.robles, 2, 2, [], None, CampanaDescuento.vigente_para(self.nativo))
        self.assertEqual(calculo['descuento'], self.robles.precio_base_pesos * 2 * 20 // 100)
        self.assertEqual(calculo['campana'], campana)
        self.assertContains(self.client.get(reverse('portal:inicio')), '−20 %')

    def test_no_se_cierran_fechas_con_reservas(self):
        reserva = Reserva.objects.filter(unidad_reservable__isnull=False, estado_reserva__in=reglas.ESTADOS_QUE_OCUPAN).first()
        pyme = reserva.lugar.emprendedor.usuario
        self.client.force_login(pyme)
        respuesta = self.client.post(reverse('fichas:bloqueos'), {
            'que': f'u{reserva.unidad_reservable_id}', 'fecha_inicio_bloqueo': reserva.fecha_llegada.isoformat(),
            'fecha_fin_bloqueo': reserva.fecha_llegada.isoformat(), 'motivo_bloqueo': 'x',
        })
        self.assertContains(respuesta, 'ya tienen reservas')

    def test_sancion_con_fin_termina_sola(self):
        from config.tareas import correr_tareas
        ahora = timezone.now()
        SancionDeLugar.objects.create(lugar=self.nativo, tipo_sancion='penalizacion', motivo_sancion='x', administradora=self.admin,
                                      fecha_hora_inicio_sancion=ahora - datetime.timedelta(days=3),
                                      fecha_hora_fin_sancion=ahora - datetime.timedelta(minutes=1))
        self.nativo.estado_lugar = opciones.EstadoLugar.BAJADO_POR_PENALIZACION
        self.nativo.save()
        correr_tareas()
        self.nativo.refresh_from_db()
        self.assertEqual(self.nativo.estado_lugar, opciones.EstadoLugar.PUBLICADO)

    def test_revisar_datos_sin_problemas(self):
        from io import StringIO
        salida = StringIO()
        call_command('revisar_datos', stdout=salida)
        self.assertIn('Sin problemas', salida.getvalue())
