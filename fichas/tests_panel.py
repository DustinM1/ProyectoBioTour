"""Pruebas del panel del emprendedor (equipo B, Integrantes 2 y 4)."""
import datetime

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogos import opciones
from catalogos.models import Comuna, TipoServicio
from cuentas.models import Usuario

from .models import FechaBloqueada, LugarTuristico, ServicioComplementario


def imagen():
    """Una foto pequeña hecha con Pillow (la librería de imágenes que usa Django)."""
    from io import BytesIO
    from PIL import Image
    archivo = BytesIO()
    Image.new('RGB', (40, 30), (60, 110, 70)).save(archivo, 'PNG')
    return SimpleUploadedFile('foto.png', archivo.getvalue(), content_type='image/png')


class PruebasFichaEnCincoPasos(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_demo', verbosity=0)
        cls.pilar = Usuario.objects.get(correo_usuario='pilar@nativo.cl')
        cls.rosa = Usuario.objects.get(correo_usuario='rosa@quesos.cl')

    def setUp(self):
        self.client.force_login(self.pilar)

    def crear_lugar(self):
        self.client.post(reverse('fichas:lugar_nuevo'), {
            'nombre_lugar': 'Domos de prueba', 'descripcion_lugar': 'Domos con vista al río.',
            'comuna': Comuna.objects.filter(comuna_activa=True).first().pk,
        })
        return LugarTuristico.objects.get(nombre_lugar='Domos de prueba')

    def test_crear_lugar_queda_en_borrador(self):
        lugar = self.crear_lugar()
        self.assertEqual(lugar.estado_lugar, opciones.EstadoLugar.BORRADOR)
        self.assertEqual(lugar.emprendedor, self.pilar.emprendedor)

    def test_no_se_publica_sin_foto(self):
        lugar = self.crear_lugar()
        self.client.post(reverse('fichas:cambiar_estado', args=[lugar.pk]), {'accion': 'publicar'})
        lugar.refresh_from_db()
        self.assertEqual(lugar.estado_lugar, opciones.EstadoLugar.BORRADOR)
        self.client.post(reverse('fichas:fotos', args=[lugar.pk]), {'archivo_foto': imagen()})
        self.client.post(reverse('fichas:cambiar_estado', args=[lugar.pk]), {'accion': 'publicar'})
        lugar.refresh_from_db()
        self.assertEqual(lugar.estado_lugar, opciones.EstadoLugar.PUBLICADO)

    def test_unidad_y_pausa_sin_borrar(self):
        lugar = self.crear_lugar()
        tipo = TipoServicio.objects.filter(grupo_tipo_servicio='Alojamiento').first()
        self.client.post(reverse('fichas:unidad_nueva', args=[lugar.pk]), {
            'tipo_servicio': tipo.pk, 'nombre_unidad': 'Domo 1', 'tipo_ocupacion': 'ocupacion_completa',
            'capacidad_personas': 2, 'precio_base_pesos': 50000, 'hora_ingreso': '15:00', 'hora_salida': '11:00',
        })
        unidad = lugar.unidades.get()
        self.client.post(reverse('fichas:unidad_activar', args=[lugar.pk, unidad.pk]))
        unidad.refresh_from_db()
        self.assertFalse(unidad.unidad_activa)
        self.assertTrue(lugar.unidades.filter(pk=unidad.pk).exists())  # regla 1: no se borra

    def test_actividad_que_no_cabe_en_el_horario(self):
        lugar = self.crear_lugar()
        tipo = TipoServicio.objects.exclude(grupo_tipo_servicio='Alojamiento').first()
        r = self.client.post(reverse('fichas:actividad_nueva', args=[lugar.pk]), {
            'tipo_servicio': tipo.pk, 'nombre_servicio_recreativo': 'Kayak', 'tipo_ocupacion': 'por_cupos',
            'capacidad_personas': 6, 'duracion_minutos': 240, 'hora_inicio_operacion': '10:00',
            'hora_fin_operacion': '12:00', 'precio_base_pesos': 15000,
        })
        self.assertContains(r, 'La actividad dura más que el horario')

    def test_adicional_incluido_queda_con_precio_cero_y_compatible(self):
        lugar = self.crear_lugar()
        self.client.post(reverse('fichas:adicional_nuevo', args=[lugar.pk]), {
            'nombre_servicio_complementario': 'Leña', 'es_adicional_pagado': '', 'precio_servicio_pesos': '5000',
        })
        servicio = ServicioComplementario.objects.get(lugar=lugar, nombre_servicio_complementario='Leña')
        self.assertEqual(servicio.precio_servicio_pesos, 0)
        self.assertEqual(servicio.tipo_cobro_servicio, opciones.TipoCobroServicio.INCLUIDO)
        self.assertFalse(servicio.compatibilidades.exists())  # vale para todo el lugar

    def test_pyme_no_formalizada_no_habilita_reservas(self):
        self.client.force_login(self.rosa)
        lugar = self.rosa.emprendedor.lugares.first()
        self.client.post(reverse('fichas:cambiar_estado', args=[lugar.pk]), {'accion': 'habilitar_reservas'})
        lugar.refresh_from_db()
        self.assertFalse(lugar.reservas_habilitadas)

    def test_no_edita_lugares_ajenos(self):
        ajeno = self.rosa.emprendedor.lugares.first()
        self.assertEqual(self.client.get(reverse('fichas:lugar_editar', args=[ajeno.pk])).status_code, 404)

    def test_cerrar_y_abrir_fechas(self):
        unidad = self.pilar.emprendedor.lugares.first().unidades.first()
        dia = timezone.localdate() + datetime.timedelta(days=30)
        self.client.post(reverse('fichas:bloqueos'), {
            'que': f'u{unidad.pk}', 'fecha_inicio_bloqueo': dia.isoformat(), 'fecha_fin_bloqueo': dia.isoformat(),
            'motivo_bloqueo': 'Mantención',
        })
        bloqueo = FechaBloqueada.objects.get(unidad_reservable=unidad)
        self.client.post(reverse('fichas:abrir_fechas', args=[bloqueo.pk]))
        self.assertFalse(FechaBloqueada.objects.filter(pk=bloqueo.pk).exists())

    def test_paginas_del_panel_abren(self):
        lugar = self.pilar.emprendedor.lugares.first()
        for nombre in ['fichas:panel', 'fichas:reservas_recibidas', 'fichas:calendario', 'fichas:bloqueos', 'fichas:evaluaciones']:
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)
        for nombre in ['fichas:lugar_editar', 'fichas:unidades', 'fichas:actividades', 'fichas:adicionales', 'fichas:politica', 'fichas:fotos']:
            self.assertEqual(self.client.get(reverse(nombre, args=[lugar.pk])).status_code, 200, nombre)
