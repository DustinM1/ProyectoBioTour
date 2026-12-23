import datetime
import math

from django.db.models import F, Q
from django.utils import timezone

from catalogos import opciones

ESTADOS_QUE_OCUPAN = (
    opciones.EstadoReserva.ESPERANDO_PAGO,
    opciones.EstadoReserva.PENDIENTE_CONFIRMACION,
    opciones.EstadoReserva.PAGO_OBSERVADO,
    opciones.EstadoReserva.ACEPTADA,
)


def cantidad_de_noches(fecha_llegada, fecha_salida):
    return max(1, (fecha_salida - fecha_llegada).days)


def subtotal_adicional(servicio, cantidad_personas, noches=1, cantidad_contratada=1):
    precio = servicio.precio_servicio_pesos
    tipo = servicio.tipo_cobro_servicio
    if tipo == opciones.TipoCobroServicio.INCLUIDO:
        return 0
    if tipo == opciones.TipoCobroServicio.POR_PERSONA:
        return precio * cantidad_personas
    if tipo == opciones.TipoCobroServicio.POR_NOCHE:
        return precio * noches
    return precio * cantidad_contratada


def inicio_del_servicio(reserva):
    if reserva.es_de_unidad:
        fecha, hora = reserva.fecha_llegada, reserva.hora_ingreso_reserva
    else:
        fecha, hora = reserva.fecha_actividad, reserva.hora_inicio_actividad
    return timezone.make_aware(datetime.datetime.combine(fecha, hora))


def horas_de_anticipacion(reserva, momento_cancelacion=None):
    momento_cancelacion = momento_cancelacion or timezone.now()
    diferencia = inicio_del_servicio(reserva) - momento_cancelacion
    return max(0, math.floor(diferencia.total_seconds() / 3600))


def devolucion_por_cancelacion(reserva, cancelada_por, momento_cancelacion=None):
    if cancelada_por == opciones.QuienCancelaReserva.EMPRENDEDOR:
        porcentaje = 100
    else:
        horas = horas_de_anticipacion(reserva, momento_cancelacion)
        porcentaje = reserva.politica_cancelacion_al_reservar.porcentaje_para(horas)
    monto = reserva.precio_total_pesos * porcentaje // 100
    return porcentaje, monto


def _se_cruzan(inicio_a, fin_a, inicio_b, fin_b):
    return inicio_a < fin_b and fin_a > inicio_b


def _bloqueos_que_cruzan(filtro_bloqueo, fecha_inicio, fecha_fin_inclusive):
    from fichas.models import FechaBloqueada
    return FechaBloqueada.objects.filter(
        fecha_inicio_bloqueo__lte=fecha_fin_inclusive, fecha_fin_bloqueo__gte=fecha_inicio, **filtro_bloqueo,
    )


def _dias_que_ocupa(llegada, salida):
    if salida <= llegada:
        return [llegada]
    return [llegada + datetime.timedelta(days=i) for i in range((salida - llegada).days)]


def ocupa_el_dia(reserva, dia):
    return dia in _dias_que_ocupa(reserva.fecha_llegada, reserva.fecha_salida)


def q_unidad_toca_rango(primera, ultima):
    return Q(fecha_llegada__lte=ultima) & (Q(fecha_salida__gt=primera) | Q(fecha_salida=F('fecha_llegada'), fecha_llegada__gte=primera))


def unidad_disponible(unidad, fecha_llegada, fecha_salida, personas=1, excluir_reserva=None):
    from .models import Reserva
    dias = _dias_que_ocupa(fecha_llegada, fecha_salida)
    primera, ultima = dias[0], dias[-1]
    if _bloqueos_que_cruzan({'unidad_reservable': unidad}, primera, ultima).exists():
        return False
    reservas = Reserva.objects.filter(
        unidad_reservable=unidad, estado_reserva__in=ESTADOS_QUE_OCUPAN, fecha_llegada__lte=ultima,
    ).filter(Q(fecha_salida__gt=primera) | Q(fecha_salida=F('fecha_llegada'), fecha_llegada__gte=primera))
    if excluir_reserva is not None:
        reservas = reservas.exclude(pk=excluir_reserva.pk)
    reservas = list(reservas.only('fecha_llegada', 'fecha_salida', 'cantidad_adultos', 'cantidad_ninos'))
    if unidad.tipo_ocupacion == opciones.TipoOcupacion.OCUPACION_COMPLETA:
        return not reservas
    if personas > unidad.capacidad_personas:
        return False
    ocupacion = {dia: 0 for dia in dias}
    for r in reservas:
        for dia in _dias_que_ocupa(r.fecha_llegada, r.fecha_salida):
            if dia in ocupacion:
                ocupacion[dia] += r.total_personas
    return all(ocupadas + personas <= unidad.capacidad_personas for ocupadas in ocupacion.values())


def _a_minutos(hora):
    return hora.hour * 60 + hora.minute


