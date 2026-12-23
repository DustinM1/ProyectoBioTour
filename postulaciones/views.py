from django.shortcuts import redirect, render

from catalogos.models import PlanSuscripcion

from .forms import FormularioPostulacion


POSTULACIONES_POR_HORA = 5
ENVIOS_POR_HORA = 30


def _ip(request):
    from cuentas.views import _ip as ip_del_visitante
    return ip_del_visitante(request)


def postular(request):
    if request.method == "POST":
        from django.contrib import messages
        from django.core.cache import cache
        import hashlib
        huella_ip = hashlib.sha256(_ip(request).encode()).hexdigest()
        clave = "biotour_postulaciones_" + huella_ip
        clave_envios = "biotour_postulaciones_envios_" + huella_ip
        cache.add(clave_envios, 0, 60 * 60)
        try:
            envios = cache.incr(clave_envios)
        except ValueError:
            envios = 1
        if cache.get(clave, 0) >= POSTULACIONES_POR_HORA or envios > ENVIOS_POR_HORA:
            messages.error(request, "Recibimos muchas postulaciones desde esta conexión. Espera una hora o escríbenos por WhatsApp.")
            return redirect("postulaciones:postular")
        formulario = FormularioPostulacion(request.POST, request.FILES)
        if formulario.is_valid():
            formulario.save()
            cache.add(clave, 0, 60 * 60)
            try:
                cache.incr(clave)
            except ValueError:
                cache.set(clave, 1, 60 * 60)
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
