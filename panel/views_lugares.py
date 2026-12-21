"""Panel · lugares, sanciones, solicitudes para volver a publicarse y políticas de cancelación (20 dic).

Antes esto solo se podía hacer en el administrador de Django. Reglas que se cumplen aquí:
- Regla 34: la administradora no ve reservas ni cuentas bancarias, y no edita las fichas de las pymes.
  Sí marca "verificado en persona" (lo ve en la visita) y aplica sanciones.
- Sanciones (base v11): penalización → bajado_por_penalizacion; baja calificación → suspendido_por_calificacion;
  falta de pago → suspendido_por_falta_de_pago. Se avisa a la pyme.
- Reincorporación: la pyme la pide al menos 30 días después (salvo revisión por error). Se responde en
  10 días hábiles. Si se aprueba, el lugar vuelve a publicarse con 90 días de seguimiento.
- Regla 25: una política ya usada en reservas no se edita; se crea otra y la anterior se desactiva.
"""
import datetime

from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalogos import opciones
from catalogos.models import PoliticaCancelacion, TramoPoliticaCancelacion
from cuentas.avisos import crear_aviso
from cuentas.permisos import solo_administradora
from fichas.models import LugarTuristico
from gestion.models import SancionDeLugar, SolicitudReincorporacion

from .forms_listas import FormularioMotivo, FormularioPolitica, FormularioSancion, TramosFormset
from .models import HistorialDeAccion

L = opciones.EstadoLugar
ESTADO_POR_SANCION = {
    opciones.TipoSancionLugar.PENALIZACION: L.BAJADO_POR_PENALIZACION,
    opciones.TipoSancionLugar.BAJA_CALIFICACION: L.SUSPENDIDO_POR_CALIFICACION,
    opciones.TipoSancionLugar.FALTA_DE_PAGO: L.SUSPENDIDO_POR_FALTA_DE_PAGO,
}
DIAS_ANTES_DE_PEDIR = 30
DIAS_HABILES_PARA_RESPONDER = 10
DIAS_SEGUIMIENTO = 90


def sancion_vigente(lugar):
    ahora = timezone.now()
    return lugar.sanciones.filter(fecha_hora_inicio_sancion__lte=ahora).filter(
        Q(fecha_hora_fin_sancion__isnull=True) | Q(fecha_hora_fin_sancion__gt=ahora)
    ).order_by('-fecha_hora_inicio_sancion').first()


def sumar_dias_habiles(fecha, dias):
    while dias:
        fecha += datetime.timedelta(days=1)
        if fecha.weekday() < 5:
            dias -= 1
    return fecha


# ---------------------------------------------------------------------------
# Lugares
# ---------------------------------------------------------------------------

@solo_administradora
def lista_lugares(request):
    lugares = LugarTuristico.objects.select_related('emprendedor', 'comuna').order_by('nombre_lugar')
    estado, buscar = request.GET.get('estado', ''), request.GET.get('buscar', '').strip()
    if estado in L.values:
        lugares = lugares.filter(estado_lugar=estado)
    if buscar:
        lugares = lugares.filter(Q(nombre_lugar__icontains=buscar) | Q(emprendedor__nombre_emprendimiento__icontains=buscar))
    con_solicitud = request.GET.get('solicitud') == '1'
    if con_solicitud:
        lugares = lugares.filter(sanciones__solicitudes_reincorporacion__estado_solicitud='pendiente').distinct()
    return render(request, 'panel/lugares/lista.html', {
        'lugares': lugares, 'estados': L.choices, 'estado': estado, 'buscar': buscar, 'con_solicitud': con_solicitud,
        'solicitudes': SolicitudReincorporacion.objects.filter(estado_solicitud='pendiente').count(),
    })


@solo_administradora
def detalle_lugar(request, id_lugar):
    lugar = get_object_or_404(LugarTuristico.objects.select_related('emprendedor', 'comuna', 'politica_cancelacion'), pk=id_lugar)
    promedio, total = lugar.calificacion_biotour()
    return render(request, 'panel/lugares/detalle.html', {
        'lugar': lugar, 'promedio': promedio, 'total_evaluaciones': total,
        'sancion': sancion_vigente(lugar),
        'sanciones': lugar.sanciones.order_by('-fecha_hora_inicio_sancion'),
        'solicitudes': SolicitudReincorporacion.objects.filter(sancion__lugar=lugar).prefetch_related('archivos').order_by('-fecha_hora_solicitud_reincorporacion'),
        'form_sancion': FormularioSancion(), 'form_motivo': FormularioMotivo(),
    })


