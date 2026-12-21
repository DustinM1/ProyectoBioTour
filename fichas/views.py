"""
PANEL DEL EMPRENDEDOR (equipo B).

- Integrante 2: ficha del lugar en 5 pasos (datos, unidades, actividades, adicionales, política y pago),
  fotos, activar y pausar sin borrar (regla 1), publicar o pausar el lugar y habilitar reservas (reglas 16 y 23).
- Integrante 4: reservas recibidas (aceptar, cancelar, no se presentó, devolución), cerrar fechas,
  calendario del mes, evaluar al viajero y responder evaluaciones.

Toda vista revisa que el lugar o la reserva sea de ESTE emprendedor (_mi_lugar, _mi_reserva).
"""
import calendar
import datetime

from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalogos import opciones
from cuentas.decoradores import solo_emprendedores
from cuentas.avisos import crear_aviso
from reservas import plazos, servicios

from . import promociones
from reservas.forms import EvaluacionForm, RespuestaForm
from reservas.models import Evaluacion, Reserva
from reservas.reglas import ESTADOS_QUE_OCUPAN

from .forms import (
    ActividadForm, AdicionalForm, BloqueoForm, DevolucionForm, FotoForm, LugarForm, MotivoForm, ObservarPagoForm, PoliticaYPagoForm,
    ReprogramarForm,
    SolicitudVolverForm, UnidadForm,
)
from .models import (
    CategoriaDelLugar, FechaBloqueada, FotoDelLugar, LugarTuristico, ServicioComplementario,
    ServicioComplementarioCompatible, ServicioRecreativo, UnidadReservable,
)

E = opciones.EstadoReserva
L = opciones.EstadoLugar
ESTADOS_QUE_LA_PYME_PUEDE_CAMBIAR = (L.BORRADOR, L.PUBLICADO, L.PAUSADO_POR_PYME)


def _emprendedor(request):
    emprendedor = getattr(request.user, 'emprendedor', None)
    if emprendedor is None:
        raise Http404
    return emprendedor


def _mi_lugar(request, id_lugar):
    return get_object_or_404(LugarTuristico, pk=id_lugar, emprendedor=_emprendedor(request))


def _mi_reserva(request, codigo):
    return get_object_or_404(
        Reserva.objects.select_related('lugar', 'viajero__usuario', 'unidad_reservable', 'servicio_recreativo'),
        codigo_reserva=codigo, lugar__emprendedor=_emprendedor(request),
    )


def requisitos_publicar(lugar):
    """Lo que falta para publicar el lugar, en palabras. Lista vacía = se puede publicar."""
    faltan = []
    if not lugar.descripcion_lugar:
        faltan.append('Escribe la descripción del lugar (paso 1).')
    if not lugar.fotos.exists():
        faltan.append('Sube al menos una foto.')
    emprendedor = lugar.emprendedor
    if not emprendedor.esta_formalizado and not (lugar.whatsapp_lugar or lugar.telefono_lugar):
        # Solo publicidad: el viajero contacta directo a la pyme, no a BioTour (regla 17)
        faltan.append('Escribe el teléfono o el WhatsApp del lugar (paso 1). Sin reservas por la página, es la única forma en que los viajeros te contactan.')
    if not emprendedor.esta_formalizado and not emprendedor.publicidad_autorizada:
        faltan.append('BioTour todavía no autoriza la publicidad de tu pyme. Escríbenos por WhatsApp.')
    elif not emprendedor.esta_formalizado:
        from reservas.models import ConfiguracionReservas
        if not ConfiguracionReservas.obtener().publicaciones_informativas_habilitadas:
            faltan.append('Por ahora BioTour no está publicando pymes sin formalizar. Escríbenos por WhatsApp para formalizarte con BioTour Emprende.')
    if not emprendedor.acceso_vigente:
        faltan.append('Tu plan no está vigente. Revisa "Mi plan".')
    return faltan


def requisitos_reservas(lugar):
    """Reglas 16 y 23: lo que falta para recibir reservas por la página."""
    faltan = []
    emprendedor = lugar.emprendedor
    if not emprendedor.cumple_requisitos_reservas:
        faltan.append('Tu pyme todavía no cumple los requisitos para recibir reservas (formalización, revisión en el SII y permisos). BioTour lo revisa.')
    if not emprendedor.acceso_vigente:
        faltan.append('Tu plan no está vigente.')
    if not lugar.politica_cancelacion_id:
        faltan.append('Elige una política de cancelación (paso 5).')
    if not lugar.datos_bancarios_completos and not emprendedor.pago_tarjeta_autorizado:
        faltan.append('Completa los datos de tu cuenta para las transferencias (paso 5).')
    if not lugar.unidades.filter(unidad_activa=True).exists() and not lugar.actividades.filter(servicio_recreativo_activo=True).exists():
        faltan.append('Agrega al menos una cabaña, espacio o actividad activa (pasos 2 y 3).')
    return faltan


def _pasos(lugar):
    """Estado de los 5 pasos de la ficha, para la barra de pasos."""
    return [
        {'n': 1, 'nombre': 'Datos del lugar', 'url': 'fichas:lugar_editar', 'listo': bool(lugar.descripcion_lugar)},
        {'n': 2, 'nombre': 'Cabañas y espacios', 'url': 'fichas:unidades', 'listo': lugar.unidades.exists()},
        {'n': 3, 'nombre': 'Actividades', 'url': 'fichas:actividades', 'listo': lugar.actividades.exists()},
        {'n': 4, 'nombre': 'Servicios y adicionales', 'url': 'fichas:adicionales', 'listo': lugar.servicios_complementarios.exists()},
        {'n': 5, 'nombre': 'Cancelación, pago y publicar', 'url': 'fichas:politica', 'listo': lugar.estado_lugar == L.PUBLICADO},
    ]


def _render_paso(request, plantilla, lugar, paso, contexto):
    contexto.update({'lugar': lugar, 'pasos': _pasos(lugar), 'paso_actual': paso})
    return render(request, plantilla, contexto)


# ---------------------------------------------------------------------------
# Inicio del panel
# ---------------------------------------------------------------------------

