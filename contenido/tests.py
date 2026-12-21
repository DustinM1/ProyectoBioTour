import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from cuentas.models import Usuario
from cuentas.opciones import RolUsuario

from .models import AceptacionTerminos, Banner, CampanaDescuento, VersionTerminos
from .opciones import PublicoDeTerminos, TipoDescuento
from .terminos import version_por_aceptar

CARPETA_TEMPORAL = tempfile.mkdtemp()


def imagen_png(nombre="imagen.png"):
    """Crea una imagen PNG pequeñita en memoria para las pruebas."""
    contenido = BytesIO()
    Image.new("RGB", (2, 2)).save(contenido, "PNG")
    return SimpleUploadedFile(nombre, contenido.getvalue(), content_type="image/png")


def pdf(nombre="terminos.pdf"):
    return SimpleUploadedFile(nombre, b"%PDF-1.4 prueba", content_type="application/pdf")


@override_settings(MEDIA_ROOT=CARPETA_TEMPORAL)
class PruebasContenido(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.administradora = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(CARPETA_TEMPORAL, ignore_errors=True)

    def nuevo_banner(self, **campos):
        return Banner.objects.create(imagen_banner=imagen_png(), administradora=self.administradora, **campos)

    def test_banners_vigentes(self):
        ahora = timezone.now()
        sin_fechas = self.nuevo_banner(titulo_banner="Sin fechas")
        self.nuevo_banner(titulo_banner="Futuro", fecha_hora_inicio_banner=ahora + timedelta(days=1))
        self.nuevo_banner(titulo_banner="Terminado", fecha_hora_fin_banner=ahora - timedelta(days=1))
        self.nuevo_banner(titulo_banner="Inactivo", banner_activo=False)
        self.assertEqual(list(Banner.vigentes()), [sin_fechas])

    def test_campana_no_termina_antes_de_empezar(self):
        ahora = timezone.now()
        campana = CampanaDescuento(
            nombre_campana="Prueba",
            tipo_descuento=TipoDescuento.MONTO_FIJO,
            valor_descuento=5000,
            fecha_hora_inicio_campana=ahora,
            fecha_hora_fin_campana=ahora - timedelta(days=1),
            administradora=self.administradora,
        )
        with self.assertRaises(ValidationError):
            campana.full_clean()

    def test_porcentaje_no_supera_100(self):
        ahora = timezone.now()
        campana = CampanaDescuento(
            nombre_campana="Prueba",
            tipo_descuento=TipoDescuento.PORCENTAJE,
            valor_descuento=150,
            fecha_hora_inicio_campana=ahora,
            fecha_hora_fin_campana=ahora + timedelta(days=1),
            administradora=self.administradora,
        )
        with self.assertRaises(ValidationError):
            campana.full_clean()

    def nueva_version(self, numero, rige_desde, pedir=True, publico=PublicoDeTerminos.VIAJEROS):
        return VersionTerminos.objects.create(
            publico_de_terminos=publico,
            numero_version=numero,
            archivo_pdf_terminos=pdf(),
            fecha_hora_vigencia_terminos=rige_desde,
            pedir_nueva_aceptacion=pedir,
            administradora=self.administradora,
        )

    def test_version_vigente_es_la_ultima_que_ya_empezo(self):
        ahora = timezone.now()
        self.nueva_version("1.0", ahora - timedelta(days=30))
        v11 = self.nueva_version("1.1", ahora - timedelta(days=1))
        self.nueva_version("2.0", ahora + timedelta(days=10))  # Todavía no rige
        self.assertEqual(VersionTerminos.vigente(PublicoDeTerminos.VIAJEROS), v11)
        self.assertIsNone(VersionTerminos.vigente(PublicoDeTerminos.PRESTADORES))

    def test_viajero_debe_aceptar_la_version_nueva_una_sola_vez(self):
        viajero = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        version = self.nueva_version("1.0", timezone.now() - timedelta(hours=1))
        self.assertEqual(version_por_aceptar(viajero), version)
        AceptacionTerminos.objects.create(usuario=viajero, version_terminos=version)
        self.assertIsNone(version_por_aceptar(viajero))

    def test_si_no_pide_nueva_aceptacion_no_hay_nada_que_aceptar(self):
        viajero = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        self.nueva_version("1.0", timezone.now() - timedelta(hours=1), pedir=False)
        self.assertIsNone(version_por_aceptar(viajero))

    def test_emprendedor_acepta_los_de_prestadores_y_la_administradora_ninguno(self):
        emprendedor = Usuario.objects.create_user(
            "pyme@ejemplo.cl", "Clave.segura1", rol_usuario=RolUsuario.EMPRENDEDOR
        )
        self.nueva_version("1.0", timezone.now() - timedelta(hours=1))  # Para viajeros
        self.assertIsNone(version_por_aceptar(emprendedor))
        prestadores = self.nueva_version(
            "1.0", timezone.now() - timedelta(hours=1), publico=PublicoDeTerminos.PRESTADORES
        )
        self.assertEqual(version_por_aceptar(emprendedor), prestadores)
        self.assertIsNone(version_por_aceptar(self.administradora))

    def test_paginas_publicas_de_terminos(self):
        self.assertEqual(self.client.get(reverse("portal:terminos", args=["viajeros"])).status_code, 200)
        self.assertEqual(self.client.get(reverse("portal:terminos", args=["otros"])).status_code, 404)

    def test_aceptar_desde_el_portal(self):
        viajero = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        version = self.nueva_version("1.0", timezone.now() - timedelta(hours=1))
        self.client.force_login(viajero)

        respuesta = self.client.get(reverse("portal:inicio"))
        self.assertContains(respuesta, "Hay una versión nueva de los términos")

        respuesta = self.client.post(reverse("portal:aceptar_terminos"), {"acepto": "on"})
        self.assertRedirects(respuesta, reverse("portal:inicio"))
        self.assertTrue(AceptacionTerminos.objects.filter(usuario=viajero, version_terminos=version).exists())

    def test_inicio_muestra_los_banners_vigentes(self):
        self.nuevo_banner(titulo_banner="Verano en Santa Bárbara")
        respuesta = self.client.get(reverse("portal:inicio"))
        self.assertContains(respuesta, "Verano en Santa Bárbara")
