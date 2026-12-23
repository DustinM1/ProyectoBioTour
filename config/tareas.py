import logging

from django.core.cache import cache

CADA_SEGUNDOS = 5 * 60
log = logging.getLogger(__name__)


def correr_tareas():
    from cuentas.servicios import reactivar_suspensiones_terminadas
    from panel.views_lugares import levantar_sanciones_vencidas
    from reservas.servicios import expirar_sin_comprobante
    from fichas.calidad import avisar_fin_de_seguimiento
    return {
        'cuentas_reactivadas': reactivar_suspensiones_terminadas(),
        'reservas_vencidas': expirar_sin_comprobante(),
        'sanciones_terminadas': levantar_sanciones_vencidas(),
        'seguimientos_terminados': avisar_fin_de_seguimiento(),
    }


class TareasProgramadasMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if cache.add('biotour_tareas_programadas', True, CADA_SEGUNDOS):
            try:
                correr_tareas()
            except Exception:
                log.exception('Falló una tarea programada')
        return self.get_response(request)
