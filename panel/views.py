from datetime import datetime, time, timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from cuentas.models import Emprendedor
from cuentas.opciones import EstadoPostulacion
from cuentas.permisos import solo_administradora
from postulaciones import servicios
from postulaciones.models import DocumentoDelEmprendedor

from .forms import (
    FormularioAgendarVisita,
    FormularioDatosComerciales,
    FormularioRechazo,
    FormularioRevisionSii,
    FormularioVisitaRealizada,
)
from .models import HistorialDeAccion


@solo_administradora
def inicio(request):
    conteo_por_estado = []
    for valor, etiqueta in EstadoPostulacion.choices:
        cantidad = Emprendedor.objects.filter(estado_postulacion=valor).count()
        conteo_por_estado.append((valor, etiqueta, cantidad))
    from django.utils import timezone as tz
    from gestion.models import SolicitudReincorporacion
    from reservas.models import Evaluacion
    from gestion.calificacion import pymes_cerca_del_minimo
    from .views_suscripciones import _pymes_con_videos_pendientes
    hoy = tz.localdate()
    visitas_proximas = Emprendedor.objects.filter(
        estado_postulacion=EstadoPostulacion.VISITA_AGENDADA,
        fecha_hora_visita__gte=tz.make_aware(datetime.combine(hoy, time.min)),
        fecha_hora_visita__lt=tz.make_aware(datetime.combine(hoy + timedelta(days=2), time.min)),
    ).order_by("fecha_hora_visita")
    return render(request, "panel/inicio.html", {
        "visitas_proximas": visitas_proximas, "hoy": hoy,
        "cerca_del_minimo": pymes_cerca_del_minimo(),
        "conteo_por_estado": conteo_por_estado,
        "evaluaciones_por_revisar": Evaluacion.objects.filter(estado_evaluacion="por_revisar").count()
        + Evaluacion.objects.filter(estado_respuesta_emprendedor="por_revisar").count(),
        "solicitudes": SolicitudReincorporacion.objects.filter(estado_solicitud="pendiente").count(),
        "videos_pendientes": len(_pymes_con_videos_pendientes(tz.localdate().replace(day=1))),
    })


@solo_administradora
def lista_postulaciones(request):
    from django.db.models import Count, Q
    todas = Emprendedor.objects.select_related("plan_suscripcion_postulacion")
    conteo = dict(todas.values_list("estado_postulacion").annotate(n=Count("pk")).values_list("estado_postulacion", "n"))
    estado = request.GET.get("estado", "")
    texto = request.GET.get("q", "").strip()
    postulaciones = todas
    if estado:
        postulaciones = postulaciones.filter(estado_postulacion=estado)
    if texto:
        postulaciones = postulaciones.filter(
            Q(nombre_emprendimiento__icontains=texto) | Q(nombre_contacto__icontains=texto)
            | Q(apellido_paterno_contacto__icontains=texto) | Q(correo_postulacion__icontains=texto)
        )
    fases = [{"valor": "", "etiqueta": "Todas", "n": sum(conteo.values())}] + [
        {"valor": valor, "etiqueta": etiqueta, "n": conteo.get(valor, 0)} for valor, etiqueta in EstadoPostulacion.choices
    ]
    return render(
        request,
        "panel/postulaciones/lista.html",
        {"postulaciones": postulaciones, "estado": estado, "estados": EstadoPostulacion.choices, "fases": fases, "q": texto},
    )


@solo_administradora
def detalle_postulacion(request, id_emprendedor):
    emprendedor = get_object_or_404(Emprendedor, pk=id_emprendedor)
    historial = HistorialDeAccion.objects.filter(
        tabla_afectada=Emprendedor._meta.db_table, id_fila_afectada=emprendedor.pk
    ).select_related("usuario_que_actuo")
    contexto = {
        "emprendedor": emprendedor,
        "tipos_servicio": emprendedor.tipos_servicio_marcados.select_related("tipo_servicio"),
        "comodidades": emprendedor.comodidades_declaradas.select_related("comodidad"),
        "documentos": emprendedor.documentos.all(),
        "historial": historial,
        "acciones": servicios.acciones_permitidas(emprendedor),
        "formulario_agendar": FormularioAgendarVisita(),
        "formulario_visita": FormularioVisitaRealizada(initial={"fecha_visita_realizada": timezone.localdate()}),
        "formulario_sii": FormularioRevisionSii(),
        "formulario_rechazo": FormularioRechazo(),
        "formulario_comercial": FormularioDatosComerciales(instance=emprendedor),
        "cuotas": emprendedor.cuotas.all(),
    }
    return render(request, "panel/postulaciones/detalle.html", contexto)


