from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def solo_administradora(vista):

    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.es_administradora:
            raise PermissionDenied("Solo la administradora puede entrar aquí.")
        return vista(request, *args, **kwargs)

    return envoltura


def solo_emprendedor(vista):

    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        emprendedor = getattr(request.user, "emprendedor", None) if request.user.rol_usuario == "emprendedor" else None
        if emprendedor is None or not request.user.is_active or emprendedor.estado_postulacion != "aprobada":
            raise PermissionDenied("Esta sección es solo para emprendedores.")
        return vista(request, emprendedor, *args, **kwargs)

    return envoltura
