"""Avisos dentro de la página (tabla avisos). Tarea 7 del Integrante 1 del equipo B.

Los demás usan crear_aviso(...) cada vez que algo le pasa a una persona: su reserva fue aceptada,
le cancelaron, recibió una evaluación, etc. Los ve en "Mis avisos" (campana de la cabecera).

Los avisos importantes además llegan por correo (aporte de Javier, equipo B). La reserva aceptada
no está en la lista porque ese correo lo manda el voucher (reservas/correos.py, aporte de Luis Torres).
"""
import logging

from django.conf import settings
from django.core.mail import send_mail

from gestion.models import Aviso

registro = logging.getLogger(__name__)

ASUNTOS_POR_CORREO = {
    'reserva_nueva': 'Tienes una reserva nueva en BioTour',
    'invitacion_campana': 'BioTour te invita a una campaña de descuento',
    'cupon_por_aceptar': 'Tienes un cupón de descuento por aceptar',
    'comprobante_recibido': 'Un viajero subió su comprobante de pago',
    'reserva_cancelada': 'Una reserva en BioTour fue cancelada',
    'reserva_expirada': 'Tu reserva en BioTour se canceló por falta de pago',
    'no_se_presento': 'Tu reserva en BioTour quedó como "no se presentó"',
    'devolucion_registrada': 'Devolución registrada en BioTour',
    'pago_observado': 'El lugar te pide revisar el pago de tu reserva',
    'pago_rechazado': 'El lugar no recibió el pago de tu reserva',
    'reprogramacion_propuesta': 'El lugar te propone otra fecha para tu reserva',
    'reprogramacion_aceptada': 'El viajero aceptó la nueva fecha de la reserva',
    'plazo_devolucion': 'Tienes una devolución con el plazo encima',
    'comprobante_sin_revisar': 'Tienes un comprobante sin revisar hace más de 24 horas',
    'evaluacion_reportada': 'Una pyme pidió revisar una evaluación',
    'reporte_resuelto': 'BioTour revisó la evaluación que reportaste',
    'suspension_por_calificacion': 'Tu lugar fue suspendido por la calificación',
}


def crear_aviso(usuario, tipo, mensaje, reserva=None, lugar=None):
    """Deja un aviso para esa persona. tipo es una palabra corta, ej.: reserva_aceptada."""
    if usuario is None:
        return None
    aviso = Aviso.objects.create(
        usuario_destinatario=usuario, tipo_aviso=tipo[:40], mensaje_aviso=mensaje, reserva=reserva, lugar=lugar,
    )
    asunto = ASUNTOS_POR_CORREO.get(tipo)
    if asunto and usuario.correo_usuario:
        try:
            send_mail(asunto, f'Hola {usuario.nombre_para_mostrar}:\n\n{mensaje}\n\nPuedes verlo en "Mis avisos" de BioTour.\n\nEquipo BioTour',
                      settings.DEFAULT_FROM_EMAIL, [usuario.correo_usuario])
        except Exception:  # el aviso ya quedó en la página; un correo caído no detiene la acción
            registro.warning('No se pudo enviar el aviso %s a %s', tipo, usuario.correo_usuario, exc_info=True)
    return aviso