@solo_emprendedores
def panel(request):
    emprendedor = _emprendedor(request)
    lugares = list(emprendedor.lugares.select_related('comuna', 'politica_cancelacion').prefetch_related('unidades', 'actividades', 'fotos'))
    for lugar in lugares:
        lugar.pasos = _pasos(lugar)
        lugar.faltan_publicar = requisitos_publicar(lugar)
    reservas = Reserva.objects.filter(lugar__emprendedor=emprendedor).select_related('viajero', 'unidad_reservable', 'servicio_recreativo', 'lugar')
    hoy = timezone.localdate()
    # Plazos de los términos para prestadores (punto 12): revisar comprobantes y devolver en 3 días hábiles
    por_confirmar = list(reservas.filter(estado_reserva=E.PENDIENTE_CONFIRMACION))
    for r in por_confirmar:
        r.horas_esperando = plazos.horas_esperando_comprobante(r)
    devoluciones = list(reservas.filter(estado_reserva=E.CANCELADA, monto_devolucion_pesos__gt=0, fecha_hora_devolucion__isnull=True))
    for r in devoluciones:
        r.texto_plazo, r.urgencia = plazos.texto_plazo_devolucion(r, hoy)
    from .calidad import calificacion_de, estado_de_permanencia
    promedio, total_evaluaciones, _ = calificacion_de(emprendedor)
    return render(request, 'fichas/panel.html', {
        'emprendedor': emprendedor,
        'lugares': lugares,
        'promedio': promedio, 'total_evaluaciones': total_evaluaciones,
        'permanencia': estado_de_permanencia(promedio, total_evaluaciones),
        'por_confirmar': por_confirmar,
        'devoluciones': devoluciones,
        'esperando_viajero': reservas.filter(estado_reserva=E.PAGO_OBSERVADO),
        'promociones_pendientes': promociones.pendientes(emprendedor),
        'reprogramaciones': reservas.filter(reprogramaciones__estado_reprogramacion=opciones.EstadoReprogramacion.PENDIENTE).distinct(),
        'proximas': reservas.filter(estado_reserva=E.ACEPTADA).filter(
            Q(fecha_llegada__gte=hoy) | Q(fecha_actividad__gte=hoy),
        ).order_by('fecha_llegada', 'fecha_actividad')[:5],
        'evaluaciones_sin_responder': Evaluacion.objects.filter(
            reserva__lugar__emprendedor=emprendedor, tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
            estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA, respuesta_emprendedor__isnull=True,
        ).count(),
    })


# ---------------------------------------------------------------------------
# Paso 1: datos del lugar
# ---------------------------------------------------------------------------

def _guardar_categorias(lugar, categorias):
    actuales = set(lugar.categorias_del_lugar.values_list('categoria_id', flat=True))
    nuevas = {c.pk for c in categorias}
    lugar.categorias_del_lugar.filter(categoria_id__in=actuales - nuevas).delete()
    for categoria in categorias:
        if categoria.pk not in actuales:
            CategoriaDelLugar.objects.create(lugar=lugar, categoria=categoria)


@solo_emprendedores
def lugar_nuevo(request):
    emprendedor = _emprendedor(request)
    form = LugarForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            lugar = form.save(commit=False)
            lugar.emprendedor = emprendedor
            lugar.estado_lugar = L.BORRADOR
            lugar.save()
            _guardar_categorias(lugar, form.cleaned_data['categorias'])
        messages.success(request, 'Tu lugar quedó guardado como borrador. Sigue con el paso 2.')
        return redirect('fichas:unidades', lugar.pk)
    return render(request, 'fichas/lugar_form.html', {'form': form, 'pasos': None, 'paso_actual': 1, 'lugar': None})


@solo_emprendedores
def lugar_editar(request, id_lugar):
    lugar = _mi_lugar(request, id_lugar)
    form = LugarForm(request.POST or None, instance=lugar)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            form.save()
            _guardar_categorias(lugar, form.cleaned_data['categorias'])
        messages.success(request, 'Los datos del lugar quedaron guardados.')
        return redirect('fichas:unidades', lugar.pk)
    return _render_paso(request, 'fichas/lugar_form.html', lugar, 1, {'form': form})


# ---------------------------------------------------------------------------
# Pasos 2, 3 y 4: listas con agregar, editar y activar/pausar (nunca borrar, regla 1)
# ---------------------------------------------------------------------------

@solo_emprendedores
def unidades(request, id_lugar):
    lugar = _mi_lugar(request, id_lugar)
    return _render_paso(request, 'fichas/unidades.html', lugar, 2, {'items': lugar.unidades.select_related('tipo_servicio').order_by('-unidad_activa', 'nombre_unidad')})


@solo_emprendedores
def unidad_form(request, id_lugar, id_unidad=None):
    lugar = _mi_lugar(request, id_lugar)
    unidad = get_object_or_404(UnidadReservable, pk=id_unidad, lugar=lugar) if id_unidad else None
    form = UnidadForm(request.POST or None, instance=unidad)
    if request.method == 'POST' and form.is_valid():
        nueva = form.save(commit=False)
        nueva.lugar = lugar
        nueva.save()
        messages.success(request, f'"{nueva.nombre_unidad}" quedó guardada.')
        return redirect('fichas:unidades', lugar.pk)
    return _render_paso(request, 'fichas/item_form.html', lugar, 2, {
        'form': form, 'titulo': f'Editar {unidad.nombre_unidad}' if unidad else 'Agregar una cabaña o espacio',
        'volver': 'fichas:unidades',
    })


@solo_emprendedores
@require_POST
def unidad_activar(request, id_lugar, id_unidad):
    lugar = _mi_lugar(request, id_lugar)
    unidad = get_object_or_404(UnidadReservable, pk=id_unidad, lugar=lugar)
    unidad.unidad_activa = not unidad.unidad_activa
    unidad.save(update_fields=['unidad_activa'])
    messages.success(request, f'"{unidad.nombre_unidad}" {"quedó activa" if unidad.unidad_activa else "quedó en pausa. Ya no se puede reservar, pero no se borró"}.')
    return redirect('fichas:unidades', lugar.pk)


@solo_emprendedores
def actividades(request, id_lugar):
    lugar = _mi_lugar(request, id_lugar)
    return _render_paso(request, 'fichas/actividades.html', lugar, 3, {
        'items': lugar.actividades.select_related('tipo_servicio').order_by('-servicio_recreativo_activo', 'nombre_servicio_recreativo'),
    })


