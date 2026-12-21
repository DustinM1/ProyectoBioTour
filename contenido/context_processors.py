"""Datos que todas las plantillas reciben sin pedirlos en cada vista."""
from .terminos import version_por_aceptar


def terminos_por_aceptar(request):
    return {"terminos_por_aceptar": version_por_aceptar(request.user)}
