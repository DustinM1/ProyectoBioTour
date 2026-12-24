from datetime import timedelta

from django.apps import apps
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from contenido.models import AceptacionTerminos, VersionTerminos
from contenido.opciones import PublicoDeTerminos
from pagos.models import ConfiguracionPlanes

from cuentas.models import Emprendedor, Usuario, Viajero
from cuentas.opciones import (
    CategoriaTributaria,
    EstadoPermisos,
    EstadoPostulacion,
    EstadoRevisionTributaria,
    RolUsuario,
    SituacionTributaria,
    TratamientoIva,
)
from catalogos.models import (
    Categoria,
    CodigoPlan,
    Comodidad,
    Comuna,
    CriterioEvaluacion,
    GrupoTipoServicio,
    PlanSuscripcion,
    PoliticaCancelacion,
    TipoServicio,
    TramoPoliticaCancelacion,
)
from catalogos.datos_iniciales import cargar as cargar_listas_iniciales
from postulaciones.models import ComodidadDelEmprendedor, TipoServicioDelEmprendedor

CONTRASENA_EJEMPLO = "Ejemplo.2026"

PDF_EJEMPLO = (
    b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 100]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
    b"4 0 obj<</Length 52>>stream\nBT /F1 14 Tf 20 50 Td (Terminos de EJEMPLO) Tj ET\nendstream endobj\n"
    b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n"
    b"trailer<</Root 1 0 R>>\n%%EOF\n"
)


