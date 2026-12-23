from django.conf import settings


def datos_generales(request):
    biotour = None
    try:
        from contenido.models import DatosBioTour
        biotour = DatosBioTour.obtener()
    except Exception:
        pass
    datos = {
        'whatsapp_ayuda': (biotour and biotour.whatsapp_biotour) or settings.BIOTOUR_WHATSAPP_AYUDA,
        'telefono_ayuda': (biotour and biotour.telefono_biotour) or settings.BIOTOUR_TELEFONO_AYUDA,
        'datos_biotour': biotour,
        'avisos_sin_leer': 0,
    }
    usuario = getattr(request, 'user', None)
    if usuario is not None and usuario.is_authenticated:
        datos['avisos_sin_leer'] = usuario.avisos.filter(aviso_leido=False).count()
    return datos