@solo_emprendedores
def actividad_form(request, id_lugar, id_actividad=None):
    lugar = _mi_lugar(request, id_lugar)
    actividad = get_object_or_404(ServicioRecreativo, pk=id_actividad, lugar=lugar) if id_actividad else None
    form = ActividadForm(request.POST or None, instance=actividad)
    if request.method == 'POST' and form.is_valid():
        nueva = form.save(commit=False)
        nueva.lugar = lugar
        nueva.save()
        messages.success(request, f'"{nueva.nombre_servicio_recreativo}" quedó guardada.')
        return redirect('fichas:actividades', lugar.pk)
    return _render_paso(request, 'fichas/item_form.html', lugar, 3, {
        'form': form, 'titulo': f'Editar {actividad.nombre_servicio_recreativo}' if actividad else 'Agregar una actividad',
        'volver': 'fichas:actividades',
    })


@solo_emprendedores
@require_POST
def actividad_activar(request, id_lugar, id_actividad):
    lugar = _mi_lugar(request, id_lugar)
    actividad = get_object_or_404(ServicioRecreativo, pk=id_actividad, lugar=lugar)
    actividad.servicio_recreativo_activo = not actividad.servicio_recreativo_activo
    actividad.save(update_fields=['servicio_recreativo_activo'])
    messages.success(request, f'"{actividad.nombre_servicio_recreativo}" {"quedó activa" if actividad.servicio_recreativo_activo else "quedó en pausa. Ya no se puede reservar, pero no se borró"}.')
    return redirect('fichas:actividades', lugar.pk)


@solo_emprendedores
def adicionales(request, id_lugar):
    lugar = _mi_lugar(request, id_lugar)
    items = lugar.servicios_complementarios.prefetch_related(
        'compatibilidades__unidad_reservable', 'compatibilidades__servicio_recreativo',
    ).order_by('-servicio_complementario_activo', 'nombre_servicio_complementario')
    return _render_paso(request, 'fichas/adicionales.html', lugar, 4, {'items': items})


@solo_emprendedores
def adicional_form(request, id_lugar, id_adicional=None):
    lugar = _mi_lugar(request, id_lugar)
    adicional = get_object_or_404(ServicioComplementario, pk=id_adicional, lugar=lugar) if id_adicional else None
    form = AdicionalForm(request.POST or None, instance=adicional, lugar=lugar)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            nuevo = form.save(commit=False)
            nuevo.lugar = lugar
            nuevo.precio_servicio_pesos = form.cleaned_data['precio_servicio_pesos'] or 0
            nuevo.tipo_cobro_servicio = form.cleaned_data['tipo_cobro_servicio']
            nuevo.save()
            # Compatibilidad (regla 33): sin casillas = vale para todo el lugar.
            nuevo.compatibilidades.all().delete()
            for unidad in form.cleaned_data['unidades']:
                ServicioComplementarioCompatible.objects.create(servicio_complementario=nuevo, unidad_reservable=unidad)
            for actividad in form.cleaned_data['actividades']:
                ServicioComplementarioCompatible.objects.create(servicio_complementario=nuevo, servicio_recreativo=actividad)
        messages.success(request, f'"{nuevo.nombre_servicio_complementario}" quedó guardado.')
        return redirect('fichas:adicionales', lugar.pk)
    return _render_paso(request, 'fichas/item_form.html', lugar, 4, {
        'form': form, 'titulo': f'Editar {adicional.nombre_servicio_complementario}' if adicional else 'Agregar un servicio',
        'volver': 'fichas:adicionales',
    })


@solo_emprendedores
@require_POST
def adicional_activar(request, id_lugar, id_adicional):
    lugar = _mi_lugar(request, id_lugar)
    adicional = get_object_or_404(ServicioComplementario, pk=id_adicional, lugar=lugar)
    adicional.servicio_complementario_activo = not adicional.servicio_complementario_activo
    adicional.save(update_fields=['servicio_complementario_activo'])
    messages.success(request, f'"{adicional.nombre_servicio_complementario}" {"quedó activo" if adicional.servicio_complementario_activo else "quedó en pausa"}.')
    return redirect('fichas:adicionales', lugar.pk)


# ---------------------------------------------------------------------------
# Paso 5: política, datos bancarios, publicar y habilitar reservas
# ---------------------------------------------------------------------------

@solo_emprendedores
def politica(request, id_lugar):
    lugar = _mi_lugar(request, id_lugar)
    form = PoliticaYPagoForm(request.POST or None, instance=lugar)
    if request.method == 'POST' and form.is_valid():
        if lugar.reservas_habilitadas and not form.cleaned_data.get('politica_cancelacion'):
            form.add_error('politica_cancelacion', 'Mientras recibas reservas, la política es obligatoria.')
        else:
            form.save()
            messages.success(request, 'La política y los datos de pago quedaron guardados.')
            return redirect('fichas:politica', lugar.pk)
    from panel.views_lugares import sancion_vigente
    sancion = sancion_vigente(lugar)
    return _render_paso(request, 'fichas/politica.html', lugar, 5, {
        'sancion': sancion,
        'solicitud_pendiente': sancion and sancion.solicitudes_reincorporacion.filter(estado_solicitud='pendiente').first(),
        'form_volver': SolicitudVolverForm(),
        'form': form,
        'faltan_publicar': requisitos_publicar(lugar),
        'faltan_reservas': requisitos_reservas(lugar),
        'puede_cambiar_estado': lugar.estado_lugar in ESTADOS_QUE_LA_PYME_PUEDE_CAMBIAR,
    })


@solo_emprendedores
@require_POST
def cambiar_estado(request, id_lugar):
    """Publicar o pausar el lugar (borrador, publicado, pausado_por_pyme). Las sanciones no las cambia la pyme."""
    lugar = _mi_lugar(request, id_lugar)
    accion = request.POST.get('accion')
    if lugar.estado_lugar not in ESTADOS_QUE_LA_PYME_PUEDE_CAMBIAR:
        messages.error(request, f'Tu lugar está "{lugar.get_estado_lugar_display()}". Solo BioTour puede cambiarlo.')
    elif accion == 'publicar':
        faltan = requisitos_publicar(lugar)
        if faltan:
            messages.error(request, 'Todavía no se puede publicar: ' + ' '.join(faltan))
        else:
            lugar.estado_lugar = L.PUBLICADO
            if not lugar.fecha_hora_primera_publicacion:
                lugar.fecha_hora_primera_publicacion = timezone.now()
            lugar.save(update_fields=['estado_lugar', 'fecha_hora_primera_publicacion'])
            messages.success(request, '¡Tu lugar está publicado! Ya aparece en el portal.')
    elif accion == 'pausar':
        lugar.estado_lugar = L.PAUSADO_POR_PYME
        lugar.save(update_fields=['estado_lugar'])
        messages.success(request, 'Tu lugar quedó en pausa. No aparece en el portal, pero no se borró nada. Las reservas ya aceptadas se cumplen.')
    elif accion in ('habilitar_reservas', 'deshabilitar_reservas'):
        if accion == 'habilitar_reservas':
            faltan = requisitos_reservas(lugar)
            if faltan:
                messages.error(request, 'Todavía no puedes recibir reservas: ' + ' '.join(faltan))
            else:
                lugar.reservas_habilitadas = True
                lugar.save(update_fields=['reservas_habilitadas'])
                messages.success(request, 'Listo, tu lugar ya recibe reservas por la página.')
        else:
            lugar.reservas_habilitadas = False
            lugar.save(update_fields=['reservas_habilitadas'])
            messages.success(request, 'Tu lugar ya no recibe reservas nuevas. Las que ya tienes se mantienen.')
    return redirect('fichas:politica', lugar.pk)


