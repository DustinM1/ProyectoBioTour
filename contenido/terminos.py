"""Qué términos le corresponden a cada cuenta, y si le falta aceptar la versión vigente."""
from cuentas.opciones import RolUsuario

from .models import AceptacionTerminos, VersionTerminos
from .opciones import PublicoDeTerminos

PUBLICO_SEGUN_ROL = {
    RolUsuario.VIAJERO: PublicoDeTerminos.VIAJEROS,
    RolUsuario.EMPRENDEDOR: PublicoDeTerminos.PRESTADORES,
}


def version_por_aceptar(usuario):
    """Devuelve la versión vigente que el usuario aún no acepta, o None.

    La administradora no acepta términos. Si la versión vigente no pide
    nueva aceptación, tampoco hay nada que aceptar.
    """
    if not usuario.is_authenticated:
        return None
    publico = PUBLICO_SEGUN_ROL.get(usuario.rol_usuario)
    if publico is None:
        return None
    version = VersionTerminos.vigente(publico)
    if version is None or not version.pedir_nueva_aceptacion:
        return None
    ya_acepto = AceptacionTerminos.objects.filter(usuario=usuario, version_terminos=version).exists()
    return None if ya_acepto else version
