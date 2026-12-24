import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from cuentas.models import Emprendedor, Usuario
from cuentas.opciones import EstadoPostulacion
from config.datos_pruebas import crear_listas, crear_pyme_aprobada, datos_empresa
from postulaciones.models import DocumentoDelEmprendedor

from .historial import registrar_accion
from .models import HistorialDeAccion

CARPETA_TEMPORAL = tempfile.mkdtemp()


class PruebasAccesoAlPanel(TestCase):
    def test_sin_sesion_lo_manda_a_iniciar_sesion(self):
        respuesta = self.client.get(reverse("panel:inicio"))
        self.assertRedirects(respuesta, f"{reverse('cuentas:ingresar')}?next={reverse('panel:inicio')}")

    def test_un_viajero_no_puede_entrar(self):
        viajero = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        self.client.force_login(viajero)
        self.assertEqual(self.client.get(reverse("panel:inicio")).status_code, 403)
        self.assertEqual(self.client.get(reverse("panel:lista_postulaciones")).status_code, 403)

    def test_la_administradora_si_puede_entrar(self):
        administradora = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")
        self.client.force_login(administradora)
        respuesta = self.client.get(reverse("panel:inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Postulaciones por estado")

    def test_la_administradora_entra_al_administrador_de_django(self):
        administradora = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")
        self.client.force_login(administradora)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)