# ---------------------------------------------------------------------------
# Fotos
# ---------------------------------------------------------------------------

@solo_emprendedores
def fotos(request, id_lugar):
    lugar = _mi_lugar(request, id_lugar)
    form = FotoForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        foto = form.save(commit=False)
        foto.lugar = lugar
        ultima = lugar.fotos.order_by('-orden_en_galeria').first()
        foto.orden_en_galeria = (ultima.orden_en_galeria + 1) if ultima else 0
        foto.save()
        messages.success(request, 'La foto quedó subida.')
        return redirect('fichas:fotos', lugar.pk)
    return _render_paso(request, 'fichas/fotos.html', lugar, 1, {
        'form': form, 'fotos': lugar.fotos.filter(unidad_reservable__isnull=True, servicio_recreativo__isnull=True).order_by('orden_en_galeria'),
    })


@solo_emprendedores
@require_POST
def foto_accion(request, id_lugar, id_foto):
    lugar = _mi_lugar(request, id_lugar)
    foto = get_object_or_404(FotoDelLugar, pk=id_foto, lugar=lugar)
    if request.POST.get('accion') == 'principal':
        with transaction.atomic():
            for i, otra in enumerate(lugar.fotos.exclude(pk=foto.pk).order_by('orden_en_galeria'), start=1):
                otra.orden_en_galeria = i
                otra.save(update_fields=['orden_en_galeria'])
            foto.orden_en_galeria = 0
            foto.save(update_fields=['orden_en_galeria'])
        messages.success(request, 'Esa foto ahora es la principal.')
    elif request.POST.get('accion') == 'quitar':
        foto.archivo_foto.delete(save=False)
        foto.delete()
        messages.success(request, 'La foto se quitó.')
    return redirect('fichas:fotos', lugar.pk)


# ---------------------------------------------------------------------------
# Integrante 4: reservas recibidas
# ---------------------------------------------------------------------------

@solo_emprendedores
def reservas_recibidas(request):
    emprendedor = _emprendedor(request)
    reservas = Reserva.objects.filter(lugar__emprendedor=emprendedor).select_related(
        'lugar', 'viajero', 'unidad_reservable', 'servicio_recreativo',
    )
    estado = request.GET.get('estado', '')
    desde, hasta = request.GET.get('desde', ''), request.GET.get('hasta', '')
    if estado in E.values:
        reservas = reservas.filter(estado_reserva=estado)
    try:
        if desde:
            d = datetime.date.fromisoformat(desde)
            reservas = reservas.filter(Q(fecha_llegada__gte=d) | Q(fecha_actividad__gte=d))
        if hasta:
            h = datetime.date.fromisoformat(hasta)
            reservas = reservas.filter(Q(fecha_llegada__lte=h) | Q(fecha_actividad__lte=h))
    except ValueError:
        messages.error(request, 'Revisa las fechas del filtro.')
    return render(request, 'fichas/reservas.html', {
        'reservas': reservas.order_by('-fecha_hora_solicitud_reserva'),
        'estados': E.choices, 'filtro': {'estado': estado, 'desde': desde, 'hasta': hasta},
    })


def _accion_reserva(request, codigo, funcion, *argumentos, exito):
    reserva = _mi_reserva(request, codigo)
    try:
        funcion(reserva, *argumentos)
        messages.success(request, exito)
    except servicios.NoSePuede as error:
        messages.error(request, str(error))
    return redirect('reservas:detalle', codigo)


@solo_emprendedores
@require_POST
def aceptar_reserva(request, codigo):
    reserva = _mi_reserva(request, codigo)
    try:
        correo_enviado = servicios.aceptar(reserva, request.user)
        messages.success(request, 'Reserva aceptada. El viajero ya puede ver su voucher y se lo enviamos por correo.')
        if not correo_enviado:
            messages.warning(request, 'No pudimos enviarle el voucher por correo, pero el viajero ya lo ve en su cuenta de BioTour.')
    except servicios.NoSePuede as error:
        messages.error(request, str(error))
    return redirect('reservas:detalle', codigo)


@solo_emprendedores
@require_POST
def observar_pago(request, codigo):
    """"No recibí el pago" / "el comprobante no calza": el viajero debe subir otro comprobante (v11: pago_observado)."""
    form = ObservarPagoForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Cuéntale al viajero qué pasó con el pago.')
        return redirect('reservas:detalle', codigo)
    reserva = _mi_reserva(request, codigo)
    accion = request.POST.get('accion')
    try:
        if accion == 'rechazar':
            servicios.rechazar_pago(reserva, request.user, form.cleaned_data['nota'])
            messages.success(request, 'Rechazaste el pago. La reserva terminó y esas fechas quedaron libres. Le avisamos al viajero.')
        else:
            servicios.observar_pago(reserva, request.user, form.cleaned_data['nota'])
            messages.success(request, 'Le pedimos al viajero que revise su pago y suba otro comprobante. Las fechas siguen apartadas.')
    except servicios.NoSePuede as error:
        messages.error(request, str(error))
    return redirect('reservas:detalle', codigo)


