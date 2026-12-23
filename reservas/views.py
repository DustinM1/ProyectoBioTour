import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalogos import opciones
from cuentas.avisos import crear_aviso
from cuentas.decoradores import solo_viajeros
from fichas.models import LugarFavorito, LugarTuristico, ServicioRecreativo, UnidadReservable

from . import pago_mercado_pago, reglas, servicios
from .forms import (
    AdicionalesForm, CancelarForm, ComprobanteForm, EvaluacionForm, FechaActividadForm, FechasUnidadForm,
    RevisarForm, buscar_cupon,
)
from .models import CalificacionPorCriterio, ConfiguracionReservas, Evaluacion, Reserva
from config import archivos_privados

E = opciones.EstadoReserva
CLAVE = 'reserva_en_curso'
DIAS_RECORDAR = 3


def _reservables():
    return LugarTuristico.objects.visibles_en_portal().filter(reservas_habilitadas=True)


def _modalidad_reservable(tipo, pk):
    if tipo == 'u':
        modalidad = get_object_or_404(
            UnidadReservable.objects.select_related('lugar__politica_cancelacion', 'lugar__emprendedor'),
            pk=pk, unidad_activa=True, lugar__in=_reservables(),
        )
    else:
        modalidad = get_object_or_404(
            ServicioRecreativo.objects.select_related('lugar__politica_cancelacion', 'lugar__emprendedor'),
            pk=pk, servicio_recreativo_activo=True, lugar__in=_reservables(),
        )
    if not modalidad.lugar.emprendedor.puede_tener_reservas:
        raise Http404
    return modalidad


def _adicionales_disponibles(modalidad):
    if hasattr(modalidad, 'nombre_unidad'):
        return modalidad.lugar.servicios_para(unidad=modalidad, solo_pagados=True)
    return modalidad.lugar.servicios_para(actividad=modalidad, solo_pagados=True)


def _en_curso(request):
    guardado = request.session.get(CLAVE)
    if not guardado:
        return None
    try:
        modalidad = _modalidad_reservable(guardado['tipo'], guardado['id'])
    except Http404:
        request.session.pop(CLAVE, None)
        return None
    datos = {'modalidad': modalidad, 'tipo': guardado['tipo'], 'adultos': guardado['adultos'], 'ninos': guardado['ninos']}
    if guardado['tipo'] == 'u':
        datos['llegada'] = datetime.date.fromisoformat(guardado['llegada'])
        datos['salida'] = datetime.date.fromisoformat(guardado['salida'])
        datos['noches'] = reglas.cantidad_de_noches(datos['llegada'], datos['salida'])
    else:
        datos['fecha'] = datetime.date.fromisoformat(guardado['fecha'])
        datos['hora'] = datetime.time.fromisoformat(guardado['hora'])
        datos['hora_fin'] = modalidad.hora_termino(datos['hora'])
        datos['noches'] = 1
    disponibles = _adicionales_disponibles(modalidad)
    datos['adicionales'] = list(disponibles.filter(pk__in=guardado.get('adicionales', [])))
    datos['hay_adicionales'] = disponibles.exists()
    return datos


