"""Datos que usan las pruebas automáticas de varias apps.

Así cada prueba no repite cómo crear un plan, una comuna o una pyme válida.
No se usa fuera de las pruebas.
"""
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from contenido.models import VersionTerminos
from contenido.opciones import PublicoDeTerminos
from cuentas.models import Emprendedor, Usuario
from cuentas.opciones import (
    CategoriaTributaria,
    EstadoPermisos,
    EstadoPostulacion,
    EstadoRevisionTributaria,
    RolUsuario,
    SituacionTributaria,
    TratamientoIva,
)
from catalogos.models import CodigoPlan, Comodidad, Comuna, PlanSuscripcion, TipoServicio


def crear_listas():
    """Lo mínimo para postular: comuna, planes, tipos de servicio y una comodidad.
    UNIÓN: las listas ya existen por la migración de datos iniciales; aquí solo se buscan."""
    return {
        "comuna": Comuna.objects.get_or_create(nombre_comuna="Santa Bárbara")[0],
        "digital": PlanSuscripcion.objects.get(codigo_plan=CodigoPlan.DIGITAL),
        "impulso": PlanSuscripcion.objects.get(codigo_plan=CodigoPlan.IMPULSO),
        "medida": PlanSuscripcion.objects.get(codigo_plan=CodigoPlan.MEDIDA),
        "cabana": TipoServicio.objects.get_or_create(
            nombre_tipo_servicio="Cabaña", defaults={"grupo_tipo_servicio": "Alojamiento"}
        )[0],
        "otro": TipoServicio.objects.get_or_create(
            nombre_tipo_servicio="Otro", defaults={"grupo_tipo_servicio": "Espacios y otros servicios"}
        )[0],
        "wifi": Comodidad.objects.get_or_create(nombre_comodidad="Wifi")[0],
    }


def crear_administradora(correo="admin@ejemplo.cl"):
    return Usuario.objects.create_superuser(correo, "Clave.segura1")


def crear_terminos_prestadores(administradora):
    return VersionTerminos.objects.create(
        publico_de_terminos=PublicoDeTerminos.PRESTADORES,
        numero_version="1.0",
        archivo_pdf_terminos=SimpleUploadedFile("terminos.pdf", b"%PDF-1.4 prueba"),
        fecha_hora_vigencia_terminos=timezone.now() - timedelta(days=1),
        administradora=administradora,
    )


def datos_empresa(listas, **cambios):
    """Datos válidos de una empresa formalizada (sin guardar)."""
    datos = {
        "nombre_emprendimiento": "Pyme de prueba",
        "comuna": listas["comuna"],
        "nombre_contacto": "Contacto",
        "apellido_paterno_contacto": "De",
        "apellido_materno_contacto": "Prueba",
        "correo_postulacion": "pyme@ejemplo.cl",
        "telefono_contacto": "+56900000000",
        "situacion_tributaria": SituacionTributaria.EMPRESA,
        "rut_emprendimiento": "11.111.111-1",
        "razon_social": "Pyme de Prueba SpA",
        "representante_legal": "Representante",
        "giro_tributario": "Alojamiento turístico",
        "categoria_tributaria": CategoriaTributaria.PRIMERA,
        "tratamiento_iva": TratamientoIva.AFECTO,
        "plan_suscripcion_postulacion": listas["digital"],
    }
    datos.update(cambios)
    return datos


def crear_pyme_aprobada(listas, correo="pyme@ejemplo.cl", **cambios):
    """Pyme aprobada, con cuenta y en su prueba gratis, que cumple todo para reservar."""
    usuario = Usuario.objects.create_user(correo, "Clave.segura1", rol_usuario=RolUsuario.EMPRENDEDOR)
    datos = datos_empresa(
        listas,
        correo_postulacion=correo,
        usuario=usuario,
        rut_emprendimiento="11111111-1",
        estado_revision_tributaria=EstadoRevisionTributaria.APROBADA,
        estado_permisos=EstadoPermisos.VALIDADO,
        estado_postulacion=EstadoPostulacion.APROBADA,
        fecha_hora_inicio_prueba=timezone.now(),
    )
    datos.update(cambios)
    return Emprendedor.objects.create(**datos)
