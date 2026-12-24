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
        .prefetch_related("cuotas")
        .order_by("nombre_emprendimiento")
    )
    texto = request.GET.get("q", "").strip()
    if texto:
        pymes = pymes.filter(nombre_emprendimiento__icontains=texto)
    todas = []
    for pyme in pymes:
        cuotas = pyme.cuotas.all()
        todas.append({
            "pyme": pyme,
            "pendientes": sum(1 for c in cuotas if not c.fecha_hora_pago_cuota and not c.cuota_anulada),
            "en_revision": sum(1 for c in cuotas if c.en_revision),
        })
    criterios = {
        "": ("Todas", lambda f: True),
        "revision": ("Pagos por revisar", lambda f: f["en_revision"] > 0),
        "pendientes": ("Con cuotas pendientes", lambda f: f["pendientes"] > 0),
        "gracia": ("En gracia", lambda f: f["pyme"].en_gracia),
        "cotizacion": ("Pidió cotizar", lambda f: f["pyme"].solicita_cotizacion_plan),
    }
    filtro = request.GET.get("filtro", "")
    if filtro not in criterios:
        filtro = ""
    filtros = [{"valor": clave, "etiqueta": etiqueta, "n": sum(1 for f in todas if prueba(f))} for clave, (etiqueta, prueba) in criterios.items()]
    filas = [f for f in todas if criterios[filtro][1](f)]
    return render(request, "panel/suscripciones/lista.html", {"filas": filas, "filtros": filtros, "filtro": filtro, "q": texto})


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
    pendientes = []
    from django.db.models import Count, Q
    configuracion = ConfiguracionPlanes.obtener()
    pymes = Emprendedor.objects.filter(
        estado_postulacion=EstadoPostulacion.APROBADA, plan_suscripcion_vigente__isnull=False
    ).select_related("plan_suscripcion_vigente").annotate(
        videos_del_mes=Count("videos_producidos", filter=Q(videos_producidos__fecha_mes_video=mes)))
    for pyme in pymes:
        pyme._configuracion_planes = configuracion
        if not (pyme.plan_pagado or pyme.en_gracia):
            continue
        incluidos = pyme.plan_suscripcion_vigente.videos_mensuales_incluidos
        hechos = pyme.videos_del_mes
        if incluidos is None:
            pendientes.append({"pyme": pyme, "incluidos": "a acordar", "hechos": hechos})
        elif hechos < incluidos:
            pendientes.append({"pyme": pyme, "incluidos": incluidos, "hechos": hechos})
    return pendientes


@solo_administradora
def videos(request):
    mes = timezone.localdate().replace(day=1)
    if request.method == "POST":
        formulario = FormularioVideoMes(request.POST)
        id_pyme = request.POST.get("emprendedor", "")
        pyme = Emprendedor.objects.filter(pk=id_pyme, estado_postulacion=EstadoPostulacion.APROBADA).first() if id_pyme.isdigit() else None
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
    for fila in pendientes:
        fila["formulario"] = FormularioVideoMes(auto_id=f"v{fila['pyme'].pk}_%s")
    contexto = {
        "mes": mes,
        "pendientes": pendientes,
        "videos": VideoProducido.objects.select_related("emprendedor")[:30],
    }
    return render(request, "panel/suscripciones/videos.html", contexto)