def _ejecutar(request, emprendedor, paso, mensaje_exito, *datos):
    try:
        paso(emprendedor, request.user, *datos)
        messages.success(request, mensaje_exito)
    except ValidationError as error:
        for mensaje in error.messages:
            messages.error(request, mensaje)
    return redirect("panel:detalle_postulacion", id_emprendedor=emprendedor.pk)


def _errores_del_formulario(request, formulario, emprendedor):
    for errores in formulario.errors.values():
        for mensaje in errores:
            messages.error(request, mensaje)
    return redirect("panel:detalle_postulacion", id_emprendedor=emprendedor.pk)


@solo_administradora
@require_POST
def pasar_a_visita_por_agendar(request, id_emprendedor):
    emprendedor = get_object_or_404(Emprendedor, pk=id_emprendedor)
    return _ejecutar(
        request, emprendedor, servicios.pasar_a_visita_por_agendar, "La postulación quedó en visita por agendar."
    )


@solo_administradora
@require_POST
def agendar_visita(request, id_emprendedor):
    emprendedor = get_object_or_404(Emprendedor, pk=id_emprendedor)
    formulario = FormularioAgendarVisita(request.POST)
    if not formulario.is_valid():
        return _errores_del_formulario(request, formulario, emprendedor)
    return _ejecutar(
        request,
        emprendedor,
        servicios.agendar_visita,
        "Visita agendada.",
        formulario.cleaned_data["fecha_hora_visita"],
        formulario.cleaned_data["recordatorio_visita"],
    )


@solo_administradora
@require_POST
def visita_realizada(request, id_emprendedor):
    emprendedor = get_object_or_404(Emprendedor, pk=id_emprendedor)
    formulario = FormularioVisitaRealizada(request.POST)
    if not formulario.is_valid():
        return _errores_del_formulario(request, formulario, emprendedor)
    return _ejecutar(
        request,
        emprendedor,
        servicios.registrar_visita_realizada,
        "Visita registrada como realizada.",
        formulario.cleaned_data["fecha_visita_realizada"],
    )


@solo_administradora
@require_POST
def revision_sii(request, id_emprendedor):
    emprendedor = get_object_or_404(Emprendedor, pk=id_emprendedor)
    formulario = FormularioRevisionSii(request.POST)
    if not formulario.is_valid():
        return _errores_del_formulario(request, formulario, emprendedor)
    return _ejecutar(
        request,
        emprendedor,
        servicios.registrar_revision_sii,
        "Revisión del SII guardada.",
        formulario.cleaned_data["resultado"],
        formulario.cleaned_data["detalle"],
    )


@solo_administradora
@require_POST
def aprobar(request, id_emprendedor):
    emprendedor = get_object_or_404(Emprendedor, pk=id_emprendedor)
    return _ejecutar(
        request, emprendedor, servicios.aprobar_postulacion, "Postulación aprobada. Se creó la cuenta del emprendedor."
    )


@solo_administradora
@require_POST
def rechazar(request, id_emprendedor):
    emprendedor = get_object_or_404(Emprendedor, pk=id_emprendedor)
    formulario = FormularioRechazo(request.POST)
    if not formulario.is_valid():
        return _errores_del_formulario(request, formulario, emprendedor)
    return _ejecutar(
        request, emprendedor, servicios.rechazar_postulacion, "Postulación rechazada.", formulario.cleaned_data["motivo"]
    )


@solo_administradora
@require_POST
def datos_comerciales(request, id_emprendedor):
    emprendedor = get_object_or_404(Emprendedor, pk=id_emprendedor)
    formulario = FormularioDatosComerciales(request.POST, instance=emprendedor)
    if formulario.is_valid():
        servicios.actualizar_datos_comerciales(emprendedor, request.user, formulario)
        messages.success(request, "Datos comerciales guardados.")
    else:
        for errores in formulario.errors.values():
            for mensaje in errores:
                messages.error(request, mensaje)
    return redirect("panel:detalle_postulacion", id_emprendedor=emprendedor.pk)


@solo_administradora
def ver_documento(request, id_documento):
    documento = get_object_or_404(DocumentoDelEmprendedor, pk=id_documento)
    from config import archivos_privados
    return archivos_privados.servir(documento.archivo_documento, f"documento-{documento.pk}")


@solo_administradora
def historial(request):
    try:
        dia = datetime.strptime(request.GET.get("dia", ""), "%Y-%m-%d").date()
    except ValueError:
        dia = timezone.localdate()
    inicio_del_dia = timezone.make_aware(datetime.combine(dia, time.min))
    acciones = HistorialDeAccion.objects.filter(
        fecha_hora_accion__gte=inicio_del_dia,
        fecha_hora_accion__lt=inicio_del_dia + timedelta(days=1),
    ).select_related("usuario_que_actuo")
    return render(request, "panel/historial.html", {"acciones": acciones, "dia": dia})