def _paso_1(request, tipo, pk):
    modalidad = _modalidad_reservable(tipo, pk)
    Formulario = FechasUnidadForm if tipo == 'u' else FechaActividadForm
    argumentos = {'unidad': modalidad} if tipo == 'u' else {'actividad': modalidad}
    inicial = {}
    if request.GET.get('llegada'):
        inicial['llegada' if tipo == 'u' else 'fecha'] = request.GET['llegada']
    if request.GET.get('salida') and tipo == 'u':
        inicial['salida'] = request.GET['salida']
    personas = request.GET.get('adultos') or request.GET.get('personas')
    if personas and personas.isdigit():
        inicial['adultos'] = int(personas)
        if request.GET.get('ninos', '').isdigit():
            inicial['ninos'] = int(request.GET['ninos'])
    guardado = request.session.get(CLAVE)
    if guardado and guardado.get('tipo') == tipo and guardado.get('id') == pk and not request.GET.get('llegada'):
        inicial = {k: guardado[k] for k in ('llegada', 'salida', 'fecha', 'hora', 'adultos', 'ninos') if k in guardado}
    form = Formulario(request.POST or None, initial=inicial, **argumentos)
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        nuevo = {'tipo': tipo, 'id': pk, 'adultos': d['adultos'], 'ninos': d['ninos'], 'adicionales': []}
        if tipo == 'u':
            nuevo.update(llegada=d['llegada'].isoformat(), salida=d['salida'].isoformat())
        else:
            nuevo.update(fecha=d['fecha'].isoformat(), hora=d['hora'].strftime('%H:%M'))
        request.session[CLAVE] = nuevo
        if _adicionales_disponibles(modalidad).exists():
            return redirect('reservas:paso_adicionales')
        return redirect('reservas:paso_revisar')
    return render(request, 'reservas/paso_1.html', {
        'form': form, 'modalidad': modalidad, 'lugar': modalidad.lugar, 'es_unidad': tipo == 'u',
    })


@solo_viajeros
def nueva_unidad(request, id_unidad):
    return _paso_1(request, 'u', id_unidad)


@solo_viajeros
def nueva_actividad(request, id_actividad):
    return _paso_1(request, 'a', id_actividad)


@solo_viajeros
def paso_adicionales(request):
    datos = _en_curso(request)
    if datos is None:
        messages.warning(request, 'Elige primero qué quieres reservar.')
        return redirect('portal:buscar')
    disponibles = _adicionales_disponibles(datos['modalidad'])
    form = AdicionalesForm(request.POST or None, disponibles=disponibles, initial={'adicionales': datos['adicionales']})
    if request.method == 'POST' and form.is_valid():
        guardado = request.session[CLAVE]
        guardado['adicionales'] = [s.pk for s in form.cleaned_data['adicionales']]
        request.session[CLAVE] = guardado
        return redirect('reservas:paso_revisar')
    personas = datos['adultos'] + datos['ninos']
    precios = [(s, reglas.subtotal_adicional(s, personas, datos['noches'])) for s in disponibles]
    return render(request, 'reservas/paso_2.html', {'form': form, 'datos': datos, 'lugar': datos['modalidad'].lugar, 'precios': dict(precios)})


