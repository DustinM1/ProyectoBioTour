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
    """Inicio del panel: cuántas postulaciones hay en cada estado."""
    conteo_por_estado = []
    for valor, etiqueta in EstadoPostulacion.choices:
        cantidad = Emprendedor.objects.filter(estado_postulacion=valor).count()
        conteo_por_estado.append((valor, etiqueta, cantidad))
    from django.utils import timezone as tz
    from gestion.models import SolicitudReincorporacion
    from reservas.models import Evaluacion
    from .views_suscripciones import _pymes_con_videos_pendientes
    return render(request, "panel/inicio.html", {
        "conteo_por_estado": conteo_por_estado,
        "evaluaciones_por_revisar": Evaluacion.objects.filter(estado_evaluacion="por_revisar").count()
        + Evaluacion.objects.filter(estado_respuesta_emprendedor="por_revisar").count(),
        "solicitudes": SolicitudReincorporacion.objects.filter(estado_solicitud="pendiente").count(),
        "videos_pendientes": len(_pymes_con_videos_pendientes(tz.localdate().replace(day=1))),
    })


# --- Postulaciones ---


@solo_administradora
def lista_postulaciones(request):
    postulaciones = Emprendedor.objects.select_related("plan_suscripcion_postulacion")
    estado = request.GET.get("estado", "")
    if estado:
        postulaciones = postulaciones.filter(estado_postulacion=estado)
    return render(
        request,
        "panel/postulaciones/lista.html",
        {"postulaciones": postulaciones, "estado": estado, "estados": EstadoPostulacion.choices},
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
    """Ejecuta un paso de la revisión y muestra el resultado como mensaje."""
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
@require_POST  # Solo se acepta desde un formulario, nunca abriendo el enlace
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
    """Los documentos solo los ve la administradora: no se publican en una dirección abierta."""
    documento = get_object_or_404(DocumentoDelEmprendedor, pk=id_documento)
    return FileResponse(documento.archivo_documento.open("rb"))


# --- Historial ---


@solo_administradora
def historial(request):
    """Acciones de un día (la v6 dice que el historial se consulta por día)."""
    try:
        dia = datetime.strptime(request.GET.get("dia", ""), "%Y-%m-%d").date()
    except ValueError:
        dia = timezone.localdate()
    # Desde las 00:00 de ese día hasta las 00:00 del día siguiente, en hora de Chile
    inicio_del_dia = timezone.make_aware(datetime.combine(dia, time.min))
    acciones = HistorialDeAccion.objects.filter(
        fecha_hora_accion__gte=inicio_del_dia,
        fecha_hora_accion__lt=inicio_del_dia + timedelta(days=1),
    ).select_related("usuario_que_actuo")
    return render(request, "panel/historial.html", {"acciones": acciones, "dia": dia})
