"""Avisos a la pyme por correo.

PROVISORIO: el medio de aviso está por definir (informe, HU-12). Mientras tanto
usamos el correo de Django en modo "consola": el correo no se envía, se muestra
en la terminal donde corre el servidor.
"""
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def enlace_crear_contrasena(usuario):
    """Enlace de un solo uso para que la cuenta nueva cree su contraseña.

    PROVISORIO: usa la vista de Django para cambiar la contraseña con un código (token).
    Cuando el equipo aliado entregue su inicio de sesión, se reemplaza.
    """
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    return settings.PORTAL_BASE_URL.rstrip("/") + reverse("cuentas:crear_contrasena", args=[uid, token])


def notificar_aprobacion(emprendedor):
    send_mail(
        subject="BioTour · Tu postulación fue aprobada",
        message=(
            f"Hola {emprendedor.nombre_contacto}:\n\n"
            f"Tu postulación de {emprendedor.nombre_emprendimiento} a BioTour fue aprobada.\n"
            f"Tu cuenta quedó creada con este correo. Crea tu contraseña aquí:\n"
            f"{enlace_crear_contrasena(emprendedor.usuario)}\n\n"
            f"Desde hoy tienes {emprendedor.dias_prueba_asignados} días de prueba gratis.\n\n"
            "Equipo BioTour"
        ),
        from_email=None,  # Usa DEFAULT_FROM_EMAIL de settings.py
        recipient_list=[emprendedor.correo_postulacion],
    )


def notificar_rechazo(emprendedor):
    send_mail(
        subject="BioTour · Resultado de tu postulación",
        message=(
            f"Hola {emprendedor.nombre_contacto}:\n\n"
            f"Tu postulación de {emprendedor.nombre_emprendimiento} a BioTour no fue aprobada.\n\n"
            f"Motivo: {emprendedor.motivo_rechazo_postulacion}\n\n"
            "Equipo BioTour"
        ),
        from_email=None,
        recipient_list=[emprendedor.correo_postulacion],
    )