def _cupos_libres(actividad, fecha, hora_inicio, bloqueos_del_dia, reservas_del_dia):
    if any(b.hora_inicio_bloqueo is None for b in bloqueos_del_dia):
        return 0
    fin_pedido = actividad.hora_termino(hora_inicio)
    for b in bloqueos_del_dia:
        if b.hora_inicio_bloqueo is not None and _se_cruzan(hora_inicio, fin_pedido, b.hora_inicio_bloqueo, b.hora_fin_bloqueo):
            return 0
    que_se_cruzan = [r for r in reservas_del_dia if _se_cruzan(hora_inicio, fin_pedido, r.hora_inicio_actividad, r.hora_fin_actividad)]
    if actividad.tipo_ocupacion == opciones.TipoOcupacion.OCUPACION_COMPLETA:
        return 0 if que_se_cruzan else actividad.capacidad_personas
    desde, hasta = _a_minutos(hora_inicio), _a_minutos(fin_pedido)
    momentos = {desde} | {_a_minutos(r.hora_inicio_actividad) for r in que_se_cruzan if desde <= _a_minutos(r.hora_inicio_actividad) < hasta}
    pico = 0
    for m in momentos:
        presentes = sum(r.total_personas for r in que_se_cruzan
                        if _a_minutos(r.hora_inicio_actividad) <= m < _a_minutos(r.hora_fin_actividad))
        pico = max(pico, presentes)
    return max(0, actividad.capacidad_personas - pico)


def cupos_disponibles_actividad(actividad, fecha, hora_inicio, excluir_reserva=None):
    from .models import Reserva
    bloqueos = list(_bloqueos_que_cruzan({'servicio_recreativo': actividad}, fecha, fecha))
    reservas = Reserva.objects.filter(servicio_recreativo=actividad, fecha_actividad=fecha, estado_reserva__in=ESTADOS_QUE_OCUPAN)
    if excluir_reserva is not None:
        reservas = reservas.exclude(pk=excluir_reserva.pk)
    return _cupos_libres(actividad, fecha, hora_inicio, bloqueos, list(reservas))


def algun_horario_libre(actividad, dias, personas):
    from fichas.models import FechaBloqueada
    from .models import Reserva
    if not dias:
        return False
    primero, ultimo = min(dias), max(dias)
    bloqueos = list(FechaBloqueada.objects.filter(servicio_recreativo=actividad, fecha_inicio_bloqueo__lte=ultimo,
                                                  fecha_fin_bloqueo__gte=primero))
    reservas = list(Reserva.objects.filter(servicio_recreativo=actividad, estado_reserva__in=ESTADOS_QUE_OCUPAN,
                                           fecha_actividad__gte=primero, fecha_actividad__lte=ultimo))
    horas = horas_de_inicio_validas(actividad)
    ahora = timezone.localtime()
    for dia in dias:
        del_dia_b = [b for b in bloqueos if b.fecha_inicio_bloqueo <= dia <= b.fecha_fin_bloqueo]
        del_dia_r = [r for r in reservas if r.fecha_actividad == dia]
        for hora in horas:
            if dia == ahora.date() and hora <= ahora.time():
                continue
            if _cupos_libres(actividad, dia, hora, del_dia_b, del_dia_r) >= personas:
                return True
    return False


def hora_dentro_del_horario(actividad, hora_inicio):
    return (
        hora_inicio >= actividad.hora_inicio_operacion
        and actividad.hora_termino(hora_inicio) <= actividad.hora_fin_operacion
        and actividad.hora_termino(hora_inicio) > hora_inicio
    )


def horas_de_inicio_validas(actividad, cada_minutos=30):
    horas = []
    actual = datetime.datetime.combine(datetime.date.today(), actividad.hora_inicio_operacion)
    cierre = datetime.datetime.combine(datetime.date.today(), actividad.hora_fin_operacion)
    while actual <= cierre:
        if hora_dentro_del_horario(actividad, actual.time()):
            horas.append(actual.time())
        actual += datetime.timedelta(minutes=cada_minutos)
    return horas


def campanas_vigentes(lugar):
    from contenido.models import CampanaDescuento
    ahora = timezone.now()
    return list(CampanaDescuento.objects.filter(
        campana_activa=True, fecha_hora_inicio_campana__lte=ahora, fecha_hora_fin_campana__gt=ahora,
        lugares_en_campana__lugar=lugar, lugares_en_campana__estado_participacion=opciones.ParticipacionCampana.ACEPTADA,
    ).distinct())


def descuento_del_cupon(cupon, monto):
    if cupon is None:
        return 0
    if cupon.tipo_descuento == opciones.TipoDescuento.PORCENTAJE:
        descuento = monto * cupon.valor_descuento // 100
    else:
        descuento = cupon.valor_descuento
    return min(descuento, monto)


def calcular_total(modalidad, personas, noches, adicionales, cupon=None, campana=None):
    por_cupos = modalidad.tipo_ocupacion == opciones.TipoOcupacion.POR_CUPOS
    es_unidad = hasattr(modalidad, 'nombre_unidad')
    base = modalidad.precio_base_pesos
    if por_cupos:
        base *= personas
    if es_unidad:
        base *= noches
    detalle = []
    for servicio in adicionales:
        subtotal = subtotal_adicional(servicio, personas, noches if es_unidad else 1)
        detalle.append((servicio, subtotal))
    total_adicionales = sum(s for _, s in detalle)
    subtotal = base + total_adicionales
    descuento_cupon = descuento_del_cupon(cupon, subtotal)
    candidatas = campana if isinstance(campana, (list, tuple)) else ([campana] if campana else [])
    campana = max(candidatas, key=lambda c: c.descuento_sobre(subtotal), default=None)
    descuento_campana = campana.descuento_sobre(subtotal) if campana else 0
    usa_campana = descuento_campana > descuento_cupon
    descuento = max(descuento_cupon, descuento_campana)
    return {
        'base': base,
        'adicionales': total_adicionales,
        'detalle_adicionales': detalle,
        'descuento': descuento,
        'cupon': None if usa_campana else (cupon if descuento_cupon else None),
        'campana': campana if usa_campana else None,
        'total': max(0, subtotal - descuento),
    }
