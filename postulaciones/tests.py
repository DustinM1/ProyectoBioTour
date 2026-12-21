import re
import shutil
import tempfile
from datetime import timedelta

from django.core import mail
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from cuentas.models import Emprendedor, Usuario
from contenido.models import AceptacionTerminos
from config.datos_pruebas import crear_administradora, crear_listas, crear_terminos_prestadores
from cuentas.opciones import (
    CategoriaTributaria,
    EstadoPostulacion,
    EstadoRevisionTributaria,
    RecordatorioVisita,
    RolUsuario,
    SituacionTributaria,
    TratamientoIva,
)
from panel.models import HistorialDeAccion

from . import servicios
from .forms import FormularioPostulacion
from .models import DocumentoDelEmprendedor, TipoServicioDelEmprendedor

# Los archivos de las pruebas se guardan en una carpeta temporal, no en media/
CARPETA_TEMPORAL = tempfile.mkdtemp()


class DatosBase(TestCase):
    """Listas, administradora y términos para prestadores que usan todas las pruebas de este archivo."""

    @classmethod
    def setUpTestData(cls):
        cls.listas = crear_listas()
        cls.comuna = cls.listas["comuna"]
        cls.cabana = cls.listas["cabana"]
        cls.otro = cls.listas["otro"]
        cls.wifi = cls.listas["wifi"]
        cls.administradora_base = crear_administradora("base@ejemplo.cl")
        cls.terminos = crear_terminos_prestadores(cls.administradora_base)

    def datos_formulario(self, **cambios):
        """Una empresa formalizada que elige el Plan 1."""
        datos = {
            "plan_suscripcion_postulacion": self.listas["digital"].pk,
            "nombre_emprendimiento": "Pyme de prueba",
            "comuna": self.comuna.pk,
            "nombre_contacto": "Contacto",
            "apellido_paterno_contacto": "De",
            "apellido_materno_contacto": "Prueba",
            "correo_postulacion": "Pyme@Ejemplo.cl",
            "telefono_contacto": "+56900000000",
            "tipos_servicio": [self.cabana.pk],
            "comodidades": [self.wifi.pk],
            "esta_formalizado": "on",
            "tipo_contribuyente": SituacionTributaria.EMPRESA,
            "rut_emprendimiento": "11.111.111-1",
            "razon_social": "Pyme de Prueba SpA",
            "representante_legal": "Representante",
            "giro_tributario": "Alojamiento turístico",
            "categoria_tributaria": CategoriaTributaria.PRIMERA,
            "tratamiento_iva": TratamientoIva.AFECTO,
            "acepto_terminos": "on",
        }
        datos.update(cambios)
        return {clave: valor for clave, valor in datos.items() if valor is not None}

    def datos_no_formalizado(self, **cambios):
        datos = self.datos_formulario(esta_formalizado=None, acepto_aviso_sin_formalizar="on", **cambios)
        return datos


