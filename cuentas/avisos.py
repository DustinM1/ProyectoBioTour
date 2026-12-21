"""Avisos dentro de la página (tabla avisos). Tarea 7 del Integrante 1 del equipo B.

Los demás usan crear_aviso(...) cada vez que algo le pasa a una persona: su reserva fue aceptada,
le cancelaron, recibió una evaluación, etc. Los ve en "Mis avisos" (campana de la cabecera).
"""
from gestion.models import Aviso


def crear_aviso(usuario, tipo, mensaje, reserva=None, lugar=None):
    """Deja un aviso para esa persona. tipo es una palabra corta, ej.: reserva_aceptada."""
    if usuario is None:
        return None
    return Aviso.objects.create(
        usuario_destinatario=usuario, tipo_aviso=tipo[:40], mensaje_aviso=mensaje, reserva=reserva, lugar=lugar,
    )
