from django.conf import settings
from django.core.checks import Tags, Warning, register


@register(Tags.security, deploy=True)
def cache_compartida(app_configs, **kwargs):
    backend = settings.CACHES.get('default', {}).get('BACKEND', '')
    if not settings.DEBUG and backend.endswith('LocMemCache'):
        return [Warning(
            'La caché está en la memoria de cada proceso: con 3 procesos de Gunicorn, el límite de 5 intentos de ingreso '
            'se multiplica por 3.',
            hint='En el .env: CACHE_BACKEND=django.core.cache.backends.db.DatabaseCache, CACHE_LOCATION=cache_biotour '
                 'y luego python manage.py createcachetable (o Redis).',
            id='biotour.W001',
        )]
    return []
