from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

_url = URLValidator(schemes=['http', 'https'])


def validar_enlace(valor):
    valor = (valor or '').strip()
    if not valor:
        return valor
    if valor.startswith('/') and not valor.startswith('//'):
        return valor
    try:
        _url(valor)
    except ValidationError:
        raise ValidationError('Escribe una dirección que empiece con https:// o una ruta de BioTour que empiece con /.')
    return valor