@solo_emprendedores
@require_POST
def proponer_reprogramacion(request, codigo):
    reserva = _mi_reserva(request, codigo)
    form = ReprogramarForm(request.POST, reserva=reserva, prefix='rp')  # mismo prefijo que en el detalle
    if not form.is_valid():
        messages.error(request, 'Revisa la nueva fecha: ' + ' '.join(e for errores in form.errors.values() for e in errores))
        return redirect('reservas:detalle', codigo)
    datos = form.cleaned_data
    try:
        servicios.proponer_reprogramacion(
            reserva, request.user, datos['motivo'], llegada=datos.get('nueva_fecha_llegada'), salida=datos.get('nueva_fecha_salida'),
            fecha=datos.get('nueva_fecha_actividad'), hora=form.hora())
        messages.success(request, 'Le enviamos tu propuesta al viajero. Mientras responde, la reserva sigue con su fecha original.')
    except servicios.NoSePuede as error:
        messages.error(request, str(error))
    return redirect('reservas:detalle', codigo)


@solo_emprendedores
@require_POST
def anular_reprogramacion(request, codigo):
    return _accion_reserva(request, codigo, servicios.anular_reprogramacion, request.user,
                           exito='Retiraste la propuesta. La reserva sigue con su fecha original.')


@solo_emprendedores
@require_POST
def cancelar_reserva(request, codigo):
    form = MotivoForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Escribe el motivo de la cancelación. El viajero lo va a ver.')
        return redirect('reservas:detalle', codigo)
    reserva = _mi_reserva(request, codigo)
    try:
        servicios.cancelar(reserva, opciones.QuienCancelaReserva.EMPRENDEDOR, request.user, form.cleaned_data['motivo'])
        if reserva.monto_devolucion_pesos:
            messages.success(request, 'La reserva quedó cancelada. Devuelve el 100 % al viajero y registra la devolución aquí.')
        else:
            messages.success(request, 'La reserva quedó cancelada.')
    except servicios.NoSePuede as error:
        messages.error(request, str(error))
    return redirect('reservas:detalle', codigo)


@solo_emprendedores
@require_POST
def no_se_presento(request, codigo):
    form = MotivoForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Escribe un comentario. El viajero lo va a ver.')
        return redirect('reservas:detalle', codigo)
    return _accion_reserva(request, codigo, servicios.marcar_no_se_presento, request.user, form.cleaned_data['motivo'],
                           exito='Quedó registrado que el viajero no llegó.')


@solo_emprendedores
@require_POST
def registrar_devolucion(request, codigo):
    form = DevolucionForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, 'Elige el archivo del comprobante de la devolución.')
        return redirect('reservas:detalle', codigo)
    return _accion_reserva(request, codigo, servicios.registrar_devolucion, request.user, form.cleaned_data['comprobante'],
                           exito='La devolución quedó registrada. Le avisamos al viajero.')


@solo_emprendedores
@require_POST
def evaluar_viajero(request, codigo):
    """El emprendedor evalúa al viajero (emprendedor_a_viajero). Solo lo ve BioTour."""
    reserva = _mi_reserva(request, codigo)
    form = EvaluacionForm(request.POST, con_criterios=False, prefix='ev')
    ya = reserva.evaluaciones.filter(tipo_evaluacion=opciones.TipoEvaluacion.EMPRENDEDOR_A_VIAJERO).exists()
    if ya or reserva.estado_reserva != E.ACEPTADA or not servicios.servicio_terminado(reserva):
        messages.error(request, 'Esta reserva no se puede evaluar.')
    elif form.is_valid():
        Evaluacion.objects.create(
            reserva=reserva, usuario_autor=request.user, tipo_evaluacion=opciones.TipoEvaluacion.EMPRENDEDOR_A_VIAJERO,
            estrellas_generales=form.cleaned_data['estrellas'], texto_evaluacion=form.cleaned_data['texto'] or None,
            estado_evaluacion=opciones.EstadoEvaluacion.POR_REVISAR,
        )
        messages.success(request, 'Gracias. Tu evaluación del viajero quedó guardada.')
    else:
        messages.error(request, 'Elige de 1 a 5 estrellas.')
    return redirect('reservas:detalle', codigo)


# ---------------------------------------------------------------------------
# Integrante 4: cerrar fechas y calendario
# ---------------------------------------------------------------------------

@solo_emprendedores
def bloqueos(request):
    emprendedor = _emprendedor(request)
    form = BloqueoForm(request.POST or None, emprendedor=emprendedor)
    if request.method == 'POST' and form.is_valid():
        bloqueo = form.save(commit=False)
        que = form.cleaned_data['que']
        inicio, fin = bloqueo.fecha_inicio_bloqueo, bloqueo.fecha_fin_bloqueo
        if que.startswith('u'):
            bloqueo.unidad_reservable = get_object_or_404(UnidadReservable, pk=que[1:], lugar__emprendedor=emprendedor)
            choques = Reserva.objects.filter(unidad_reservable=bloqueo.unidad_reservable, estado_reserva__in=ESTADOS_QUE_OCUPAN,
                                             fecha_llegada__lte=fin, fecha_salida__gt=inicio)
        else:
            bloqueo.servicio_recreativo = get_object_or_404(ServicioRecreativo, pk=que[1:], lugar__emprendedor=emprendedor)
            choques = Reserva.objects.filter(servicio_recreativo=bloqueo.servicio_recreativo, estado_reserva__in=ESTADOS_QUE_OCUPAN,
                                             fecha_actividad__gte=inicio, fecha_actividad__lte=fin)
            if bloqueo.es_por_horas:  # solo chocan las reservas que se topan con esas horas
                choques = choques.filter(hora_inicio_actividad__lt=bloqueo.hora_fin_bloqueo,
                                         hora_fin_actividad__gt=bloqueo.hora_inicio_bloqueo)
        filtro_recurso = ({'unidad_reservable': bloqueo.unidad_reservable} if bloqueo.unidad_reservable_id
                          else {'servicio_recreativo': bloqueo.servicio_recreativo})
        ya_cerradas = FechaBloqueada.objects.filter(fecha_inicio_bloqueo__lte=fin, fecha_fin_bloqueo__gte=inicio, **filtro_recurso)
        if bloqueo.es_por_horas:  # se repite si ya está cerrado el día completo o en horas que se topan
            ya_cerradas = ya_cerradas.filter(Q(hora_inicio_bloqueo__isnull=True) | Q(
                hora_inicio_bloqueo__lt=bloqueo.hora_fin_bloqueo, hora_fin_bloqueo__gt=bloqueo.hora_inicio_bloqueo))
        else:
            ya_cerradas = ya_cerradas.filter(hora_inicio_bloqueo__isnull=True)
        if ya_cerradas.exists():
            form.add_error(None, 'Eso ya estaba cerrado (o una parte). Revisa la lista "Fechas cerradas desde hoy".')
        elif choques.exists():
            # Antes se podían cerrar fechas que ya tenían reservas: la reserva quedaba sobre un día "cerrado".
            codigos = ', '.join(choques.values_list('codigo_reserva', flat=True)[:5])
            form.add_error(None, f'Esas fechas ya tienen reservas ({codigos}). Si necesitas cerrarlas, primero cancela esas reservas.')
        else:
            bloqueo.save()
            if bloqueo.es_por_horas:
                messages.success(request, f'Quedó cerrada {bloqueo.texto_horas}. El resto del día se puede seguir reservando.')
            else:
                messages.success(request, 'Las fechas quedaron cerradas. Nadie puede reservar en esos días.')
            return redirect('fichas:bloqueos')
    lista = FechaBloqueada.objects.filter(
        Q(unidad_reservable__lugar__emprendedor=emprendedor) | Q(servicio_recreativo__lugar__emprendedor=emprendedor),
        fecha_fin_bloqueo__gte=timezone.localdate(),
    ).select_related('unidad_reservable', 'servicio_recreativo').order_by('fecha_inicio_bloqueo')
    return render(request, 'fichas/bloqueos.html', {'form': form, 'bloqueos': lista})