class PruebasFormularioPostulacion(DatosBase):
    def test_postulacion_formalizada_valida(self):
        formulario = FormularioPostulacion(data=self.datos_formulario())
        self.assertTrue(formulario.is_valid(), formulario.errors)
        emprendedor = formulario.save()
        self.assertEqual(emprendedor.estado_postulacion, EstadoPostulacion.RECIBIDA)
        self.assertEqual(emprendedor.situacion_tributaria, SituacionTributaria.EMPRESA)
        self.assertEqual(emprendedor.estado_revision_tributaria, EstadoRevisionTributaria.PENDIENTE)
        self.assertEqual(emprendedor.rut_emprendimiento, "11111111-1")
        self.assertEqual(emprendedor.correo_postulacion, "pyme@ejemplo.cl")
        self.assertEqual(emprendedor.plan_suscripcion_postulacion, self.listas["digital"])
        self.assertEqual(emprendedor.version_terminos_al_postular, self.terminos)
        self.assertEqual(emprendedor.tipos_servicio_marcados.count(), 1)
        self.assertIsNone(emprendedor.usuario)

    def test_no_formalizada_acepta_el_aviso_y_no_guarda_datos_tributarios(self):
        formulario = FormularioPostulacion(data=self.datos_no_formalizado(
            plan_suscripcion_postulacion=self.listas["impulso"].pk
        ))
        self.assertTrue(formulario.is_valid(), formulario.errors)
        emprendedor = formulario.save()
        self.assertEqual(emprendedor.situacion_tributaria, SituacionTributaria.NO_FORMALIZADO)
        self.assertEqual(emprendedor.estado_revision_tributaria, EstadoRevisionTributaria.NO_APLICA)
        self.assertIsNotNone(emprendedor.fecha_hora_aceptacion_aviso_sin_formalizar)
        self.assertEqual(emprendedor.rut_emprendimiento, "")
        self.assertEqual(emprendedor.razon_social, "")
        self.assertEqual(emprendedor.categoria_tributaria, CategoriaTributaria.PENDIENTE)
        # Puede elegir cualquier plan, pero no podrá recibir reservas
        self.assertEqual(emprendedor.plan_suscripcion_postulacion, self.listas["impulso"])
        self.assertFalse(emprendedor.cumple_requisitos_reservas)

    def test_no_formalizada_sin_aceptar_el_aviso_es_rechazada(self):
        datos = self.datos_no_formalizado()
        del datos["acepto_aviso_sin_formalizar"]
        formulario = FormularioPostulacion(data=datos)
        self.assertFalse(formulario.is_valid())
        self.assertIn("acepto_aviso_sin_formalizar", formulario.errors)

    def test_sin_aceptar_los_terminos_no_se_puede_postular(self):
        datos = self.datos_formulario()
        del datos["acepto_terminos"]
        formulario = FormularioPostulacion(data=datos)
        self.assertFalse(formulario.is_valid())
        self.assertIn("acepto_terminos", formulario.errors)

    def test_formalizada_debe_indicar_tipo_de_contribuyente(self):
        formulario = FormularioPostulacion(data=self.datos_formulario(tipo_contribuyente=""))
        self.assertFalse(formulario.is_valid())
        self.assertIn("tipo_contribuyente", formulario.errors)

    def test_empresa_sin_representante_es_rechazada(self):
        formulario = FormularioPostulacion(data=self.datos_formulario(representante_legal=""))
        self.assertFalse(formulario.is_valid())
        self.assertIn("representante_legal", formulario.errors)

    def test_rut_invalido_es_rechazado(self):
        formulario = FormularioPostulacion(data=self.datos_formulario(rut_emprendimiento="11.111.111-2"))
        self.assertFalse(formulario.is_valid())
        self.assertIn("rut_emprendimiento", formulario.errors)

    def test_marcar_otro_exige_decir_que_ofrece(self):
        formulario = FormularioPostulacion(data=self.datos_formulario(tipos_servicio=[self.otro.pk]))
        self.assertFalse(formulario.is_valid())
        self.assertIn("otro_tipo_servicio", formulario.errors)

    def test_hay_que_marcar_al_menos_un_tipo_de_servicio(self):
        formulario = FormularioPostulacion(data=self.datos_formulario(tipos_servicio=[]))
        self.assertFalse(formulario.is_valid())
        self.assertIn("tipos_servicio", formulario.errors)

    def test_elegir_a_tu_medida_marca_la_cotizacion(self):
        formulario = FormularioPostulacion(data=self.datos_formulario(
            plan_suscripcion_postulacion=self.listas["medida"].pk
        ))
        self.assertTrue(formulario.is_valid(), formulario.errors)
        self.assertTrue(formulario.save().solicita_cotizacion_plan)


class PruebasSinTerminos(TestCase):
    def test_sin_terminos_publicados_no_se_puede_postular(self):
        listas = crear_listas()
        formulario = FormularioPostulacion(data={"plan_suscripcion_postulacion": listas["digital"].pk})
        self.assertFalse(formulario.is_valid())
        self.assertIn("todavía no publica los términos", str(formulario.non_field_errors()))