@solo_viajeros
def paso_revisar(request):
    datos = _en_curso(request)
    if datos is None:
        messages.warning(request, 'Elige primero qué quieres reservar.')
        return redirect('portal:buscar')
    modalidad, lugar = datos['modalidad'], datos['modalidad'].lugar
    personas = datos['adultos'] + datos['ninos']
    form = RevisarForm(request.POST or None, initial={'cupon': request.session[CLAVE].get('cupon', '')})
    cupon, error_cupon = buscar_cupon(request.session[CLAVE].get('cupon'), modalidad)
    medios = pago_mercado_pago.medios_disponibles(lugar)
    if request.method == 'POST':
        if 'aplicar_cupon' in request.POST:
            guardado = request.session[CLAVE]
            guardado['cupon'] = request.POST.get('cupon', '').strip()
            request.session[CLAVE] = guardado
            cupon, error_cupon = buscar_cupon(guardado['cupon'], modalidad)
            if error_cupon:
                messages.error(request, error_cupon)
            elif cupon:
                messages.success(request, f'Cupón {cupon.codigo_cupon} aplicado.')
            return redirect('reservas:paso_revisar')
        escrito = request.POST.get('cupon', '').strip()
        if 'cupon' in request.POST and escrito.upper() != (request.session[CLAVE].get('cupon') or '').strip().upper():
            guardado = request.session[CLAVE]
            guardado['cupon'] = escrito
            request.session[CLAVE] = guardado
            cupon, error_cupon = buscar_cupon(escrito, modalidad)
            if error_cupon:
                messages.error(request, error_cupon)
            elif cupon:
                messages.info(request, f'Aplicamos el cupón {cupon.codigo_cupon}. Revisa el total nuevo y confirma tu reserva.')
            else:
                messages.info(request, 'Quitamos el cupón. Revisa el total y confirma tu reserva.')
            return redirect('reservas:paso_revisar')
        if request.session[CLAVE].get('cupon') and error_cupon:
            guardado = request.session[CLAVE]
            guardado['cupon'] = ''
            request.session[CLAVE] = guardado
            messages.error(request, f'{error_cupon} Quitamos el cupón: revisa el total y confirma de nuevo.')
            return redirect('reservas:paso_revisar')
        medio = request.POST.get('medio_pago') or (medios[0] if medios else '')
        if form.is_valid() and medio not in medios:
            messages.error(request, 'Elige cómo vas a pagar.')
        elif form.is_valid():
            try:
                reserva = servicios.crear_reserva(request.user.viajero, datos, datos['adicionales'], cupon, medio=medio)
            except servicios.NoSePuede as error:
                messages.error(request, str(error))
                return redirect('reservas:nueva_unidad' if datos['tipo'] == 'u' else 'reservas:nueva_actividad', modalidad.pk)
            request.session.pop(CLAVE, None)
            if reserva.estado_reserva == E.ACEPTADA:
                messages.success(request, f'Tu reserva {reserva.codigo_reserva} quedó confirmada. El descuento cubrió el total, así que no tienes que pagar nada.')
            elif reserva.es_mercado_pago:
                messages.success(request, f'Tu reserva {reserva.codigo_reserva} quedó guardada. Ahora págala con Mercado Pago.')
            else:
                messages.success(request, f'Tu reserva {reserva.codigo_reserva} quedó guardada. Ahora haz la transferencia y sube el comprobante.')
            return redirect('reservas:detalle', reserva.codigo_reserva)
    calculo = reglas.calcular_total(modalidad, personas, datos['noches'], datos['adicionales'], cupon, reglas.campanas_vigentes(lugar))
    configuracion = ConfiguracionReservas.obtener()
    return render(request, 'reservas/paso_3.html', {
        'form': form, 'datos': datos, 'lugar': lugar, 'calculo': calculo, 'cupon': cupon, 'error_cupon': error_cupon,
        'texto_plazo': configuracion.texto_plazo_pago, 'medios': medios,
        'cargo_tarjeta': pago_mercado_pago.cargo_por_tarjeta(calculo['total']),
        'porcentaje_tarjeta': configuracion.cargo_tarjeta_porcentaje, 'modo_mercado_pago': pago_mercado_pago.modo(),
        'medio_elegido': request.POST.get('medio_pago', medios[0] if medios else ''),
    })


@solo_viajeros
def mis_reservas(request):
    reservas = list(
        Reserva.objects.filter(viajero=request.user.viajero)
        .select_related('lugar', 'unidad_reservable', 'servicio_recreativo')
        .order_by('-fecha_hora_solicitud_reserva')
    )
    hoy = timezone.localdate()
    hace_poco = timezone.now() - datetime.timedelta(days=DIAS_RECORDAR)
    por_evaluar = [
        r for r in reservas if _puede_evaluar(r, hoy) and (
            r.estado_aviso_evaluacion == 'pendiente'
            or (r.estado_aviso_evaluacion == 'recordar_luego' and (r.fecha_hora_interaccion_aviso or hace_poco) <= hace_poco)
        )
    ]
    return render(request, 'reservas/mis_reservas.html', {'reservas': reservas, 'por_evaluar': por_evaluar})


def _reserva_visible(request, codigo):
    reserva = get_object_or_404(
        Reserva.objects.select_related(
            'lugar__emprendedor__usuario', 'viajero__usuario', 'unidad_reservable', 'servicio_recreativo',
            'politica_cancelacion_al_reservar',
        ),
        codigo_reserva=codigo,
    )
    usuario = request.user
    if usuario.es_viajero and reserva.viajero.usuario_id == usuario.pk:
        return reserva, 'viajero'
    if usuario.es_emprendedor and reserva.lugar.emprendedor.usuario_id == usuario.pk:
        return reserva, 'pyme'
    raise Http404