@solo_emprendedores
@require_POST
def abrir_fechas(request, id_bloqueo):
    emprendedor = _emprendedor(request)
    bloqueo = get_object_or_404(
        FechaBloqueada.objects.filter(
            Q(unidad_reservable__lugar__emprendedor=emprendedor) | Q(servicio_recreativo__lugar__emprendedor=emprendedor),
        ),
        pk=id_bloqueo,
    )
    bloqueo.delete()
    messages.success(request, 'Las fechas quedaron abiertas de nuevo.')
    return redirect('fichas:bloqueos')


@solo_emprendedores
def calendario(request):
    """Calendario del mes por unidad o actividad: reservado, cerrado o libre (con color y texto)."""
    emprendedor = _emprendedor(request)
    recursos = []
    for lugar in emprendedor.lugares.prefetch_related('unidades', 'actividades'):
        recursos += [(f'u{u.pk}', f'{lugar} · {u.nombre_unidad}', u) for u in lugar.unidades.all()]
        recursos += [(f'a{a.pk}', f'{lugar} · {a.nombre_servicio_recreativo}', a) for a in lugar.actividades.all()]
    if not recursos:
        return render(request, 'fichas/calendario.html', {'recursos': []})
    if request.GET.get('vista') == 'semana':
        return _calendario_semana(request, recursos)
    clave = request.GET.get('ver') or recursos[0][0]
    elegido = next((r for r in recursos if r[0] == clave), recursos[0])
    hoy = timezone.localdate()
    try:
        anio, mes = [int(x) for x in request.GET.get('mes', f'{hoy.year}-{hoy.month}').split('-')]
        primero = datetime.date(anio, mes, 1)
    except (ValueError, TypeError):
        primero = hoy.replace(day=1)
    ultimo = primero.replace(day=calendar.monthrange(primero.year, primero.month)[1])
    recurso = elegido[2]
    es_unidad = elegido[0].startswith('u')
    filtro = {'unidad_reservable': recurso} if es_unidad else {'servicio_recreativo': recurso}
    cerrados = FechaBloqueada.objects.filter(fecha_inicio_bloqueo__lte=ultimo, fecha_fin_bloqueo__gte=primero, **filtro)
    reservas = Reserva.objects.filter(estado_reserva__in=ESTADOS_QUE_OCUPAN, **filtro).select_related('viajero')
    if es_unidad:
        reservas = reservas.filter(fecha_llegada__lte=ultimo, fecha_salida__gt=primero)
    else:
        reservas = reservas.filter(fecha_actividad__gte=primero, fecha_actividad__lte=ultimo)
    dias = {}
    for n in range(1, ultimo.day + 1):
        dia = primero.replace(day=n)
        info = {'fecha': dia, 'estado': 'libre', 'texto': 'Libre', 'reservas': [], 'horas_cerradas': []}
        for b in cerrados:
            if b.fecha_inicio_bloqueo <= dia <= b.fecha_fin_bloqueo:
                if b.es_por_horas:
                    info['horas_cerradas'].append(b.texto_horas)  # cierre de unas horas: el día sigue abierto
                else:
                    info.update(estado='cerrado', texto='Cerrado')
        for r in reservas:
            ocupa = (r.fecha_llegada <= dia < r.fecha_salida) if es_unidad else r.fecha_actividad == dia
            if ocupa:
                info['reservas'].append(r)
        if info['reservas'] and info['estado'] == 'libre':
            info.update(estado='reservado', texto=f'{len(info["reservas"])} reserva{"s" if len(info["reservas"]) > 1 else ""}')
        dias[n] = info
    semanas = []
    for semana in calendar.Calendar(firstweekday=0).monthdayscalendar(primero.year, primero.month):
        semanas.append([dias.get(n) if n else None for n in semana])
    anterior = (primero - datetime.timedelta(days=1)).replace(day=1)
    siguiente = ultimo + datetime.timedelta(days=1)
    return render(request, 'fichas/calendario.html', {
        'recursos': recursos, 'elegido': elegido, 'semanas': semanas, 'primero': primero, 'hoy': hoy,
        'anterior': f'{anterior.year}-{anterior.month}', 'siguiente': f'{siguiente.year}-{siguiente.month}',
    })


