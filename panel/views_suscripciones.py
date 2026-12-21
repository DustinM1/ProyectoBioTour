"""Panel · Planes: suscripciones de las pymes, configuración de los planes y videos del mes.

La administradora ve planes y cuotas, pero nunca reservas ni cuentas bancarias (regla 34).
"""
from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from cuentas.models import Emprendedor
from cuentas.opciones import EstadoPostulacion
from cuentas.permisos import solo_administradora
from pagos.models import ConfiguracionPlanes, VideoProducido

from .forms import FormularioConfiguracionPlanes
from .forms_listas import FormularioVideoMes
from .historial import registrar_accion


@solo_administradora
def lista_suscripciones(request):
    pymes = (
        Emprendedor.objects.filter(estado_postulacion=EstadoPostulacion.APROBADA)
        .select_related("plan_suscripcion_vigente", "plan_suscripcion_postulacion", "plan_suscripcion_siguiente")
        .order_by("nombre_emprendimiento")
    )
    filas = []
    for pyme in pymes:
        cuotas = pyme.cuotas.all()
        filas.append({
            "pyme": pyme,
            "pendientes": sum(1 for c in cuotas if not c.fecha_hora_pago_cuota and not c.cuota_anulada),
            "en_revision": sum(1 for c in cuotas if c.en_revision),
        })
    return render(request, "panel/suscripciones/lista.html", {"filas": filas})


@solo_administradora
def configuracion_planes(request):
    configuracion = ConfiguracionPlanes.obtener()
    formulario = FormularioConfiguracionPlanes(request.POST or None, instance=configuracion)
    if request.method == "POST" and formulario.is_valid():
        formulario.save()
        registrar_accion(
            request.user, "cambió la configuración de los planes", configuracion, seccion="Planes",
            motivo=", ".join(formulario.changed_data),
        )
        messages.success(request, "Configuración guardada.")
        return redirect("panel:configuracion_planes")
    return render(request, "panel/suscripciones/configuracion.html", {"formulario": formulario})


def _pymes_con_videos_pendientes(mes):
    """Regla 41: pymes con plan vigente que aún no tienen todos sus videos del mes."""
    pendientes = []
    pymes = Emprendedor.objects.filter(
        estado_postulacion=EstadoPostulacion.APROBADA, plan_suscripcion_vigente__isnull=False
    ).select_related("plan_suscripcion_vigente")
    for pyme in pymes:
        if not (pyme.plan_pagado or pyme.en_gracia):
            continue
        incluidos = pyme.plan_suscripcion_vigente.videos_mensuales_incluidos
        hechos = pyme.videos_producidos.filter(fecha_mes_video=mes).count()
        if incluidos is None:
            pendientes.append({"pyme": pyme, "incluidos": "a acordar", "hechos": hechos})
        elif hechos < incluidos:
            pendientes.append({"pyme": pyme, "incluidos": incluidos, "hechos": hechos})
    return pendientes


@solo_administradora
def videos(request):
    """Videos del mes (regla 41): el plan Impulso BioTour incluye videos que BioTour graba y publica para la pyme.
    La lista muestra a quién le falta su video este mes. En cada fila, "Registrar video" pide solo
    el título, el enlace y las redes: la pyme y el mes ya vienen puestos."""
    mes = timezone.localdate().replace(day=1)
    if request.method == "POST":
        formulario = FormularioVideoMes(request.POST)
        pyme = Emprendedor.objects.filter(pk=request.POST.get("emprendedor"), estado_postulacion=EstadoPostulacion.APROBADA).first()
        if pyme is None or not formulario.is_valid():
            messages.error(request, "Escribe al menos el título del video.")
            return redirect("panel:videos")
        datos = formulario.cleaned_data
        video = VideoProducido.objects.create(
            emprendedor=pyme, fecha_mes_video=mes, titulo_video_producido=datos["titulo"],
            enlace_video_producido=datos["enlace"], redes_publicacion_video=datos["redes"],
            fecha_hora_publicacion_video=timezone.now(), administradora=request.user,
        )
        registrar_accion(request.user, f"registró el video {video}", video, seccion="Videos")
        messages.success(request, f"Video de {pyme.nombre_emprendimiento} registrado.")
        return redirect("panel:videos")
    pendientes = _pymes_con_videos_pendientes(mes)
    for fila in pendientes:  # un formulario por fila, con ids distintos
        fila["formulario"] = FormularioVideoMes(auto_id=f"v{fila['pyme'].pk}_%s")
    contexto = {
        "mes": mes,
        "pendientes": pendientes,
        "videos": VideoProducido.objects.select_related("emprendedor")[:30],
    }
    return render(request, "panel/suscripciones/videos.html", contexto)