@solo_administradora
@require_POST
def verificar_lugar(request, id_lugar):
    lugar = get_object_or_404(LugarTuristico, pk=id_lugar)
    lugar.verificado_en_visita = not lugar.verificado_en_visita
    lugar.save(update_fields=['verificado_en_visita'])
    HistorialDeAccion.registrar(request.user, 'Marcó verificado en persona' if lugar.verificado_en_visita else 'Quitó verificado en persona',
                                lugar, seccion='Lugares')
    messages.success(request, 'El lugar ahora dice "Verificado en persona por BioTour".' if lugar.verificado_en_visita else 'Se quitó "Verificado en persona".')
    return redirect('panel:detalle_lugar', lugar.pk)


@solo_administradora
@require_POST
def sancionar(request, id_lugar):
    lugar = get_object_or_404(LugarTuristico, pk=id_lugar)
    form = FormularioSancion(request.POST)
    if not form.is_valid():
        messages.error(request, 'Revisa la sanción: ' + ' '.join(e for errores in form.errors.values() for e in errores))
        return redirect('panel:detalle_lugar', lugar.pk)
    if sancion_vigente(lugar):
        messages.error(request, 'Este lugar ya tiene una sanción vigente. Levántala antes de aplicar otra.')
        return redirect('panel:detalle_lugar', lugar.pk)
    datos = form.cleaned_data
    with transaction.atomic():
        sancion = SancionDeLugar.objects.create(
            lugar=lugar, tipo_sancion=datos['tipo_sancion'], motivo_sancion=datos['motivo'],
            fecha_hora_inicio_sancion=timezone.now(), fecha_hora_fin_sancion=datos['hasta'], administradora=request.user,
        )
        lugar.estado_lugar = ESTADO_POR_SANCION[datos['tipo_sancion']]
        lugar.save(update_fields=['estado_lugar'])
        HistorialDeAccion.registrar(request.user, f'Sancionó un lugar ({sancion.get_tipo_sancion_display()})', sancion, datos['motivo'], seccion='Lugares')
    crear_aviso(lugar.emprendedor.usuario, 'lugar_sancionado',
                f'{lugar} dejó de aparecer en BioTour: {sancion.get_tipo_sancion_display()}. Motivo: {datos["motivo"]}. '
                'Las reservas ya aceptadas se cumplen.', lugar=lugar)
    messages.success(request, 'La sanción quedó aplicada y el lugar ya no aparece en el portal. Le avisamos a la pyme.')
    return redirect('panel:detalle_lugar', lugar.pk)


@solo_administradora
@require_POST
def levantar_sancion(request, id_lugar):
    lugar = get_object_or_404(LugarTuristico, pk=id_lugar)
    sancion = sancion_vigente(lugar)
    form = FormularioMotivo(request.POST)
    if sancion is None or not form.is_valid():
        messages.error(request, 'Escribe el motivo para levantar la sanción.' if sancion else 'Este lugar no tiene una sanción vigente.')
        return redirect('panel:detalle_lugar', lugar.pk)
    _levantar(request.user, lugar, sancion, form.cleaned_data['motivo'])
    messages.success(request, 'La sanción se levantó y el lugar volvió a publicarse.')
    return redirect('panel:detalle_lugar', lugar.pk)


def _levantar(usuario, lugar, sancion, motivo):
    with transaction.atomic():
        sancion.fecha_hora_fin_sancion = timezone.now()
        sancion.save(update_fields=['fecha_hora_fin_sancion'])
        lugar.estado_lugar = L.PUBLICADO
        lugar.save(update_fields=['estado_lugar'])
        HistorialDeAccion.registrar(usuario, 'Levantó una sanción', sancion, motivo, seccion='Lugares')
    crear_aviso(lugar.emprendedor.usuario, 'sancion_levantada', f'{lugar} vuelve a aparecer en BioTour. {motivo}', lugar=lugar)


@solo_administradora
@require_POST
def responder_solicitud(request, id_solicitud):
    solicitud = get_object_or_404(SolicitudReincorporacion.objects.select_related('sancion__lugar__emprendedor__usuario'),
                                  pk=id_solicitud, estado_solicitud='pendiente')
    lugar = solicitud.sancion.lugar
    accion, motivo = request.POST.get('accion'), request.POST.get('motivo', '').strip()
    if not motivo:
        messages.error(request, 'Escribe la respuesta para la pyme.')
        return redirect('panel:detalle_lugar', lugar.pk)
    solicitud.motivo_respuesta_solicitud = motivo
    solicitud.administradora = request.user
    solicitud.fecha_hora_respuesta_solicitud = timezone.now()
    if accion == 'aprobar':
        solicitud.estado_solicitud = opciones.EstadoSolicitudReincorporacion.APROBADA
        solicitud.fecha_fin_seguimiento = timezone.localdate() + datetime.timedelta(days=DIAS_SEGUIMIENTO)
        solicitud.save()
        _levantar(request.user, lugar, solicitud.sancion, f'Solicitud aprobada: {motivo}')
        messages.success(request, f'Aprobada. El lugar vuelve a publicarse, con seguimiento hasta el {solicitud.fecha_fin_seguimiento:%d-%m-%Y}.')
    else:
        solicitud.estado_solicitud = opciones.EstadoSolicitudReincorporacion.RECHAZADA
        solicitud.save()
        crear_aviso(lugar.emprendedor.usuario, 'reincorporacion_rechazada',
                    f'Tu solicitud para volver a publicar {lugar} no se aprobó. {motivo}', lugar=lugar)
        HistorialDeAccion.registrar(request.user, 'Rechazó una solicitud para volver a publicarse', solicitud, motivo, seccion='Lugares')
        messages.success(request, 'La solicitud quedó rechazada. Le avisamos a la pyme.')
    return redirect('panel:detalle_lugar', lugar.pk)


