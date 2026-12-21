"""
Reglas de negocio de las reservas (modelo 9.5). Se usan desde las vistas y se prueban en tests.py.

Las funciones marcadas "LISTA" ya funcionan. Las marcadas "POR HACER" tienen escrito qué
deben hacer y a qué integrante le toca. Al terminar una, quita el NotImplementedError,
quita el @skip de su prueba en tests.py y asegúrate de que la prueba pase.
"""
import datetime
import math

from django.utils import timezone

from catalogos import opciones

# Estados que ocupan fechas o cupos (una reserva cancelada o con no_se_presento ya no ocupa).
ESTADOS_QUE_OCUPAN = (
    opciones.EstadoReserva.ESPERANDO_PAGO,
    opciones.EstadoReserva.PENDIENTE_CONFIRMACION,
    opciones.EstadoReserva.PAGO_OBSERVADO,   # mientras el viajero corrige el comprobante, las fechas siguen apartadas
    opciones.EstadoReserva.ACEPTADA,
)


# ---------------------------------------------------------------------------
# LISTAS
# ---------------------------------------------------------------------------

def cantidad_de_noches(fecha_llegada, fecha_salida):
    """Noches entre la llegada y la salida. Si llega y sale el mismo día (jornada), cuenta 1."""
    return max(1, (fecha_salida - fecha_llegada).days)


def subtotal_adicional(servicio, cantidad_personas, noches=1, cantidad_contratada=1):
    """
    Subtotal de un servicio complementario según su tipo de cobro (tabla servicios_complementarios).
    - incluido: 0
    - por_reserva: precio x cantidad_contratada
    - por_persona: precio x personas
    - por_noche: precio x noches
    """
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
    """Momento desde el que se cuentan los plazos de cancelación (regla 21)."""
    if reserva.es_de_unidad:
        fecha, hora = reserva.fecha_llegada, reserva.hora_ingreso_reserva
    else:
        fecha, hora = reserva.fecha_actividad, reserva.hora_inicio_actividad
    return timezone.make_aware(datetime.datetime.combine(fecha, hora))


def horas_de_anticipacion(reserva, momento_cancelacion=None):
    """Horas completas entre la solicitud de cancelación y el ingreso o inicio de la actividad."""
    momento_cancelacion = momento_cancelacion or timezone.now()
    diferencia = inicio_del_servicio(reserva) - momento_cancelacion
    return max(0, math.floor(diferencia.total_seconds() / 3600))


def devolucion_por_cancelacion(reserva, cancelada_por, momento_cancelacion=None):
    """
    Regla 21. Devuelve (porcentaje, monto_en_pesos).
    - Si cancela la pyme: 100 %.
    - Si cancela el viajero: el tramo de la política CONGELADA al reservar.
    """
    if cancelada_por == opciones.QuienCancelaReserva.EMPRENDEDOR:
        porcentaje = 100
    else:
        horas = horas_de_anticipacion(reserva, momento_cancelacion)
        porcentaje = reserva.politica_cancelacion_al_reservar.porcentaje_para(horas)
    monto = reserva.precio_total_pesos * porcentaje // 100
    return porcentaje, monto


# ---------------------------------------------------------------------------
# HECHAS (antes "POR HACER" del Integrante 3)
# ---------------------------------------------------------------------------

def _se_cruzan(inicio_a, fin_a, inicio_b, fin_b):
    """Dos rangos [inicio, fin) se cruzan. El fin de uno puede ser el inicio del otro."""
    return inicio_a < fin_b and fin_a > inicio_b


def _bloqueos_que_cruzan(filtro_bloqueo, fecha_inicio, fecha_fin_inclusive):
    """Bloqueos (días completos) que tocan alguno de los días entre fecha_inicio y fecha_fin_inclusive."""
    from fichas.models import FechaBloqueada
    return FechaBloqueada.objects.filter(
        fecha_inicio_bloqueo__lte=fecha_fin_inclusive, fecha_fin_bloqueo__gte=fecha_inicio, **filtro_bloqueo,
    )


def unidad_disponible(unidad, fecha_llegada, fecha_salida, personas=1, excluir_reserva=None):
    """
    Regla 20, unidades. True si la unidad se puede reservar entre esas fechas.
    - No hay fechas bloqueadas de la unidad en las noches pedidas (la noche de salida no se ocupa).
    - Ocupación completa: ninguna otra reserva que ocupe se cruza.
    - Por cupos: las personas de las reservas que se cruzan más las nuevas no superan la capacidad.
    """
    from .models import Reserva
    ultima_noche = fecha_salida - datetime.timedelta(days=1) if fecha_salida > fecha_llegada else fecha_llegada
    if _bloqueos_que_cruzan({'unidad_reservable': unidad}, fecha_llegada, ultima_noche).exists():
        return False
    reservas = Reserva.objects.filter(
        unidad_reservable=unidad, estado_reserva__in=ESTADOS_QUE_OCUPAN,
        fecha_llegada__lt=max(fecha_salida, fecha_llegada + datetime.timedelta(days=1)), fecha_salida__gt=fecha_llegada,
    )
    if excluir_reserva is not None:
        reservas = reservas.exclude(pk=excluir_reserva.pk)
    if unidad.tipo_ocupacion == opciones.TipoOcupacion.OCUPACION_COMPLETA:
        return not reservas.exists()
    ocupadas = sum(r.total_personas for r in reservas)
    return ocupadas + personas <= unidad.capacidad_personas


