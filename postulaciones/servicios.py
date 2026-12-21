"""Pasos de la revisión de una postulación (RF-15, HU-12).

Aquí están las reglas. Las vistas del panel solo llaman a estas funciones.
Así las reglas se pueden probar sin abrir el navegador.

Camino normal:
    recibida -> visita por agendar -> visita agendada -> visita realizada -> aprobada
Se puede rechazar en cualquier paso antes de aprobar, siempre con motivo.
Se aprueba solo después de la visita (HU-12).
"""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from cuentas.models import Usuario
from cuentas.opciones import EstadoPostulacion as Estado
from cuentas.opciones import EstadoRevisionTributaria, RolUsuario
from contenido.models import AceptacionTerminos
from pagos.models import ConfiguracionPlanes
from panel.historial import registrar_accion

from .notificaciones import notificar_aprobacion, notificar_rechazo

SECCION = "Postulaciones de pymes"

# En qué estados se permite cada paso
ESTADOS_PARA_PASAR_A_POR_AGENDAR = [Estado.RECIBIDA]
ESTADOS_PARA_AGENDAR_VISITA = [Estado.RECIBIDA, Estado.VISITA_POR_AGENDAR, Estado.VISITA_AGENDADA]
ESTADOS_PARA_VISITA_REALIZADA = [Estado.VISITA_AGENDADA]
ESTADOS_PARA_APROBAR = [Estado.VISITA_REALIZADA]
ESTADOS_PARA_RECHAZAR = [
    Estado.RECIBIDA,
    Estado.VISITA_POR_AGENDAR,
    Estado.VISITA_AGENDADA,
    Estado.VISITA_REALIZADA,
]
ESTADOS_PARA_REVISAR_SII = ESTADOS_PARA_RECHAZAR + [Estado.APROBADA]


def acciones_permitidas(emprendedor):
    """Qué botones mostrar en el detalle de la postulación."""
    estado = emprendedor.estado_postulacion
    return {
        "pasar_a_por_agendar": estado in ESTADOS_PARA_PASAR_A_POR_AGENDAR,
        "agendar_visita": estado in ESTADOS_PARA_AGENDAR_VISITA,
        "visita_realizada": estado in ESTADOS_PARA_VISITA_REALIZADA,
        "revisar_sii": estado in ESTADOS_PARA_REVISAR_SII and emprendedor.esta_formalizado,
        "aprobar": estado in ESTADOS_PARA_APROBAR,
        "rechazar": estado in ESTADOS_PARA_RECHAZAR,
    }


def _exigir_estado(emprendedor, estados_permitidos):
    if emprendedor.estado_postulacion not in estados_permitidos:
        raise ValidationError(
            f"No se puede hacer esto con una postulación en estado "
            f'"{emprendedor.get_estado_postulacion_display()}".'
        )


def _guardar(emprendedor):
    emprendedor.full_clean()  # Revisa las reglas del modelo antes de guardar
    emprendedor.save()


def pasar_a_visita_por_agendar(emprendedor, administradora):
    _exigir_estado(emprendedor, ESTADOS_PARA_PASAR_A_POR_AGENDAR)
    emprendedor.estado_postulacion = Estado.VISITA_POR_AGENDAR
    _guardar(emprendedor)
    registrar_accion(administradora, "pasó la postulación a visita por agendar", emprendedor, SECCION)


def agendar_visita(emprendedor, administradora, fecha_hora_visita, recordatorio_visita):
    _exigir_estado(emprendedor, ESTADOS_PARA_AGENDAR_VISITA)
    if fecha_hora_visita < timezone.now():
        raise ValidationError("La visita no puede quedar en una fecha pasada.")
    emprendedor.fecha_hora_visita = fecha_hora_visita
    emprendedor.recordatorio_visita = recordatorio_visita
    emprendedor.estado_postulacion = Estado.VISITA_AGENDADA
    _guardar(emprendedor)
    registrar_accion(
        administradora,
        "agendó la visita",
        emprendedor,
        SECCION,
        motivo=f"Visita: {timezone.localtime(fecha_hora_visita):%d-%m-%Y %H:%M}",
    )


def registrar_visita_realizada(emprendedor, administradora, fecha_visita_realizada):
    _exigir_estado(emprendedor, ESTADOS_PARA_VISITA_REALIZADA)
    if fecha_visita_realizada > timezone.localdate():
        raise ValidationError("La visita realizada no puede tener una fecha futura.")
    emprendedor.fecha_visita_realizada = fecha_visita_realizada
    emprendedor.estado_postulacion = Estado.VISITA_REALIZADA
    _guardar(emprendedor)
    registrar_accion(administradora, "registró la visita realizada", emprendedor, SECCION)


