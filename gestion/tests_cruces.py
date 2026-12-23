import datetime

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from contenido.models import CampanaDescuento
from cuentas.models import Usuario
from fichas.models import LugarTuristico, UnidadReservable
from gestion.models import Cupon, LugarEnCampana
from reservas import reglas


def _fecha(dias):
    return (timezone.localtime() + datetime.timedelta(days=dias)).strftime('%Y-%m-%dT%H:%M')


class PruebasCruces(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        cls.admin = Usuario.objects.get(correo_usuario='administradora@ejemplo.cl')
        cls.robles = UnidadReservable.objects.get(nombre_unidad__startswith='Cabaña Los Robles')
        cls.nativo = cls.robles.lugar
        cls.huica = LugarTuristico.objects.get(nombre_lugar__contains='Huicalafquén')

    def setUp(self):
        self.client.force_login(self.admin)
        ahora = timezone.now()
        self.campana = CampanaDescuento.objects.create(
            nombre_campana='Verano', tipo_descuento='porcentaje', valor_descuento=15, administradora=self.admin,
            fecha_hora_inicio_campana=ahora, fecha_hora_fin_campana=ahora + datetime.timedelta(days=60),
        )
        LugarEnCampana.objects.create(campana_descuento=self.campana, lugar=self.nativo)

    def _cupon(self, **extra):
        datos = {'codigo_cupon': 'VERANO27', 'tipo_descuento': 'porcentaje', 'valor_descuento': '10',
                 'alcance_cupon': 'todas_las_cabanas_de_un_emprendedor', 'emprendedor': str(self.nativo.emprendedor_id),
                 'fecha_hora_inicio_cupon': _fecha(0), 'cupon_activo': 'on'}
        datos.update(extra)
        return self.client.post(reverse('panel:contenido_crear', args=['cupones']), datos, follow=True)

    def test_avisa_si_el_cupon_se_topa_con_una_campana(self):
        respuesta = self._cupon()
        self.assertTrue(Cupon.objects.filter(codigo_cupon='VERANO27').exists())
        self.assertContains(respuesta, 'se topa en las mismas fechas con la campaña')
        self.assertContains(respuesta, 'Complejo Turístico Nativo')

    def test_no_avisa_si_no_se_topan(self):
        unidad_huica = self.huica.unidades.first()
        respuesta = self._cupon(alcance_cupon='una_sola_unidad', unidad_reservable=str(unidad_huica.pk))
        self.assertNotContains(respuesta, 'se topa')
        respuesta = self._cupon(codigo_cupon='OTONO27', fecha_hora_inicio_cupon=_fecha(70))
        self.assertTrue(Cupon.objects.filter(codigo_cupon='OTONO27').exists())
        self.assertNotContains(respuesta, 'se topa')

    def test_si_se_topan_se_usa_el_mayor_nunca_la_suma(self):
        ahora = timezone.now()
        cupon = Cupon.objects.create(codigo_cupon='GRANDE', tipo_descuento='porcentaje', valor_descuento=25,
                                     fecha_hora_inicio_cupon=ahora, administradora=self.admin)
        calculo = reglas.calcular_total(self.robles, 2, 2, [], cupon, self.campana)
        subtotal = self.robles.precio_base_pesos * 2
        self.assertEqual(calculo['descuento'], subtotal * 25 // 100)
        self.assertIsNone(calculo['campana'])
        cupon.valor_descuento = 10
        calculo = reglas.calcular_total(self.robles, 2, 2, [], cupon, self.campana)
        self.assertEqual(calculo['descuento'], subtotal * 15 // 100)