@override_settings(MEDIA_ROOT=CARPETA_TEMPORAL)
class PruebasDocumentos(DatosBase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(CARPETA_TEMPORAL, ignore_errors=True)

    def test_se_guarda_el_documento_adjunto(self):
        archivo = SimpleUploadedFile("inicio.pdf", b"%PDF-1.4 prueba", content_type="application/pdf")
        formulario = FormularioPostulacion(
            data=self.datos_formulario(), files={"documento_inicio_actividades": archivo}
        )
        self.assertTrue(formulario.is_valid(), formulario.errors)
        emprendedor = formulario.save()
        documento = DocumentoDelEmprendedor.objects.get(emprendedor=emprendedor)
        self.assertEqual(documento.tipo_documento, "Inicio de actividades")

    def test_no_se_acepta_un_archivo_que_no_sea_pdf_jpg_o_png(self):
        archivo = SimpleUploadedFile("programa.exe", b"no", content_type="application/octet-stream")
        formulario = FormularioPostulacion(
            data=self.datos_formulario(), files={"documento_inicio_actividades": archivo}
        )
        self.assertFalse(formulario.is_valid())
        self.assertIn("documento_inicio_actividades", formulario.errors)


class PruebasPaginaPostular(DatosBase):
    def test_la_pagina_responde(self):
        respuesta = self.client.get(reverse("postulaciones:postular"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Postula tu pyme")

    def test_enviar_la_postulacion_redirige_a_la_confirmacion(self):
        respuesta = self.client.post(reverse("postulaciones:postular"), self.datos_formulario())
        self.assertRedirects(respuesta, reverse("postulaciones:enviada"))
        self.assertEqual(Emprendedor.objects.count(), 1)


class PruebasTiposServicioDelEmprendedor(DatosBase):
    def test_no_se_puede_marcar_dos_veces_el_mismo_tipo(self):
        formulario = FormularioPostulacion(data=self.datos_formulario())
        self.assertTrue(formulario.is_valid(), formulario.errors)
        emprendedor = formulario.save()
        with self.assertRaises(IntegrityError):
            TipoServicioDelEmprendedor.objects.create(emprendedor=emprendedor, tipo_servicio=self.cabana)


class PruebasRevision(DatosBase):
    def setUp(self):
        self.administradora = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")
        formulario = FormularioPostulacion(data=self.datos_formulario())
        self.assertTrue(formulario.is_valid(), formulario.errors)
        self.emprendedor = formulario.save()

    def llevar_hasta_visita_realizada(self):
        servicios.pasar_a_visita_por_agendar(self.emprendedor, self.administradora)
        servicios.agendar_visita(
            self.emprendedor,
            self.administradora,
            timezone.now() + timedelta(days=2),
            RecordatorioVisita.UN_DIA_ANTES,
        )
        servicios.registrar_visita_realizada(self.emprendedor, self.administradora, timezone.localdate())

    def test_camino_completo_hasta_aprobar_crea_la_cuenta(self):
        self.llevar_hasta_visita_realizada()
        usuario = servicios.aprobar_postulacion(self.emprendedor, self.administradora)

        self.emprendedor.refresh_from_db()  # Vuelve a leer la fila desde MySQL
        self.assertEqual(self.emprendedor.estado_postulacion, EstadoPostulacion.APROBADA)
        self.assertEqual(self.emprendedor.usuario, usuario)
        self.assertEqual(usuario.rol_usuario, RolUsuario.EMPRENDEDOR)
        self.assertFalse(usuario.has_usable_password())
        self.assertEqual(HistorialDeAccion.objects.count(), 4)
        self.assertEqual(len(mail.outbox), 1)  # En las pruebas, los correos quedan en mail.outbox
        self.assertIn("aprobada", mail.outbox[0].subject)
        # Regla 7: parte la prueba gratis
        self.assertTrue(self.emprendedor.en_prueba)
        self.assertEqual(self.emprendedor.dias_prueba_asignados, 7)
        # Regla 30: la aceptación de los términos pasa a su cuenta
        self.assertTrue(AceptacionTerminos.objects.filter(usuario=usuario, version_terminos=self.terminos).exists())
        # El correo trae el enlace para crear la contraseña, y el enlace funciona
        enlace = re.search(r"http://\S+/cuentas/crear-contrasena/\S+", mail.outbox[0].body).group(0)
        ruta = enlace.split("127.0.0.1:8000")[1]
        respuesta = self.client.get(ruta, follow=True)
        self.assertContains(respuesta, "Crear tu contraseña")
        respuesta = self.client.post(
            respuesta.redirect_chain[-1][0],
            {"new_password1": "Montana.Verde.2026", "new_password2": "Montana.Verde.2026"},
        )
        self.assertRedirects(respuesta, reverse("cuentas:contrasena_creada"))
        self.assertTrue(self.client.login(username="pyme@ejemplo.cl", password="Montana.Verde.2026"))

    def test_no_se_aprueba_sin_visita(self):
        with self.assertRaises(ValidationError):
            servicios.aprobar_postulacion(self.emprendedor, self.administradora)
        self.assertFalse(Usuario.objects.filter(rol_usuario=RolUsuario.EMPRENDEDOR).exists())

    def test_no_se_aprueba_si_el_correo_ya_tiene_cuenta(self):
        self.llevar_hasta_visita_realizada()
        Usuario.objects.create_user("pyme@ejemplo.cl", "Clave.segura1")
        with self.assertRaises(ValidationError):
            servicios.aprobar_postulacion(self.emprendedor, self.administradora)
        self.emprendedor.refresh_from_db()
        self.assertEqual(self.emprendedor.estado_postulacion, EstadoPostulacion.VISITA_REALIZADA)

    def test_rechazar_exige_motivo(self):
        with self.assertRaises(ValidationError):
            servicios.rechazar_postulacion(self.emprendedor, self.administradora, "   ")

    def test_rechazar_guarda_motivo_avisa_y_queda_en_historial(self):
        servicios.rechazar_postulacion(self.emprendedor, self.administradora, "No se pudo verificar el lugar")
        self.emprendedor.refresh_from_db()
        self.assertEqual(self.emprendedor.estado_postulacion, EstadoPostulacion.RECHAZADA)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("No se pudo verificar el lugar", mail.outbox[0].body)
        accion = HistorialDeAccion.objects.get()
        self.assertEqual(accion.detalle_motivo, "No se pudo verificar el lugar")
        self.assertEqual(accion.tabla_afectada, "emprendedores")

    def test_no_se_rechaza_una_postulacion_aprobada(self):
        self.llevar_hasta_visita_realizada()
        servicios.aprobar_postulacion(self.emprendedor, self.administradora)
        with self.assertRaises(ValidationError):
            servicios.rechazar_postulacion(self.emprendedor, self.administradora, "Motivo")

    def test_la_visita_no_se_agenda_en_el_pasado(self):
        with self.assertRaises(ValidationError):
            servicios.agendar_visita(
                self.emprendedor,
                self.administradora,
                timezone.now() - timedelta(hours=1),
                RecordatorioVisita.SIN_RECORDATORIO,
            )

    def test_revision_sii_aprobada_cumple_los_requisitos(self):
        self.emprendedor.estado_permisos = "validado"
        self.assertFalse(self.emprendedor.cumple_requisitos_reservas)
        servicios.registrar_revision_sii(
            self.emprendedor, self.administradora, EstadoRevisionTributaria.APROBADA, "Inicio de actividades vigente"
        )
        self.assertTrue(self.emprendedor.cumple_requisitos_reservas)
        self.assertEqual(self.emprendedor.administradora_revision_sii, self.administradora)

    def test_revision_sii_exige_detalle(self):
        with self.assertRaises(ValidationError):
            servicios.registrar_revision_sii(
                self.emprendedor, self.administradora, EstadoRevisionTributaria.APROBADA, ""
            )

    def test_pyme_no_formalizada_no_tiene_revision_sii(self):
        no_formal = FormularioPostulacion(data=self.datos_no_formalizado(correo_postulacion="otra@ejemplo.cl"))
        self.assertTrue(no_formal.is_valid(), no_formal.errors)
        emprendedor = no_formal.save()
        self.assertFalse(servicios.acciones_permitidas(emprendedor)["revisar_sii"])
        with self.assertRaises(ValidationError):
            servicios.registrar_revision_sii(
                emprendedor, self.administradora, EstadoRevisionTributaria.APROBADA, "Detalle"
            )
