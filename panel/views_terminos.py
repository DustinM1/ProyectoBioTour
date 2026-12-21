"""Panel · Términos y condiciones.

Una versión publicada no se edita: si hay cambios, se sube una versión nueva.
Así queda claro qué versión aceptó cada persona.
"""
from django.contrib import messages
from django.shortcuts import redirect, render

from contenido.forms import FormularioVersionTerminos
from contenido.models import VersionTerminos
from cuentas.permisos import solo_administradora

from .historial import registrar_accion


@solo_administradora
def lista_terminos(request):
    versiones = VersionTerminos.objects.all()
    return render(request, "panel/terminos/lista.html", {"versiones": versiones})


@solo_administradora
def nueva_version_terminos(request):
    if request.method == "POST":
        formulario = FormularioVersionTerminos(request.POST, request.FILES)
        if formulario.is_valid():
            version = formulario.save(commit=False)
            version.administradora = request.user
            version.save()
            registrar_accion(request.user, f"publicó {version}", version, seccion="Términos y condiciones")
            messages.success(request, "Versión publicada.")
            return redirect("panel:lista_terminos")
    else:
        formulario = FormularioVersionTerminos()
    return render(request, "panel/terminos/nueva.html", {"formulario": formulario})