def _calendario_semana(request, recursos):
    """
    Vista por semana (aporte de Seba, equipo B): arriba las llegadas, salidas y actividades de hoy,
    y abajo una tabla con los 7 días de la semana y todas las cabañas y actividades de la pyme.
    """
    hoy = timezone.localdate()
    try:
        inicio = datetime.date.fromisoformat(request.GET.get('semana', ''))
    except ValueError:
        inicio = hoy
    inicio -= datetime.timedelta(days=inicio.weekday())  # parte el lunes
    dias = [inicio + datetime.timedelta(days=n) for n in range(7)]
    fin = dias[-1]
    unidades = [r[2] for r in recursos if r[0].startswith('u')]
    actividades = [r[2] for r in recursos if r[0].startswith('a')]
    reservas = list(Reserva.objects.filter(estado_reserva__in=ESTADOS_QUE_OCUPAN).filter(
        Q(unidad_reservable__in=unidades, fecha_llegada__lte=fin, fecha_salida__gt=inicio)
        | Q(servicio_recreativo__in=actividades, fecha_actividad__gte=inicio, fecha_actividad__lte=fin)
        | Q(unidad_reservable__in=unidades, fecha_salida=hoy)
    ).select_related('viajero', 'unidad_reservable', 'servicio_recreativo').order_by('hora_inicio_actividad'))
    cierres = list(FechaBloqueada.objects.filter(
        Q(unidad_reservable__in=unidades) | Q(servicio_recreativo__in=actividades),
        fecha_inicio_bloqueo__lte=fin, fecha_fin_bloqueo__gte=inicio,
    ))
    filas = []
    for clave, nombre, recurso in recursos:
        es_unidad = clave.startswith('u')
        celdas = []
        for dia in dias:
            if es_unidad:
                del_dia = [r for r in reservas if r.unidad_reservable_id == recurso.pk and r.fecha_llegada <= dia < r.fecha_salida]
                cierre = [b for b in cierres if b.unidad_reservable_id == recurso.pk and b.fecha_inicio_bloqueo <= dia <= b.fecha_fin_bloqueo]
            else:
                del_dia = [r for r in reservas if r.servicio_recreativo_id == recurso.pk and r.fecha_actividad == dia]
                cierre = [b for b in cierres if b.servicio_recreativo_id == recurso.pk and b.fecha_inicio_bloqueo <= dia <= b.fecha_fin_bloqueo]
            dia_completo = any(not b.es_por_horas for b in cierre)
            if dia_completo:
                estado, texto = 'cerrado', 'Cerrado'
            elif del_dia:
                personas = sum(r.total_personas for r in del_dia)
                estado = 'reservado'
                texto = (f'{len(del_dia)} reserva{"s" if len(del_dia) > 1 else ""}' if es_unidad
                         else f'{personas} de {recurso.capacidad_personas} cupos')
            else:
                estado, texto = 'libre', 'Libre'
            celdas.append({'fecha': dia, 'estado': estado, 'texto': texto, 'reservas': del_dia,
                           'horas_cerradas': [b.texto_horas for b in cierre if b.es_por_horas]})
        filas.append({'nombre': nombre, 'celdas': celdas})
    hoy_llegan = [r for r in reservas if r.unidad_reservable_id and r.fecha_llegada == hoy]
    hoy_salen = [r for r in reservas if r.unidad_reservable_id and r.fecha_salida == hoy]
    hoy_actividades = [r for r in reservas if r.servicio_recreativo_id and r.fecha_actividad == hoy]
    return render(request, 'fichas/calendario_semana.html', {
        'dias': dias, 'filas': filas, 'hoy': hoy, 'inicio': inicio, 'fin': fin,
        'anterior': (inicio - datetime.timedelta(days=7)).isoformat(), 'siguiente': (inicio + datetime.timedelta(days=7)).isoformat(),
        'hoy_llegan': hoy_llegan, 'hoy_salen': hoy_salen, 'hoy_actividades': hoy_actividades,
    })


# ---------------------------------------------------------------------------
# Integrante 4: evaluaciones de mis lugares y respuesta pública (regla 24)
# ---------------------------------------------------------------------------

@solo_emprendedores
def evaluaciones(request):
    emprendedor = _emprendedor(request)
    lista = Evaluacion.objects.filter(
        reserva__lugar__emprendedor=emprendedor, tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
        estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
    ).select_related('reserva__lugar', 'reserva__viajero').prefetch_related('calificaciones__criterio_evaluacion').order_by('-fecha_hora_evaluacion')
    lista = list(lista)
    for e in lista:
        e.reporte_pendiente = evaluacion_reporte_pendiente(e)
    return render(request, 'fichas/evaluaciones.html', {'evaluaciones': lista, 'form': RespuestaForm()})


@solo_emprendedores
@require_POST
def reportar_evaluacion(request, id_evaluacion):
    """
    La pyme pide a BioTour revisar una evaluación que cree falsa, ofensiva o contraria a los términos
    (prestadores 15.5, viajeros 24.4). La evaluación sigue publicada mientras se revisa: una opinión
    negativa no es, por sí sola, motivo para retirarla.
    """
    evaluacion = get_object_or_404(
        Evaluacion, pk=id_evaluacion, reserva__lugar__emprendedor=_emprendedor(request),
        tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR, estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
    )
    motivo = request.POST.get('motivo', '').strip()
    if evaluacion_reporte_pendiente(evaluacion):
        messages.error(request, 'Ya pediste revisar esta evaluación. BioTour te avisará cuando la revise.')
    elif len(motivo) < 10:
        messages.error(request, 'Cuéntale a BioTour por qué crees que esta evaluación no cumple los términos (al menos una frase).')
    else:
        evaluacion.motivo_reporte_evaluacion = motivo
        evaluacion.fecha_hora_reporte_evaluacion = timezone.now()
        evaluacion.save(update_fields=['motivo_reporte_evaluacion', 'fecha_hora_reporte_evaluacion'])
        from cuentas.models import Usuario
        for administradora in Usuario.objects.filter(rol_usuario=opciones.RolUsuario.ADMINISTRADORA, estado_cuenta=opciones.EstadoCuenta.ACTIVA):
            crear_aviso(administradora, 'evaluacion_reportada',
                        f'{evaluacion.reserva.lugar} pidió revisar una evaluación de {evaluacion.estrellas_generales} estrellas. Motivo: {motivo}',
                        lugar=evaluacion.reserva.lugar)
        messages.success(request, 'Enviamos tu solicitud a BioTour. La evaluación sigue visible mientras la revisan.')
    return redirect('fichas:evaluaciones')


def evaluacion_reporte_pendiente(evaluacion):
    """Reportada y todavía sin revisar (la revisión del reporte deja una fecha posterior al reporte)."""
    return bool(evaluacion.fecha_hora_reporte_evaluacion and (
        evaluacion.fecha_hora_revision_evaluacion is None
        or evaluacion.fecha_hora_revision_evaluacion < evaluacion.fecha_hora_reporte_evaluacion))