@login_required
def detalle(request, codigo):
    reserva, rol = _reserva_visible(request, codigo)
    from django.db.models import prefetch_related_objects
    prefetch_related_objects([reserva], 'comprobantes')
    hoy = timezone.localdate()
    adicionales = list(reserva.adicionales.select_related('servicio_complementario'))
    contexto = {
        'reserva': reserva, 'rol': rol, 'lugar': reserva.lugar, 'adicionales': adicionales,
        'precio_base': (reserva.precio_total_pesos - reserva.cargo_procesamiento_pesos + reserva.descuento_aplicado_pesos
                        - sum(a.subtotal_pesos for a in adicionales)),
        'puede_cancelar': servicios.puede_cancelar(reserva),
        'form_comprobante': ComprobanteForm() if rol == 'viajero' and reserva.espera_comprobante else None,
        'cuenta': reserva.datos_cuenta_bancaria_al_reservar or (reserva.lugar.cuenta_bancaria.como_datos() if reserva.lugar.cuenta_bancaria else None),
        'eventos': list(reserva.eventos.select_related('usuario_que_actuo')),
        'comprobantes': list(reserva.comprobantes.all()),
        'devolucion_por_confirmar': reserva.devolucion_por_confirmar,
        'reprogramacion': reserva.reprogramacion_pendiente,
        'modo_mercado_pago': pago_mercado_pago.modo(),
        'orden_mercado_pago': reserva.ordenes_pago.filter(modo_pago_mercado_pago=pago_mercado_pago.modo()).last() if reserva.es_mercado_pago else None,
        'puede_evaluar': rol == 'viajero' and _puede_evaluar(reserva, hoy) and not _ya_evaluo(reserva, opciones.TipoEvaluacion.VIAJERO_A_LUGAR),
        'evaluaciones': reserva.evaluaciones.all(),
    }
    if rol == 'pyme':
        from fichas.forms import DevolucionForm, MotivoForm
        terminado = servicios.servicio_terminado(reserva)
        from fichas.forms import ObservarPagoForm, ReprogramarForm
        contexto.update({
            'puede_aceptar': reserva.estado_reserva == E.PENDIENTE_CONFIRMACION,
            'form_observar': ObservarPagoForm(),
            'puede_reprogramar': servicios.puede_reprogramar(reserva),
            'form_reprogramar': ReprogramarForm(reserva=reserva, prefix='rp'),
            'puede_no_se_presento': reserva.estado_reserva == E.ACEPTADA and reglas.inicio_del_servicio(reserva) <= timezone.now(),
            'puede_devolver': reserva.devolucion_pendiente,
            'puede_evaluar_viajero': reserva.estado_reserva == E.ACEPTADA and terminado
            and not _ya_evaluo(reserva, opciones.TipoEvaluacion.EMPRENDEDOR_A_VIAJERO),
            'form_motivo': MotivoForm(), 'form_devolucion': DevolucionForm(),
            'form_evaluar_viajero': EvaluacionForm(con_criterios=False, prefix='ev'),
        })
    return render(request, 'reservas/detalle.html', contexto)


@login_required
def archivo_comprobante(request, codigo, id_comprobante):
    reserva, rol = _reserva_visible(request, codigo)
    comprobante = get_object_or_404(reserva.comprobantes, pk=id_comprobante)
    return archivos_privados.servir(comprobante.archivo_comprobante, f'comprobante-{reserva.codigo_reserva}-{comprobante.pk}')


@login_required
def archivo_devolucion(request, codigo):
    reserva, rol = _reserva_visible(request, codigo)
    return archivos_privados.servir(reserva.archivo_comprobante_devolucion, f'devolucion-{reserva.codigo_reserva}')