@override_settings(MEDIA_ROOT=CARPETA_TEMPORAL)
class PruebasPanelPostulaciones(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(CARPETA_TEMPORAL, ignore_errors=True)

    def setUp(self):
        self.administradora = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")
        self.client.force_login(self.administradora)
        self.listas = crear_listas()
        self.emprendedor = Emprendedor.objects.create(
            **datos_empresa(
                self.listas, rut_emprendimiento="11111111-1", estado_postulacion=EstadoPostulacion.VISITA_REALIZADA
            )
        )

    def test_lista_y_filtro_por_estado(self):
        respuesta = self.client.get(reverse("panel:lista_postulaciones"), {"estado": "visita_realizada"})
        self.assertContains(respuesta, "Pyme de prueba")
        respuesta = self.client.get(reverse("panel:lista_postulaciones"), {"estado": "recibida"})
        self.assertNotContains(respuesta, "Pyme de prueba")

    def test_detalle_muestra_el_boton_aprobar(self):
        respuesta = self.client.get(reverse("panel:detalle_postulacion", args=[self.emprendedor.pk]))
        self.assertContains(respuesta, "Aprobar y crear la cuenta")

    def test_aprobar_desde_el_panel(self):
        url = reverse("panel:aprobar", args=[self.emprendedor.pk])
        respuesta = self.client.post(url, follow=True)
        self.assertContains(respuesta, "Postulación aprobada")
        self.emprendedor.refresh_from_db()
        self.assertEqual(self.emprendedor.estado_postulacion, EstadoPostulacion.APROBADA)

    def test_aprobar_no_se_puede_abrir_como_enlace(self):
        respuesta = self.client.get(reverse("panel:aprobar", args=[self.emprendedor.pk]))
        self.assertEqual(respuesta.status_code, 405)

    def test_rechazar_sin_motivo_muestra_el_error(self):
        url = reverse("panel:rechazar", args=[self.emprendedor.pk])
        respuesta = self.client.post(url, {"motivo": ""}, follow=True)
        self.assertContains(respuesta, "obligatorio")
        self.emprendedor.refresh_from_db()
        self.assertEqual(self.emprendedor.estado_postulacion, EstadoPostulacion.VISITA_REALIZADA)

    def test_documento_solo_lo_ve_la_administradora(self):
        documento = DocumentoDelEmprendedor.objects.create(
            emprendedor=self.emprendedor,
            tipo_documento="Inicio de actividades",
            archivo_documento=SimpleUploadedFile("inicio.pdf", b"%PDF-1.4 prueba"),
        )
        url = reverse("panel:ver_documento", args=[documento.pk])
        self.assertEqual(self.client.get(url).status_code, 200)

        viajero = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        self.client.force_login(viajero)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_historial_muestra_las_acciones_de_hoy(self):
        registrar_accion(self.administradora, "acción de prueba", self.emprendedor, "Pruebas")
        respuesta = self.client.get(reverse("panel:historial"), {"dia": timezone.localdate().isoformat()})
        self.assertContains(respuesta, "acción de prueba")
        self.assertEqual(HistorialDeAccion.objects.count(), 1)


@override_settings(MEDIA_ROOT=CARPETA_TEMPORAL)
class PruebasPanelContenidoYCuentas(TestCase):
    def setUp(self):
        self.administradora = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")
        self.client.force_login(self.administradora)

    def test_agregar_un_banner_desde_el_panel(self):
        from contenido.models import Banner
        from contenido.tests import imagen_png

        respuesta = self.client.post(
            reverse("panel:contenido_crear", args=["banners"]),
            {"imagen_banner": imagen_png(), "titulo_banner": "Banner de prueba", "orden_en_carrusel": 1, "banner_activo": "on"},
        )
        self.assertRedirects(respuesta, reverse("panel:contenido_lista", args=["banners"]))
        banner = Banner.objects.get()
        self.assertEqual(banner.administradora, self.administradora)
        self.assertTrue(HistorialDeAccion.objects.filter(tabla_afectada="banners_portada").exists())

    def test_seccion_que_no_existe(self):
        respuesta = self.client.get(reverse("panel:contenido_lista", args=["otra_cosa"]))
        self.assertEqual(respuesta.status_code, 404)

    def test_campana_con_fechas_al_reves_muestra_el_error(self):
        respuesta = self.client.post(
            reverse("panel:contenido_crear", args=["campanas"]),
            {
                "nombre_campana": "Prueba",
                "tipo_descuento": "porcentaje",
                "valor_descuento": 10,
                "fecha_hora_inicio_campana": (timezone.localtime() + timezone.timedelta(days=5)).strftime("%Y-%m-%dT%H:%M"),
                "fecha_hora_fin_campana": (timezone.localtime() + timezone.timedelta(days=4)).strftime("%Y-%m-%dT%H:%M"),
                "campana_activa": "on",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "El fin no puede ser anterior al inicio.")

    def test_publicar_version_de_terminos(self):
        from contenido.models import VersionTerminos
        from contenido.tests import pdf

        respuesta = self.client.post(
            reverse("panel:nueva_version_terminos"),
            {
                "publico_de_terminos": "viajeros",
                "numero_version": "1.0",
                "archivo_pdf_terminos": pdf(),
                "fecha_hora_vigencia_terminos": timezone.localtime().strftime("%Y-%m-%dT%H:%M"),
                "pedir_nueva_aceptacion": "on",
            },
        )
        self.assertRedirects(respuesta, reverse("panel:lista_terminos"))
        self.assertEqual(VersionTerminos.objects.get().administradora, self.administradora)

    def test_suspender_desde_el_panel(self):
        viajero = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        respuesta = self.client.post(
            reverse("panel:suspender", args=[viajero.pk]),
            {"tipo_medida_cuenta": "suspension_temporal", "motivo": "Motivo de prueba", "fecha_hora_fin": ""},
            follow=True,
        )
        self.assertContains(respuesta, "Cuenta suspendida")
        viajero.refresh_from_db()
        self.assertEqual(viajero.estado_cuenta, "suspendida")

    def test_lista_de_cuentas_con_filtro(self):
        Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        respuesta = self.client.get(reverse("panel:lista_cuentas"), {"rol": "viajero"})
        self.assertContains(respuesta, "viajero@ejemplo.cl")
        self.assertNotContains(respuesta, 'data-l="Correo">admin@ejemplo.cl</td>')


class PruebasPanelPlanes(TestCase):
    def setUp(self):
        self.listas = crear_listas()
        self.administradora = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")
        self.client.force_login(self.administradora)

    def test_datos_comerciales_cambian_si_puede_reservar(self):
        pyme = crear_pyme_aprobada(self.listas, estado_permisos="pendiente")
        self.assertFalse(pyme.puede_recibir_reservas)
        respuesta = self.client.post(
            reverse("panel:datos_comerciales", args=[pyme.pk]),
            {"categoria_tributaria": "primera", "tratamiento_iva": "afecto", "estado_permisos": "validado",
             "pago_tarjeta_autorizado": "on"},
            follow=True,
        )
        self.assertContains(respuesta, "Datos comerciales guardados")
        pyme.refresh_from_db()
        self.assertTrue(pyme.puede_recibir_reservas)
        self.assertTrue(pyme.pago_tarjeta_autorizado)
        self.assertTrue(HistorialDeAccion.objects.filter(accion_realizada="actualizó los datos comerciales").exists())

    def test_suscripciones_muestra_las_pymes_aprobadas(self):
        crear_pyme_aprobada(self.listas)
        respuesta = self.client.get(reverse("panel:lista_suscripciones"))
        self.assertContains(respuesta, "Pyme de prueba")
        self.assertContains(respuesta, "Presencia Digital (prueba gratis)")

    def test_configuracion_de_planes(self):
        respuesta = self.client.post(
            reverse("panel:configuracion_planes"),
            {"dias_prueba_gratis": 10, "dias_gracia_pago": 5, "dias_aviso_renovacion": 5, "cambios_plan_por_ciclo": 1,
             "prorratear_ascenso_plan": "on"},
        )
        self.assertRedirects(respuesta, reverse("panel:configuracion_planes"))
        from pagos.models import ConfiguracionPlanes

        self.assertEqual(ConfiguracionPlanes.obtener().dias_prueba_gratis, 10)

    def test_videos_pendientes_y_registro(self):
        from pagos import servicios

        pyme = crear_pyme_aprobada(self.listas, fecha_hora_inicio_prueba=None)
        cuota = servicios.elegir_plan(pyme, self.listas["impulso"])
        servicios.acreditar_cuota(cuota.pk)
        respuesta = self.client.get(reverse("panel:videos"))
        self.assertContains(respuesta, "Pyme de prueba")
        hoy = timezone.localdate()
        self.client.post(
            reverse("panel:videos"),
            {"emprendedor": pyme.pk, "titulo": "Video de prueba"},
        )
        respuesta = self.client.get(reverse("panel:videos"))
        self.assertContains(respuesta, "Ninguna. Todas tienen sus videos del mes.")


class PruebaVisitasProximas(TestCase):
    """A-02: el resumen muestra las visitas agendadas para hoy y mañana."""

    def test_visita_de_manana_aparece_en_para_hacer_hoy(self):
        from datetime import timedelta
        from django.core.management import call_command
        from django.utils import timezone
        from cuentas.models import Emprendedor, Usuario
        call_command('cargar_datos_ejemplo', verbosity=0)
        pyme = Emprendedor.objects.get(estado_postulacion='visita_agendada')
        pyme.fecha_hora_visita = timezone.localtime().replace(hour=10, minute=30) + timedelta(days=1)
        pyme.save(update_fields=['fecha_hora_visita'])
        self.client.force_login(Usuario.objects.get(correo_usuario='administradora@ejemplo.cl'))
        respuesta = self.client.get('/panel/')
        self.assertContains(respuesta, f'Visita mañana a {pyme.nombre_emprendimiento}')
        self.assertContains(respuesta, '10:30')
