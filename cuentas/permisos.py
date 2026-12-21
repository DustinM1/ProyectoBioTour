"""Quién puede entrar a cada página."""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def solo_administradora(vista):
    """Decorador: la vista solo la puede ver la administradora.

    - Sin sesión iniciada: lo manda a iniciar sesión.
    - Con sesión, pero sin ser administradora: error 403 (prohibido).
    """

    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.es_administradora:
            raise PermissionDenied("Solo la administradora puede entrar aquí.")
        return vista(request, *args, **kwargs)

    return envoltura


def solo_emprendedor(vista):
    """Decorador: la vista solo la puede ver un emprendedor con su postulación aprobada.

    La vista recibe además el emprendedor, para no buscarlo de nuevo.
    """

    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        emprendedor = getattr(request.user, "emprendedor", None) if request.user.rol_usuario == "emprendedor" else None
        if emprendedor is None:
            raise PermissionDenied("Esta sección es solo para emprendedores.")
        return vista(request, emprendedor, *args, **kwargs)

    return envoltura