@solo_viajeros
@require_POST
def subir_comprobante(request, codigo):
    reserva, rol = _reserva_visible(request, codigo)
    form = ComprobanteForm(request.POST, request.FILES)
    if form.is_valid():
        try:
            servicios.subir_comprobante(reserva, form.cleaned_data['comprobante'], form.cleaned_data['numero_operacion'],
                                        form.cleaned_data['titular_transferencia'], request.user)
            messages.success(request, 'Recibimos tu comprobante. El lugar lo revisará y te avisaremos cuando acepte tu reserva.')
        except servicios.NoSePuede as error:
            messages.error(request, str(error))
    else:
        errores = [e for lista in form.errors.values() for e in lista]
        messages.error(request, ' '.join(errores) or 'Elige un archivo.')
    return redirect('reservas:detalle', codigo)


@solo_viajeros
@require_POST
def responder_reprogramacion(request, codigo):
    reserva, rol = _reserva_visible(request, codigo)
    accion = request.POST.get('accion')
    if accion not in ('aceptar', 'rechazar'):
        return redirect('reservas:detalle', codigo)
    try:
        if accion == 'aceptar':
            servicios.aceptar_reprogramacion(reserva, request.user)
            messages.success(request, 'Listo, tu reserva quedó con la nueva fecha. Le avisamos al lugar.')
        else:
            servicios.rechazar_reprogramacion(reserva, request.user)
            devolucion = ('se devuelve el 100 % a la tarjeta con que pagaste en Mercado Pago' if reserva.es_mercado_pago
                          else 'el lugar te devolverá el 100 %')
            messages.success(request, f'Rechazaste la nueva fecha. La reserva quedó cancelada y {devolucion}.')
    except servicios.NoSePuede as error:
        messages.error(request, str(error))
    return redirect('reservas:detalle', codigo)


@solo_viajeros
def cancelar(request, codigo):
    reserva, rol = _reserva_visible(request, codigo)
    if not servicios.puede_cancelar(reserva):
        messages.error(request, 'Esta reserva ya no se puede cancelar.')
        return redirect('reservas:detalle', codigo)
    pagada = reserva.estado_reserva != E.ESPERANDO_PAGO or reserva.estado_pago_mercado_pago == opciones.EstadoPagoMercadoPago.APROBADO
    if not pagada:
        porcentaje, monto = 0, 0
    else:
        porcentaje, monto = reglas.devolucion_por_cancelacion(reserva, opciones.QuienCancelaReserva.VIAJERO)
    form = CancelarForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            servicios.cancelar(reserva, opciones.QuienCancelaReserva.VIAJERO, request.user, form.cleaned_data['motivo'])
        except servicios.NoSePuede as error:
            messages.error(request, str(error))
            return redirect('reservas:detalle', codigo)
        monto_texto = f'{reserva.monto_devolucion_pesos:,}'.replace(',', '.')
        if reserva.monto_devolucion_pesos and reserva.es_mercado_pago:
            aviso = f' Se devuelven ${monto_texto} a la tarjeta con que pagaste en Mercado Pago.'
        elif reserva.devolucion_por_confirmar:
            aviso = f' El lugar revisará si le llegó tu transferencia; si llegó, te devolverá ${monto_texto}.'
        elif reserva.monto_devolucion_pesos:
            aviso = f' El lugar te devolverá ${monto_texto}.'
        else:
            aviso = ''
        messages.success(request, 'Tu reserva quedó cancelada.' + aviso)
        return redirect('reservas:detalle', codigo)
    return render(request, 'reservas/cancelar.html', {
        'reserva': reserva, 'form': form, 'porcentaje': porcentaje, 'monto': monto,
        'pagada': pagada,
    })


def _puede_evaluar(reserva, hoy=None):
    hoy = hoy or timezone.localdate()
    return (
        reserva.estado_reserva == E.ACEPTADA and servicios.servicio_terminado(reserva)
        and (reserva.fecha_limite_evaluacion is None or reserva.fecha_limite_evaluacion >= hoy)
    )


def _ya_evaluo(reserva, tipo):
    return reserva.evaluaciones.filter(tipo_evaluacion=tipo).exists()