# ---------------------------------------------------------------------------
# Políticas de cancelación
# ---------------------------------------------------------------------------

@solo_administradora
def lista_politicas(request):
    from reservas.models import Reserva
    usos = dict(Reserva.objects.values_list('politica_cancelacion_al_reservar').annotate(n=Count('id_reserva')))
    politicas = list(PoliticaCancelacion.objects.prefetch_related('tramos').annotate(lugares_que_usan=Count('lugares', distinct=True)))
    for p in politicas:
        p.usos = usos.get(p.pk, 0)
    return render(request, 'panel/politicas/lista.html', {'politicas': politicas})


@solo_administradora
def editar_politica(request, id_politica=None):
    politica = get_object_or_404(PoliticaCancelacion, pk=id_politica) if id_politica else None
    from reservas.models import Reserva
    usada = bool(politica and Reserva.objects.filter(politica_cancelacion_al_reservar=politica).exists())
    form = FormularioPolitica(request.POST or None, instance=politica)
    inicial = [{'dias': t.horas_minimas_anticipacion // 24, 'porcentaje': t.porcentaje_devolucion} for t in politica.tramos.all()] if politica else [
        {'dias': 5, 'porcentaje': 100}, {'dias': 1, 'porcentaje': 50}, {'dias': 0, 'porcentaje': 0}]
    # Con POST no se pasa 'initial': si no, un tramo igual al de ejemplo (ej.: 0 días, 0 %) se tomaría como vacío.
    tramos = TramosFormset(request.POST, prefix='tramo') if request.method == 'POST' else TramosFormset(initial=inicial, prefix='tramo')
    if request.method == 'POST':
        if usada:
            # Regla 25: los tramos de una política usada no cambian. Solo se puede activar o desactivar.
            politica.politica_activa = request.POST.get('politica_activa') == 'on'
            politica.save(update_fields=['politica_activa'])
            messages.success(request, 'Guardado. Los tramos no cambian porque esta política ya se usó en reservas.')
            return redirect('panel:politicas')
        if form.is_valid() and tramos.is_valid():
            filas = [(f.cleaned_data['dias'], f.cleaned_data['porcentaje']) for f in tramos
                     if f.cleaned_data and f.cleaned_data.get('dias') is not None and f.cleaned_data.get('porcentaje') is not None]
            dias = [d for d, _ in filas]
            if not filas:
                messages.error(request, 'Escribe al menos un tramo.')
            elif len(set(dias)) != len(dias):
                messages.error(request, 'Hay dos tramos con los mismos días. Cada tramo necesita días distintos.')
            elif 0 not in dias:
                messages.error(request, 'Agrega un tramo de 0 días: dice cuánto se devuelve con menos tiempo.')
            else:
                with transaction.atomic():
                    politica = form.save()
                    politica.tramos.all().delete()
                    for d, porcentaje in filas:
                        TramoPoliticaCancelacion.objects.create(politica_cancelacion=politica, horas_minimas_anticipacion=d * 24,
                                                                porcentaje_devolucion=porcentaje)
                    HistorialDeAccion.registrar(request.user, 'Guardó una política de cancelación', politica, seccion='Políticas')
                messages.success(request, f'La política {politica} quedó guardada.')
                return redirect('panel:politicas')
    return render(request, 'panel/politicas/editar.html', {'form': form, 'tramos': tramos, 'politica': politica, 'usada': usada})


def levantar_sanciones_vencidas():
    """Sanciones con fecha de fin que ya pasó: el lugar vuelve a publicarse (regla general 5)."""
    ahora = timezone.now()
    total = 0
    for sancion in SancionDeLugar.objects.filter(fecha_hora_fin_sancion__lte=ahora).select_related('lugar'):
        lugar = sancion.lugar
        if lugar.estado_lugar == ESTADO_POR_SANCION.get(sancion.tipo_sancion) and sancion_vigente(lugar) is None:
            lugar.estado_lugar = L.PUBLICADO
            lugar.save(update_fields=['estado_lugar'])
            crear_aviso(lugar.emprendedor.usuario, 'sancion_terminada', f'Terminó la sanción de {lugar}. Ya aparece de nuevo en BioTour.', lugar=lugar)
            total += 1
    return total
