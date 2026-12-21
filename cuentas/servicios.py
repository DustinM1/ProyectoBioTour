"""Suspender y reactivar cuentas (términos para prestadores, punto 19; viajeros, punto 26).

Toda medida lleva motivo, queda en el historial y se le avisa a la persona.
"""
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from panel.historial import registrar_accion

from .models import SuspensionCuenta
from .opciones import EstadoCuenta, RolUsuario

SECCION = "Cuentas"


def suspensiones_vigentes(usuario):
    ahora = timezone.now()
    return usuario.suspensiones.filter(
        Q(fecha_hora_fin_suspension__isnull=True) | Q(fecha_hora_fin_suspension__gt=ahora),
        fecha_hora_inicio_suspension__lte=ahora,
    )


def _avisar(usuario, asunto, mensaje):
    # PROVISORIO: el medio de aviso está por definir. Por ahora, correo en modo consola
    send_mail(asunto, mensaje, None, [usuario.correo_usuario])


@transaction.atomic
def suspender_cuenta(usuario, administradora, tipo_medida, motivo, fecha_hora_fin=None):
    if usuario.pk == administradora.pk:
        raise ValidationError("No puedes suspender tu propia cuenta.")
    if usuario.rol_usuario == RolUsuario.ADMINISTRADORA:
        raise ValidationError("No se puede suspender a una administradora desde el panel.")
    if usuario.estado_cuenta == EstadoCuenta.CERRADA_POR_USUARIO:
        raise ValidationError("Esta cuenta fue cerrada por la persona.")
    if not motivo.strip():
        raise ValidationError("Escribe el motivo.")

    suspension = SuspensionCuenta(
        usuario=usuario,
        tipo_medida_cuenta=tipo_medida,
        motivo_suspension=motivo.strip(),
        fecha_hora_fin_suspension=fecha_hora_fin,
        administradora=administradora,
    )
    suspension.full_clean()
    if fecha_hora_fin and fecha_hora_fin <= timezone.now():
        raise ValidationError("La fecha de fin debe ser futura.")
    suspension.save()

    usuario.estado_cuenta = EstadoCuenta.SUSPENDIDA
    usuario.save(update_fields=["estado_cuenta"])

    registrar_accion(
        administradora,
        f"aplicó {suspension.get_tipo_medida_cuenta_display().lower()}",
        usuario,
        SECCION,
        motivo=suspension.motivo_suspension,
    )
    hasta = (
        f"hasta el {timezone.localtime(fecha_hora_fin):%d-%m-%Y %H:%M}"
        if fecha_hora_fin
        else "hasta nuevo aviso"
    )
    _avisar(
        usuario,
        "BioTour · Tu cuenta fue suspendida",
        f"Tu cuenta de BioTour quedó suspendida {hasta}.\n\nMotivo: {suspension.motivo_suspension}\n\nEquipo BioTour",
    )
    return suspension


@transaction.atomic
def reactivar_cuenta(usuario, administradora, motivo):
    if usuario.estado_cuenta != EstadoCuenta.SUSPENDIDA:
        raise ValidationError("La cuenta no está suspendida.")
    if not motivo.strip():
        raise ValidationError("Escribe el motivo de la reactivación.")
    # Las suspensiones vigentes terminan ahora (no se borran, por el historial)
    suspensiones_vigentes(usuario).update(fecha_hora_fin_suspension=timezone.now())
    usuario.estado_cuenta = EstadoCuenta.ACTIVA
    usuario.save(update_fields=["estado_cuenta"])
    registrar_accion(administradora, "reactivó la cuenta", usuario, SECCION, motivo=motivo.strip())
    _avisar(usuario, "BioTour · Tu cuenta fue reactivada", "Tu cuenta de BioTour está activa de nuevo.\n\nEquipo BioTour")


def reactivar_suspensiones_terminadas():
    """Regla general 5: las suspensiones terminan solas al llegar su fecha de fin.

    Reactiva las cuentas suspendidas que ya no tienen ninguna suspensión vigente.
    Devuelve cuántas cuentas reactivó.
    """
    from .models import Usuario

    reactivadas = 0
    for usuario in Usuario.objects.filter(estado_cuenta=EstadoCuenta.SUSPENDIDA):
        if not suspensiones_vigentes(usuario).exists() and usuario.suspensiones.exists():
            usuario.estado_cuenta = EstadoCuenta.ACTIVA
            usuario.save(update_fields=["estado_cuenta"])
            reactivadas += 1
    return reactivadas
