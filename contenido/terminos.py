from cuentas.opciones import RolUsuario

from .models import AceptacionTerminos, VersionTerminos
from .opciones import PublicoDeTerminos

PUBLICO_SEGUN_ROL = {
    RolUsuario.VIAJERO: PublicoDeTerminos.VIAJEROS,
    RolUsuario.EMPRENDEDOR: PublicoDeTerminos.PRESTADORES,
}


def version_por_aceptar(usuario):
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
