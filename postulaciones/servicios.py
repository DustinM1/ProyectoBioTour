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
    emprendedor.full_clean()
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


@transaction.atomic
def aprobar_postulacion(emprendedor, administradora):
    _exigir_estado(emprendedor, ESTADOS_PARA_APROBAR)
    correo = emprendedor.correo_postulacion
    if Usuario.objects.filter(correo_usuario__iexact=correo).exists():
        raise ValidationError(f"Ya existe una cuenta con el correo {correo}.")

    ahora = timezone.now()
    usuario = Usuario.objects.create_user(correo, password=None, rol_usuario=RolUsuario.EMPRENDEDOR)
    emprendedor.usuario = usuario
    emprendedor.estado_postulacion = Estado.APROBADA
    emprendedor.fecha_hora_respuesta_postulacion = ahora
    emprendedor.administradora_postulacion = administradora
    if not emprendedor.fecha_hora_inicio_prueba:
        emprendedor.fecha_hora_inicio_prueba = ahora
        emprendedor.dias_prueba_asignados = ConfiguracionPlanes.obtener().dias_prueba_gratis
    _guardar(emprendedor)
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
