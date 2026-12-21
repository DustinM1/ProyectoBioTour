"""Revisar evaluaciones y respuestas antes de publicarlas (equipo B, Integrante 4 · regla 24).

La administradora sí ve las evaluaciones (regla 34), pero no las reservas ni los datos bancarios.
Una evaluación nueva queda "por revisar". Al publicarla, se ve en la ficha del lugar.
Al no publicarla, el motivo es obligatorio.
"""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalogos import opciones
from cuentas.avisos import crear_aviso
from cuentas.permisos import solo_administradora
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
    })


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