@solo_viajeros
def evaluar(request, codigo):
    reserva, rol = _reserva_visible(request, codigo)
    if not _puede_evaluar(reserva) or _ya_evaluo(reserva, opciones.TipoEvaluacion.VIAJERO_A_LUGAR):
        messages.warning(request, 'Esta visita ya no se puede evaluar.')
        return redirect('reservas:detalle', codigo)
    form = EvaluacionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                evaluacion = Evaluacion.objects.create(
                    reserva=reserva, usuario_autor=request.user, tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
                    estrellas_generales=form.cleaned_data['estrellas'], texto_evaluacion=form.cleaned_data['texto'] or None,
                    estado_evaluacion=opciones.EstadoEvaluacion.POR_REVISAR,
                )
                for criterio, estrellas in form.respuestas_criterios():
                    CalificacionPorCriterio.objects.create(evaluacion=evaluacion, criterio_evaluacion=criterio, estrellas_criterio=estrellas)
                reserva.estado_aviso_evaluacion = opciones.EstadoAvisoEvaluacion.RESPONDIDO
                reserva.fecha_hora_interaccion_aviso = timezone.now()
                reserva.save(update_fields=['estado_aviso_evaluacion', 'fecha_hora_interaccion_aviso'])
        except IntegrityError:
            messages.info(request, 'Tu evaluación ya estaba guardada. ¡Gracias!')
            return redirect('reservas:mis_reservas')
        crear_aviso(reserva.lugar.emprendedor.usuario, 'evaluacion_recibida',
                    f'Un viajero evaluó su visita a {reserva.lugar}. Se publicará cuando BioTour la revise.',
                    reserva=reserva, lugar=reserva.lugar)
        messages.success(request, '¡Gracias por tu evaluación! La publicaremos después de revisarla.')
        return redirect('reservas:mis_reservas')
    return render(request, 'reservas/evaluar.html', {'reserva': reserva, 'form': form})


@solo_viajeros
@require_POST
def aviso_evaluacion(request, codigo):
    reserva, rol = _reserva_visible(request, codigo)
    accion = request.POST.get('accion')
    if accion in ('recordar_luego', 'descartado'):
        reserva.estado_aviso_evaluacion = accion
        reserva.fecha_hora_interaccion_aviso = timezone.now()
        reserva.save(update_fields=['estado_aviso_evaluacion', 'fecha_hora_interaccion_aviso'])
        messages.success(request, f'Te lo recordaremos en {DIAS_RECORDAR} días.' if accion == 'recordar_luego' else 'Listo, no te lo volveremos a pedir.')
    return redirect('reservas:mis_reservas')


@solo_viajeros
def mis_favoritos(request):
    from portal.views import _con_plan_vigente, _datos_tarjeta, _lugares_visibles
    orden = list(request.user.viajero.favoritos.order_by('-fecha_hora_guardado').values_list('lugar_id', flat=True))
    visibles = {l.pk: l for l in _con_plan_vigente(_lugares_visibles().filter(pk__in=orden))}
    lugares = [_datos_tarjeta(visibles[pk]) for pk in orden if pk in visibles]
    return render(request, 'reservas/mis_favoritos.html', {'lugares': lugares})


@solo_viajeros
@require_POST
def favorito(request, id_lugar):
    lugar = get_object_or_404(LugarTuristico.objects.visibles_en_portal(), pk=id_lugar)
    viajero = request.user.viajero
    existente = LugarFavorito.objects.filter(viajero=viajero, lugar=lugar).first()
    if existente:
        existente.delete()
        messages.success(request, f'Quitaste {lugar} de tus favoritos.')
    else:
        LugarFavorito.objects.get_or_create(viajero=viajero, lugar=lugar)
        messages.success(request, f'Guardaste {lugar} en tus favoritos.')
    return redirect('portal:ficha_lugar', lugar.pk)


def _reserva_del_viajero(request, codigo):
    return get_object_or_404(Reserva, codigo_reserva=codigo, viajero__usuario=request.user)


