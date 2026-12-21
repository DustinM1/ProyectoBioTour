from django.conf import settings


def datos_generales(request):
    """Datos que usan todas las páginas: teléfono y WhatsApp de ayuda (pie) y avisos sin leer (cabecera)."""
    datos = {
        'whatsapp_ayuda': settings.BIOTOUR_WHATSAPP_AYUDA,
        'telefono_ayuda': settings.BIOTOUR_TELEFONO_AYUDA,
        'avisos_sin_leer': 0,
    }
    usuario = getattr(request, 'user', None)
    if usuario is not None and usuario.is_authenticated:
        datos['avisos_sin_leer'] = usuario.avisos.filter(aviso_leido=False).count()
    return datos
