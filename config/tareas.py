"""Tareas programadas que corren solas mientras se usa la página (regla general 5).

Antes había que correr "python manage.py actualizar_programados" a mano. Si nadie lo hacía,
una reserva sin comprobante seguía ocupando las fechas, una cuenta seguía suspendida después
de su fecha de fin, o un lugar seguía sancionado después de terminar la sanción.

Este middleware las revisa como máximo una vez cada 5 minutos, con la primera visita que llegue.
El comando sigue existiendo para programarlo en un servidor.
"""
import logging

from django.core.cache import cache

CADA_SEGUNDOS = 5 * 60
log = logging.getLogger(__name__)


def correr_tareas():
    from cuentas.servicios import reactivar_suspensiones_terminadas
    from panel.views_lugares import levantar_sanciones_vencidas
    from reservas.servicios import expirar_sin_comprobante
    from fichas.calidad import suspender_por_calificacion  # equipo B: términos para prestadores, punto 16
    return {
        'suspendidas_por_calificacion': suspender_por_calificacion(),
        'cuentas_reactivadas': reactivar_suspensiones_terminadas(),
        'reservas_vencidas': expirar_sin_comprobante(),
        'sanciones_terminadas': levantar_sanciones_vencidas(),
    }


class TareasProgramadasMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if cache.add('biotour_tareas_programadas', True, CADA_SEGUNDOS):
            try:
                correr_tareas()
            except Exception:  # Nunca botar la página por una tarea de fondo
                log.exception('Falló una tarea programada')
        return self.get_response(request)