@solo_viajeros
@require_POST
def pagar_mercado_pago(request, codigo):
    from pagos import mercado_pago
    reserva = _reserva_del_viajero(request, codigo)
    try:
        return redirect(pago_mercado_pago.iniciar_pago(reserva))
    except (pago_mercado_pago.NoSePuedePagar, mercado_pago.ErrorMercadoPago) as error:
        messages.error(request, str(error))
        return redirect('reservas:detalle', codigo)


@solo_viajeros
def pago_simulado(request, codigo):
    reserva = _reserva_del_viajero(request, codigo)
    if pago_mercado_pago.modo() != 'demo':
        messages.info(request, 'El pago simulado ya no está disponible porque BioTour usa el ambiente de prueba de Mercado Pago. '
                               'Presiona "Pagar con Mercado Pago" para pagar con la tarjeta de prueba.')
        return redirect('reservas:detalle', codigo)
    orden = reserva.ordenes_pago.filter(modo_pago_mercado_pago='demo').last()
    if orden is None or not reserva.espera_pago_mercado_pago:
        return redirect('reservas:detalle', codigo)
    if request.method == 'POST':
        resultado = request.POST.get('resultado')
        if resultado not in ('aprobado', 'rechazado'):
            return redirect('reservas:pago_simulado', codigo)
        try:
            if pago_mercado_pago.pago_simulado(reserva, resultado == 'aprobado'):
                messages.success(request, 'Pago simulado aprobado. Tu reserva está confirmada (no se movió dinero).')
            else:
                messages.error(request, 'Simulaste un pago rechazado. Puedes intentarlo de nuevo antes de que venza el plazo.')
        except pago_mercado_pago.NoSePuedePagar as error:
            messages.error(request, str(error))
        return redirect('reservas:detalle', codigo)
    return render(request, 'reservas/pago_simulado.html', {'reserva': reserva, 'orden': orden})


@solo_viajeros
def retorno_mercado_pago(request, codigo):
    from pagos import mercado_pago
    reserva = _reserva_del_viajero(request, codigo)
    orden = reserva.ordenes_pago.filter(modo_pago_mercado_pago='test', id_orden_mercado_pago__isnull=False).last()
    if pago_mercado_pago.modo() == 'test' and orden:
        try:
            pago_mercado_pago.conciliar(orden)
        except mercado_pago.ErrorMercadoPago:
            messages.warning(request, 'Todavía no se pudo confirmar el pago. Usa "Ya pagué, revisar el pago".')
    return redirect('reservas:detalle', codigo)


@solo_viajeros
@require_POST
def consultar_mercado_pago(request, codigo):
    from pagos import mercado_pago
    reserva = _reserva_del_viajero(request, codigo)
    orden = reserva.ordenes_pago.filter(modo_pago_mercado_pago='test', id_orden_mercado_pago__isnull=False).last()
    if pago_mercado_pago.modo() != 'test' or orden is None:
        messages.info(request, 'Todavía no hay un pago de Mercado Pago para revisar.')
        return redirect('reservas:detalle', codigo)
    try:
        resultado = pago_mercado_pago.conciliar(orden)
        if resultado == 'aprobado':
            messages.success(request, 'Mercado Pago confirmó tu pago. Tu reserva está confirmada.')
        elif resultado == 'ya_registrado':
            messages.info(request, 'Este pago ya estaba registrado. Mira el estado de tu reserva más abajo.')
        elif resultado == 'fuera_de_plazo':
            messages.warning(request, 'Mercado Pago aprobó el pago, pero la reserva ya no estaba vigente. BioTour te va a devolver el dinero.')
        elif resultado == 'rechazado':
            messages.error(request, 'Mercado Pago no aprobó el pago. Puedes intentarlo de nuevo.')
        else:
            messages.info(request, 'El pago todavía no está acreditado. Revisa de nuevo en un momento.')
    except mercado_pago.ErrorMercadoPago as error:
        messages.error(request, str(error))
    return redirect('reservas:detalle', codigo)
