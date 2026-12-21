"""
Decoradores para proteger pantallas según el rol.

Uso:
    @solo_viajeros
    def mis_reservas(request): ...
"""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect


def _solo_rol(nombre_propiedad, mensaje):
    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not getattr(request.user, nombre_propiedad, False):
                messages.warning(request, mensaje)
                return redirect('portal:inicio')
            return vista(request, *args, **kwargs)
        return envoltura
    return decorador


solo_viajeros = _solo_rol('es_viajero', 'Esta sección es para viajeros. Ingresa con tu cuenta de viajero.')
solo_emprendedores = _solo_rol('es_emprendedor', 'Esta sección es para emprendedores. Ingresa con tu cuenta de emprendedor.')