class Command(BaseCommand):
    help = "Carga listas de BioTour y cuentas de ejemplo para probar."

    @transaction.atomic
    def handle(self, *args, **opciones):
        self.cargar_listas()
        self.cargar_cuentas_de_ejemplo()
        self.stdout.write(self.style.SUCCESS("Datos de ejemplo cargados."))
        self.stdout.write(f"Contraseña de todas las cuentas de ejemplo: {CONTRASENA_EJEMPLO}")

    def cargar_listas(self):
        cargar_listas_iniciales(lambda nombre: apps.get_model("catalogos", nombre))
        ConfiguracionPlanes.obtener()
        from contenido.models import DatosBioTour
        datos = DatosBioTour.obtener()
        if not datos.instagram_biotour and not datos.facebook_biotour:
            # Enlaces de ejemplo: la administradora los cambia en Panel, Datos de BioTour.
            datos.instagram_biotour = "https://www.instagram.com/"
            datos.facebook_biotour = "https://www.facebook.com/"
            datos.save()

        administradora = self.crear_usuario("administradora@ejemplo.cl", RolUsuario.ADMINISTRADORA)
        for publico in (PublicoDeTerminos.VIAJEROS, PublicoDeTerminos.PRESTADORES):
            if not VersionTerminos.objects.filter(publico_de_terminos=publico).exists():
                VersionTerminos.objects.create(
                    publico_de_terminos=publico,
                    numero_version="0.1",
                    archivo_pdf_terminos=ContentFile(PDF_EJEMPLO, name=f"terminos_{publico}_ejemplo.pdf"),
                    fecha_hora_vigencia_terminos=timezone.now() - timedelta(days=1),
                    pedir_nueva_aceptacion=False,
                    administradora=administradora,
                )
        self.stdout.write("Listas cargadas.")

    def crear_usuario(self, correo, rol):
        usuario = Usuario.objects.filter(correo_usuario=correo).first()
        if usuario is None:
            usuario = Usuario.objects.create_user(
                correo, CONTRASENA_EJEMPLO, rol_usuario=rol, correo_verificado=True
            )
        return usuario

    def cargar_cuentas_de_ejemplo(self):
        santa_barbara = Comuna.objects.get(nombre_comuna="Santa Bárbara")
        plan_digital = PlanSuscripcion.objects.get(codigo_plan=CodigoPlan.DIGITAL)
        plan_impulso = PlanSuscripcion.objects.get(codigo_plan=CodigoPlan.IMPULSO)
        terminos_prestadores = VersionTerminos.vigente(PublicoDeTerminos.PRESTADORES)
        ahora = timezone.now()

        usuario_viajero = self.crear_usuario("viajero@ejemplo.cl", RolUsuario.VIAJERO)
        Viajero.objects.update_or_create(
            usuario=usuario_viajero,
            defaults={
                "nombre_viajero": "Viajero",
                "apellido_paterno_viajero": "De",
                "apellido_materno_viajero": "Ejemplo",
            },
        )

        datos_comunes = {
            "comuna": santa_barbara,
            "nombre_contacto": "Contacto",
            "apellido_paterno_contacto": "De",
            "apellido_materno_contacto": "Ejemplo",
            "telefono_contacto": "+56900000000",
            "version_terminos_al_postular": terminos_prestadores,
            "fecha_hora_aceptacion_terminos_postulacion": ahora,
        }
        datos_formal = {
            "categoria_tributaria": CategoriaTributaria.PRIMERA,
            "tratamiento_iva": TratamientoIva.AFECTO,
            "giro_tributario": "Alojamiento turístico (ejemplo)",
        }

        usuario_emprendedor = self.crear_usuario("emprendedor@ejemplo.cl", RolUsuario.EMPRENDEDOR)
        aprobada, _ = Emprendedor.objects.update_or_create(
            nombre_emprendimiento="Cabañas de Ejemplo",
            defaults={
                **datos_comunes, **datos_formal,
                "usuario": usuario_emprendedor,
                "correo_postulacion": "emprendedor@ejemplo.cl",
                "situacion_tributaria": SituacionTributaria.EMPRESA,
                "rut_emprendimiento": "11111111-1",
                "razon_social": "Cabañas de Ejemplo SpA",
                "representante_legal": "Representante De Ejemplo",
                "estado_revision_tributaria": EstadoRevisionTributaria.APROBADA,
                "estado_permisos": EstadoPermisos.VALIDADO,
                "pago_tarjeta_autorizado": True,
                "plan_suscripcion_postulacion": plan_digital,
                "estado_postulacion": EstadoPostulacion.APROBADA,
                "fecha_hora_respuesta_postulacion": ahora,
                "fecha_hora_inicio_prueba": ahora,
            },
        )
        self.marcar(aprobada, ["Cabaña"], ["Estacionamiento", "Wifi", "Tinaja"])

        en_visita, _ = Emprendedor.objects.update_or_create(
            nombre_emprendimiento="Kayak de Ejemplo",
            defaults={
                **datos_comunes, **datos_formal,
                "correo_postulacion": "kayak@ejemplo.cl",
                "situacion_tributaria": SituacionTributaria.PERSONA_CON_INICIO_ACTIVIDADES,
                "rut_emprendimiento": "22222222-2",
                "razon_social": "Persona De Ejemplo",
                "estado_revision_tributaria": EstadoRevisionTributaria.PENDIENTE,
                "plan_suscripcion_postulacion": plan_impulso,
                "estado_postulacion": EstadoPostulacion.VISITA_AGENDADA,
                "fecha_hora_visita": ahora + timedelta(days=3),
            },
        )
        self.marcar(en_visita, ["Kayak"], ["Estacionamiento"])

        recibida, _ = Emprendedor.objects.update_or_create(
            nombre_emprendimiento="Domos de Ejemplo",
            defaults={
                **datos_comunes,
                "correo_postulacion": "domos@ejemplo.cl",
                "situacion_tributaria": SituacionTributaria.NO_FORMALIZADO,
                "estado_revision_tributaria": EstadoRevisionTributaria.NO_APLICA,
                "fecha_hora_aceptacion_aviso_sin_formalizar": ahora,
                "plan_suscripcion_postulacion": plan_digital,
                "estado_postulacion": EstadoPostulacion.RECIBIDA,
            },
        )
        self.marcar(recibida, ["Domo o glamping"], ["Wifi"])

        if terminos_prestadores:
            AceptacionTerminos.objects.get_or_create(
                usuario=usuario_emprendedor, version_terminos=terminos_prestadores,
                defaults={"fecha_hora_aceptacion": ahora},
            )

        for emprendedor in (aprobada, en_visita, recibida):
            emprendedor.full_clean()

        self.stdout.write("Cuentas de ejemplo cargadas.")

    def marcar(self, emprendedor, tipos, comodidades):
        for nombre in tipos:
            TipoServicioDelEmprendedor.objects.get_or_create(
                emprendedor=emprendedor,
                tipo_servicio=TipoServicio.objects.get(nombre_tipo_servicio=nombre),
            )
        for nombre in comodidades:
            ComodidadDelEmprendedor.objects.get_or_create(
                emprendedor=emprendedor,
                comodidad=Comodidad.objects.get(nombre_comodidad=nombre),
            )
