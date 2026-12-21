"""Verificar el correo al registrarse (tarea 5 del Integrante 1).

Se manda un enlace con un código de un solo uso. El código deja de servir apenas el correo queda verificado,
porque el estado del correo es parte del código.
"""
import logging

from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


class GeneradorVerificacion(PasswordResetTokenGenerator):
    key_salt = 'biotour.verificar_correo'

    def _make_hash_value(self, user, timestamp):
        return f'{user.pk}{user.correo_verificado}{timestamp}'


generador_verificacion = GeneradorVerificacion()


def enviar_verificacion(request, usuario):
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = generador_verificacion.make_token(usuario)
    enlace = request.build_absolute_uri(reverse('cuentas:verificar_correo', args=[uid, token]))
    try:
        send_mail(
            'Confirma tu correo en BioTour',
            f'Hola. Para confirmar que este correo es tuyo, abre este enlace:\n\n{enlace}\n\n'
            'Si no creaste una cuenta en BioTour, no hagas nada.',
            None, [usuario.correo_usuario],
        )
    except Exception:
        # Si el servidor de correo falla, la cuenta igual queda creada: el enlace se pide de nuevo desde "Mis datos".
        logging.getLogger(__name__).warning('No se pudo enviar la verificación a %s', usuario.correo_usuario, exc_info=True)
        return False
    return True