@solo_emprendedores
@require_POST
def responder_evaluacion(request, id_evaluacion):
    evaluacion = get_object_or_404(
        Evaluacion, pk=id_evaluacion, reserva__lugar__emprendedor=_emprendedor(request),
        tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR, estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
    )
    form = RespuestaForm(request.POST)
    if form.is_valid():
        evaluacion.respuesta_emprendedor = form.cleaned_data['respuesta']
        evaluacion.estado_respuesta_emprendedor = opciones.EstadoRespuestaEmprendedor.POR_REVISAR
        evaluacion.fecha_hora_respuesta_emprendedor = timezone.now()
        evaluacion.motivo_no_publicacion_respuesta = None
        evaluacion.save()
        messages.success(request, 'Tu respuesta quedó guardada. Se publicará después de que BioTour la revise.')
    else:
        messages.error(request, 'Escribe tu respuesta antes de guardar.')
    return redirect('fichas:evaluaciones')


@solo_emprendedores
@require_POST
def pedir_volver(request, id_lugar):
    """La pyme sancionada pide volver a publicarse. Al menos 30 días después, salvo que crea que fue un error.
    BioTour responde en 10 días hábiles (base v11)."""
    from gestion.models import ArchivoSolicitudReincorporacion, SolicitudReincorporacion
    from panel.views_lugares import DIAS_ANTES_DE_PEDIR, DIAS_HABILES_PARA_RESPONDER, sancion_vigente, sumar_dias_habiles
    lugar = _mi_lugar(request, id_lugar)
    sancion = sancion_vigente(lugar)
    form = SolicitudVolverForm(request.POST, request.FILES)
    if sancion is None:
        messages.error(request, 'Tu lugar no tiene una sanción vigente.')
    elif sancion.solicitudes_reincorporacion.filter(estado_solicitud='pendiente').exists():
        messages.error(request, 'Ya enviaste una solicitud. BioTour la está revisando.')
    elif not form.is_valid():
        messages.error(request, 'Cuéntanos qué cambiaste antes de enviar.')
    else:
        datos = form.cleaned_data
        espera = sancion.fecha_hora_inicio_sancion + datetime.timedelta(days=DIAS_ANTES_DE_PEDIR)
        if not datos['es_error'] and timezone.now() < espera:
            messages.error(request, f'Puedes pedirlo desde el {timezone.localtime(espera):%d-%m-%Y}, 30 días después de la sanción. Si crees que fue un error, marca esa casilla.')
        else:
            solicitud = SolicitudReincorporacion.objects.create(
                sancion=sancion, antecedentes_mejora=datos['antecedentes'], es_revision_por_error=datos['es_error'],
                fecha_limite_respuesta=sumar_dias_habiles(timezone.localdate(), DIAS_HABILES_PARA_RESPONDER),
            )
            if datos['archivo']:
                ArchivoSolicitudReincorporacion.objects.create(solicitud_reincorporacion=solicitud, archivo_adjunto=datos['archivo'])
            messages.success(request, f'Solicitud enviada. BioTour te responde a más tardar el {solicitud.fecha_limite_respuesta:%d-%m-%Y}.')
    return redirect('fichas:politica', lugar.pk)


# ---------------------------------------------------------------------------
# Campañas y cupones (equipo B): el descuento sale de lo que recibe la pyme, así que ella decide
# ---------------------------------------------------------------------------

def _avisar_administradoras(texto):
    from cuentas.models import Usuario
    for admin in Usuario.objects.filter(rol_usuario=opciones.RolUsuario.ADMINISTRADORA, estado_cuenta=opciones.EstadoCuenta.ACTIVA):
        crear_aviso(admin, 'respuesta_promocion', texto)


@solo_emprendedores
def campanas_y_cupones(request):
    emprendedor = _emprendedor(request)
    return render(request, 'fichas/promociones.html', {
        'campanas': promociones.campanas_para(emprendedor),
        'cupones': promociones.cupones_para(emprendedor),
        'puede_sumarse': bool(promociones.lugares_que_pueden_sumarse(emprendedor)),
    })


@solo_emprendedores
@require_POST
def participar_campana(request, id_campana, id_lugar):
    """accion = sumar (o aceptar la invitación) | salir."""
    from gestion.models import LugarEnCampana
    emprendedor = _emprendedor(request)
    lugar = next((l for l in promociones.lugares_que_pueden_sumarse(emprendedor) if l.pk == id_lugar), None)
    campana = promociones.campanas_abiertas().filter(pk=id_campana).first()
    if lugar is None or campana is None:
        raise Http404
    P = opciones.ParticipacionCampana
    if request.POST.get('accion') == 'salir':
        LugarEnCampana.objects.filter(campana_descuento=campana, lugar=lugar).delete()
        messages.success(request, f'{lugar} salió de la campaña {campana}. Las reservas que ya se hicieron mantienen su precio.')
        _avisar_administradoras(f'{lugar} salió de la campaña {campana}.')
    else:
        LugarEnCampana.objects.update_or_create(
            campana_descuento=campana, lugar=lugar,
            defaults={'estado_participacion': P.ACEPTADA, 'fecha_hora_respuesta_pyme': timezone.now()})
        messages.success(request, f'{lugar} está en la campaña {campana}. Mientras dure, se muestra con la etiqueta {campana.etiqueta} y en Ofertas.')
        _avisar_administradoras(f'{lugar} se sumó a la campaña {campana} ({campana.etiqueta}).')
    return redirect('fichas:campanas_y_cupones')


@solo_emprendedores
@require_POST
def responder_cupon(request, id_cupon):
    """accion = aceptar | rechazar. Rechazar desactiva el cupón y le avisa a la administradora."""
    emprendedor = _emprendedor(request)
    cupon = next((c for c in promociones.cupones_para(emprendedor) if c.pk == id_cupon), None)
    if cupon is None:
        raise Http404
    if request.POST.get('accion') == 'rechazar':
        cupon.cupon_activo = False
        cupon.fecha_hora_aceptacion_pyme = None
        cupon.save(update_fields=['cupon_activo', 'fecha_hora_aceptacion_pyme'])
        messages.success(request, f'No aceptaste el cupón {cupon}. Quedó desactivado y le avisamos a BioTour.')
        _avisar_administradoras(f'{emprendedor} no aceptó el cupón {cupon} ({cupon.etiqueta}); quedó desactivado.')
    else:
        cupon.fecha_hora_aceptacion_pyme = timezone.now()
        cupon.save(update_fields=['fecha_hora_aceptacion_pyme'])
        messages.success(request, f'Aceptaste el cupón {cupon}. Ya funciona para los viajeros que lo escriban al reservar.')
        _avisar_administradoras(f'{emprendedor} aceptó el cupón {cupon} ({cupon.etiqueta}).')
    return redirect('fichas:campanas_y_cupones')