def cupos_disponibles_actividad(actividad, fecha, hora_inicio, excluir_reserva=None):
    """
    Regla 20, actividades. Cuántas personas más caben ese día a esa hora.
    - Bloqueo de la actividad el día completo: 0. Cierre por horas que se topa con ese horario: 0.
    - Por cupos: capacidad menos las personas de las reservas con la misma fecha y hora de inicio.
    - Ocupación completa: 0 si otra reserva se topa en horario; si no, la capacidad.
    """
    from .models import Reserva
    bloqueos = _bloqueos_que_cruzan({'servicio_recreativo': actividad}, fecha, fecha)
    if bloqueos.filter(hora_inicio_bloqueo__isnull=True).exists():
        return 0  # cerrada el día completo
    fin_pedido = actividad.hora_termino(hora_inicio)
    for b in bloqueos.filter(hora_inicio_bloqueo__isnull=False):
        if _se_cruzan(hora_inicio, fin_pedido, b.hora_inicio_bloqueo, b.hora_fin_bloqueo):
            return 0  # cerrada justo en ese horario (cierre por horas, equipo B)
    reservas = Reserva.objects.filter(servicio_recreativo=actividad, fecha_actividad=fecha, estado_reserva__in=ESTADOS_QUE_OCUPAN)
    if excluir_reserva is not None:
        reservas = reservas.exclude(pk=excluir_reserva.pk)
    if actividad.tipo_ocupacion == opciones.TipoOcupacion.OCUPACION_COMPLETA:
        fin = actividad.hora_termino(hora_inicio)
        for r in reservas:
            if _se_cruzan(hora_inicio, fin, r.hora_inicio_actividad, r.hora_fin_actividad):
                return 0
        return actividad.capacidad_personas
    ocupadas = sum(r.total_personas for r in reservas.filter(hora_inicio_actividad=hora_inicio))
    return max(0, actividad.capacidad_personas - ocupadas)


def hora_dentro_del_horario(actividad, hora_inicio):
    """
    Regla 10. True si empieza dentro del horario y termina antes del cierre.
    Ej.: opera de 09:00 a 20:00 y dura 3 horas -> la última hora de inicio posible es 17:00.
    """
    return (
        hora_inicio >= actividad.hora_inicio_operacion
        and actividad.hora_termino(hora_inicio) <= actividad.hora_fin_operacion
        and actividad.hora_termino(hora_inicio) > hora_inicio  # no pasa de medianoche
    )


def horas_de_inicio_validas(actividad, cada_minutos=30):
    """Lista de horas de inicio que caben en el horario (para elegir de una lista, no escribir la hora)."""
    horas = []
    actual = datetime.datetime.combine(datetime.date.today(), actividad.hora_inicio_operacion)
    cierre = datetime.datetime.combine(datetime.date.today(), actividad.hora_fin_operacion)
    while actual <= cierre:
        if hora_dentro_del_horario(actividad, actual.time()):
            horas.append(actual.time())
        actual += datetime.timedelta(minutes=cada_minutos)
    return horas


def descuento_del_cupon(cupon, monto):
    """Descuento en pesos de un cupón sobre un monto (porcentaje o monto fijo), sin pasar del monto."""
    if cupon is None:
        return 0
    if cupon.tipo_descuento == opciones.TipoDescuento.PORCENTAJE:
        descuento = monto * cupon.valor_descuento // 100
    else:
        descuento = cupon.valor_descuento
    return min(descuento, monto)


def calcular_total(modalidad, personas, noches, adicionales, cupon=None, campana=None):
    """
    Total calculado en el SERVIDOR (nunca se usa el total que manda el navegador).
    - modalidad: una UnidadReservable o un ServicioRecreativo.
    - adicionales: lista de ServicioComplementario elegidos.
    Unidad completa: precio x noches. Unidad por cupos: precio x personas x noches.
    Actividad por cupos: precio x personas. Actividad completa: precio.
    Devuelve {'base', 'adicionales', 'detalle_adicionales', 'descuento', 'total'}.
    """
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