def registrar_revision_sii(emprendedor, administradora, resultado, detalle):
    """La administradora revisó el RUT en "Consultar situación tributaria de terceros" del SII."""
    _exigir_estado(emprendedor, ESTADOS_PARA_REVISAR_SII)
    if not emprendedor.esta_formalizado:
        raise ValidationError("Una pyme no formalizada no tiene RUT que revisar en el SII.")
    if resultado not in (EstadoRevisionTributaria.APROBADA, EstadoRevisionTributaria.RECHAZADA):
        raise ValidationError("El resultado debe ser aprobada o rechazada.")
    if not detalle.strip():
        raise ValidationError("Escribe lo que encontraste en el SII.")
    emprendedor.estado_revision_tributaria = resultado
    emprendedor.resultado_revision_sii = detalle.strip()
    emprendedor.fecha_hora_revision_sii = timezone.now()
    emprendedor.administradora_revision_sii = administradora
    _guardar(emprendedor)
    registrar_accion(
        administradora,
        f"revisó el RUT en el SII: {emprendedor.get_estado_revision_tributaria_display().lower()}",
        emprendedor,
        SECCION,
        motivo=emprendedor.resultado_revision_sii,
    )


@transaction.atomic  # Si algo falla, no queda la cuenta creada a medias
def aprobar_postulacion(emprendedor, administradora):
    """Aprueba y crea la cuenta del emprendedor en usuarios, sin contraseña todavía."""
    _exigir_estado(emprendedor, ESTADOS_PARA_APROBAR)
    correo = emprendedor.correo_postulacion
    if Usuario.objects.filter(correo_usuario__iexact=correo).exists():
        # Usar un mismo correo para dos roles está POR DEFINIR (base de datos v6)
        raise ValidationError(f"Ya existe una cuenta con el correo {correo}.")

    ahora = timezone.now()
    usuario = Usuario.objects.create_user(correo, password=None, rol_usuario=RolUsuario.EMPRENDEDOR)
    emprendedor.usuario = usuario
    emprendedor.estado_postulacion = Estado.APROBADA
    emprendedor.fecha_hora_respuesta_postulacion = ahora
    emprendedor.administradora_postulacion = administradora
    # Regla 7: al aprobar parte la prueba gratis (una sola vez)
    if not emprendedor.fecha_hora_inicio_prueba:
        emprendedor.fecha_hora_inicio_prueba = ahora
        emprendedor.dias_prueba_asignados = ConfiguracionPlanes.obtener().dias_prueba_gratis
    _guardar(emprendedor)
    # Regla 30: la aceptación de los términos hecha al postular pasa a su cuenta
    if emprendedor.version_terminos_al_postular_id:
        AceptacionTerminos.objects.get_or_create(
            usuario=usuario,
            version_terminos=emprendedor.version_terminos_al_postular,
            defaults={"fecha_hora_aceptacion": emprendedor.fecha_hora_aceptacion_terminos_postulacion or ahora},
        )
    registrar_accion(administradora, "aprobó la postulación", emprendedor, SECCION)
    notificar_aprobacion(emprendedor)
    return usuario


def actualizar_datos_comerciales(emprendedor, administradora, formulario):
    """Guarda lo que la administradora revisó: categoría, IVA, permisos, autorizaciones y cotización."""
    cambios = ", ".join(formulario.changed_data)
    formulario.save()
    if cambios:
        registrar_accion(
            administradora, "actualizó los datos comerciales", emprendedor, SECCION, motivo=f"Campos: {cambios}"
        )


def rechazar_postulacion(emprendedor, administradora, motivo):
    _exigir_estado(emprendedor, ESTADOS_PARA_RECHAZAR)
    if not motivo.strip():
        raise ValidationError("Escribe el motivo del rechazo.")
    emprendedor.estado_postulacion = Estado.RECHAZADA
    emprendedor.motivo_rechazo_postulacion = motivo.strip()
    emprendedor.fecha_hora_respuesta_postulacion = timezone.now()
    emprendedor.administradora_postulacion = administradora
    _guardar(emprendedor)
    registrar_accion(
        administradora, "rechazó la postulación", emprendedor, SECCION, motivo=emprendedor.motivo_rechazo_postulacion
    )
    notificar_rechazo(emprendedor)
