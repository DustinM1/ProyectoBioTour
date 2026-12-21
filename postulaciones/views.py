from django.shortcuts import redirect, render

from catalogos.models import PlanSuscripcion

from .forms import FormularioPostulacion


def postular(request):
    """Formulario público Postula tu pyme."""
    if request.method == "POST":
        # request.FILES trae los archivos adjuntos
        formulario = FormularioPostulacion(request.POST, request.FILES)
        if formulario.is_valid():
            formulario.save()
            return redirect("postulaciones:enviada")
    else:
        formulario = FormularioPostulacion()
    contexto = {
        "formulario": formulario,
        "planes": PlanSuscripcion.objects.filter(disponible_al_postular=True),
        "version_terminos": formulario.version_terminos,
    }
    return render(request, "postulaciones/postular.html", contexto)


def postulacion_enviada(request):
    return render(request, "postulaciones/enviada.html")
