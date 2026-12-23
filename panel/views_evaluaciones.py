from django.contrib import messages
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalogos import opciones
from cuentas.avisos import crear_aviso
from cuentas.permisos import solo_administradora
from gestion import calificacion
from reservas.models import Evaluacion

from .models import HistorialDeAccion

EV = opciones.EstadoEvaluacion
RE = opciones.EstadoRespuestaEmprendedor


@solo_administradora
def lista_evaluaciones(request):
    base = Evaluacion.objects.select_related('reserva__lugar', 'usuario_autor').prefetch_related('calificaciones__criterio_evaluacion')
    return render(request, 'panel/evaluaciones.html', {
        'evaluaciones': base.filter(estado_evaluacion=EV.POR_REVISAR).order_by('fecha_hora_evaluacion'),
        'respuestas': base.filter(estado_respuesta_emprendedor=RE.POR_REVISAR).order_by('fecha_hora_respuesta_emprendedor'),
        'recientes': base.exclude(estado_evaluacion=EV.POR_REVISAR).order_by('-fecha_hora_revision_evaluacion')[:20],
        'reportadas': base.filter(estado_evaluacion=EV.PUBLICADA, fecha_hora_reporte_evaluacion__isnull=False).filter(
            Q(fecha_hora_revision_evaluacion__isnull=True) | Q(fecha_hora_revision_evaluacion__lt=F('fecha_hora_reporte_evaluacion'))
        ).order_by('fecha_hora_reporte_evaluacion'),
    })


@solo_administradora
@require_POST
def revisar_reporte(request, id_evaluacion):
    evaluacion = get_object_or_404(Evaluacion, pk=id_evaluacion, estado_evaluacion=EV.PUBLICADA, fecha_hora_reporte_evaluacion__isnull=False)
    accion, motivo = request.POST.get('accion'), request.POST.get('motivo', '').strip()
    if accion not in ('mantener', 'retirar'):
        return redirect('panel:evaluaciones')
    if not motivo:
        messages.error(request, 'Escribe la respuesta para la pyme.')
        return redirect('panel:evaluaciones')
    if accion == 'retirar':
        evaluacion.estado_evaluacion = EV.RETIRADA_TRAS_REPORTE
        evaluacion.motivo_no_publicacion = motivo
    evaluacion.administradora_revision_evaluacion = request.user
    evaluacion.fecha_hora_revision_evaluacion = timezone.now()
    evaluacion.save()
    HistorialDeAccion.registrar(request.user, 'Retiró una evaluación reportada' if accion == 'retirar' else 'Mantuvo una evaluación reportada',
                                evaluacion, motivo, seccion='Evaluaciones')
    crear_aviso(evaluacion.reserva.lugar.emprendedor.usuario, 'reporte_resuelto',
                (f'BioTour retiró la evaluación que reportaste de {evaluacion.reserva.lugar}. {motivo}' if accion == 'retirar'
                 else f'BioTour revisó la evaluación que reportaste de {evaluacion.reserva.lugar} y se mantiene publicada. {motivo}'),
                lugar=evaluacion.reserva.lugar)
    messages.success(request, 'La evaluación se retiró.' if accion == 'retirar' else 'La evaluación se mantiene publicada.')
    return redirect('panel:evaluaciones')


@solo_administradora
@require_POST
def revisar_evaluacion(request, id_evaluacion):
    evaluacion = get_object_or_404(Evaluacion, pk=id_evaluacion, estado_evaluacion=EV.POR_REVISAR)
    accion, motivo = request.POST.get('accion'), request.POST.get('motivo', '').strip()
    if accion == 'publicar':
        evaluacion.estado_evaluacion = EV.PUBLICADA
    elif accion == 'no_publicar':
        if not motivo:
            messages.error(request, 'Para no publicar una evaluación, escribe el motivo.')
            return redirect('panel:evaluaciones')
        evaluacion.estado_evaluacion = EV.NO_PUBLICADA
        evaluacion.motivo_no_publicacion = motivo
    else:
        return redirect('panel:evaluaciones')
    evaluacion.administradora_revision_evaluacion = request.user
    evaluacion.fecha_hora_revision_evaluacion = timezone.now()
    evaluacion.save()
    HistorialDeAccion.registrar(request.user, 'Publicó una evaluación' if accion == 'publicar' else 'No publicó una evaluación',
                                evaluacion, motivo, seccion='Evaluaciones')
    if accion == 'publicar' and evaluacion.tipo_evaluacion == opciones.TipoEvaluacion.VIAJERO_A_LUGAR:
        crear_aviso(evaluacion.reserva.lugar.emprendedor.usuario, 'evaluacion_publicada',
                    f'Se publicó una evaluación de {evaluacion.reserva.lugar}. Puedes responderla desde "Evaluaciones".',
                    lugar=evaluacion.reserva.lugar)
        emprendedor = evaluacion.reserva.lugar.emprendedor
        resultado = calificacion.revisar_emprendedor(emprendedor, request.user)
        if resultado == calificacion.SUSPENDIDO:
            messages.warning(request, f'{emprendedor} quedó bajo 3,0 con 5 o más evaluaciones: sus lugares se suspendieron solos (regla 6).')
        elif resultado == calificacion.CERCA:
            messages.warning(request, f'{emprendedor} está cerca del mínimo de 3,0. Aparece en "Para hacer hoy".')
    messages.success(request, 'Evaluación publicada.' if accion == 'publicar' else 'La evaluación no se publicará.')
    return redirect('panel:evaluaciones')


@solo_administradora
@require_POST
def revisar_respuesta(request, id_evaluacion):
    evaluacion = get_object_or_404(Evaluacion, pk=id_evaluacion, estado_respuesta_emprendedor=RE.POR_REVISAR)
    accion, motivo = request.POST.get('accion'), request.POST.get('motivo', '').strip()
    if accion == 'publicar':
        evaluacion.estado_respuesta_emprendedor = RE.PUBLICADA
    elif accion == 'no_publicar':
        if not motivo:
            messages.error(request, 'Para no publicar una respuesta, escribe el motivo.')
            return redirect('panel:evaluaciones')
        evaluacion.estado_respuesta_emprendedor = RE.NO_PUBLICADA
        evaluacion.motivo_no_publicacion_respuesta = motivo
    else:
        return redirect('panel:evaluaciones')
    evaluacion.administradora_revision_respuesta = request.user
    evaluacion.fecha_hora_revision_respuesta = timezone.now()
    evaluacion.save()
    HistorialDeAccion.registrar(request.user, 'Revisó una respuesta del emprendedor', evaluacion, motivo, seccion='Evaluaciones')
    messages.success(request, 'Respuesta publicada.' if accion == 'publicar' else 'La respuesta no se publicará. El emprendedor verá el motivo.')
    return redirect('panel:evaluaciones')
