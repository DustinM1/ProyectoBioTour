"""
Correos de las reservas (equipo B).

- Voucher por correo cuando la pyme acepta la reserva (aporte de Luis Torres).
- Recordatorio para evaluar la visita antes de que venza el plazo (aporte de Seba).

Si un correo no sale, la acción igual queda hecha: el viajero tiene su aviso dentro de BioTour.
"""
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse

registro = logging.getLogger(__name__)


def enlace(nombre_ruta, *args):
    return f"{settings.PORTAL_BASE_URL}{reverse(nombre_ruta, args=args)}"  # la misma dirección que usan los correos del equipo A


def nombre_modalidad(reserva):
    m = reserva.modalidad
    return getattr(m, 'nombre_unidad', None) or getattr(m, 'nombre_servicio_recreativo', '')


def enviar_voucher(reserva):
    """Correo al viajero con el resumen y el enlace a su voucher. Devuelve True si salió."""
    cuerpo = render_to_string('reservas/correo_voucher.txt', {
        'reserva': reserva, 'opcion': nombre_modalidad(reserva),
        'enlace': enlace('reservas:detalle', reserva.codigo_reserva),
    })
    try:
        send_mail(f'Tu reserva {reserva.codigo_reserva} fue aceptada en BioTour', cuerpo,
                  settings.DEFAULT_FROM_EMAIL, [reserva.viajero.usuario.correo_usuario])
    except Exception:
        registro.warning('No se pudo enviar el voucher de %s', reserva.codigo_reserva, exc_info=True)
        return False
    return True
