from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

import logging

registro = logging.getLogger(__name__)


def _enviar(asunto, mensaje, correo, emprendedor):
    try:
        send_mail(subject=asunto, message=mensaje, from_email=None, recipient_list=[correo])
        return True
    except Exception:
        registro.warning("No se pudo enviar el correo '%s' a %s", asunto, correo, exc_info=True)
        from cuentas.avisos import crear_aviso
        from cuentas.models import Usuario
        for admin in Usuario.objects.filter(rol_usuario="administradora", estado_cuenta="activa"):
            crear_aviso(admin, "correo_no_enviado",
                        f"No se pudo enviar el correo \"{asunto}\" a {emprendedor.nombre_emprendimiento} ({correo}). "
                        "Avísale por teléfono; para crear su contraseña puede usar \"¿Olvidaste tu contraseña?\".")
        return False


def enlace_crear_contrasena(usuario):
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    return settings.PORTAL_BASE_URL.rstrip("/") + reverse("cuentas:crear_contrasena", args=[uid, token])


def notificar_aprobacion(emprendedor):
    return _enviar(
        "BioTour · Tu postulación fue aprobada",
        (
            f"Hola {emprendedor.nombre_contacto}:\n\n"
            f"Tu postulación de {emprendedor.nombre_emprendimiento} a BioTour fue aprobada.\n"
            f"Tu cuenta quedó creada con este correo. Crea tu contraseña aquí:\n"
            f"{enlace_crear_contrasena(emprendedor.usuario)}\n\n"
            f"Desde hoy tienes {emprendedor.dias_prueba_asignados} días de prueba gratis.\n\n"
            "Equipo BioTour"
        ),
        emprendedor.correo_postulacion,
        emprendedor,
    )


def notificar_rechazo(emprendedor):
    return _enviar(
        "BioTour · Resultado de tu postulación",
        (
            f"Hola {emprendedor.nombre_contacto}:\n\n"
            f"Tu postulación de {emprendedor.nombre_emprendimiento} a BioTour no fue aprobada.\n\n"
            f"Motivo: {emprendedor.motivo_rechazo_postulacion}\n\n"
            "Equipo BioTour"
        ),
        emprendedor.correo_postulacion,
        emprendedor,
    )
