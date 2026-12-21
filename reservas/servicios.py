"""
Acciones sobre las reservas, en un solo lugar (equipo B, Integrantes 3 y 4).

Las vistas del viajero y del emprendedor llaman a estas funciones. Cada una:
- revisa que el cambio se pueda hacer en el estado actual,
- guarda los datos,
- deja el aviso a la otra persona (crear_aviso, Integrante 1),
- y deja la fila en el historial cuando afecta a otra persona (regla 2).
"""
import datetime

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from catalogos import opciones
from cuentas.avisos import crear_aviso
from panel.models import HistorialDeAccion

from . import reglas
from .models import Reserva, ServicioComplementarioDeLaReserva

E = opciones.EstadoReserva


class NoSePuede(Exception):
    """El cambio no se puede hacer. El mensaje se muestra tal cual a la persona."""


def _usuario_pyme(reserva):
    return reserva.lugar.emprendedor.usuario


def _usuario_viajero(reserva):
    return reserva.viajero.usuario


# ---------------------------------------------------------------------------
# Crear la reserva (Integrante 3)
# ---------------------------------------------------------------------------

def crear_reserva(viajero, datos, adicionales, cupon=None):
    """
    Guarda la reserva con los datos CONGELADOS (política, horas, precios de los adicionales).
    datos: {'modalidad', 'adultos', 'ninos', y 'llegada'+'salida' o 'fecha'+'hora'}.
    Revisa otra vez la disponibilidad dentro de la transacción, por si alguien reservó mientras tanto.
    """
    modalidad = datos['modalidad']
    lugar = modalidad.lugar
    es_unidad = hasattr(modalidad, 'nombre_unidad')
    personas = datos['adultos'] + datos['ninos']
    with transaction.atomic():
        if es_unidad:
            noches = reglas.cantidad_de_noches(datos['llegada'], datos['salida'])
            if not reglas.unidad_disponible(modalidad, datos['llegada'], datos['salida'], personas):
                raise NoSePuede('Esas fechas ya no están disponibles. Elige otras.')
        else:
            noches = 1
            if reglas.cupos_disponibles_actividad(modalidad, datos['fecha'], datos['hora']) < personas:
                raise NoSePuede('Ya no quedan cupos suficientes a esa hora. Elige otra hora u otro día.')
        from contenido.models import CampanaDescuento
        calculo = reglas.calcular_total(modalidad, personas, noches, adicionales, cupon, CampanaDescuento.vigente_para(lugar))
        ahora = timezone.now()
        reserva = Reserva(
            viajero=viajero, lugar=lugar, medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA,
            politica_cancelacion_al_reservar=lugar.politica_cancelacion,
            cantidad_adultos=datos['adultos'], cantidad_ninos=datos['ninos'],
            precio_total_pesos=calculo['total'], cupon=calculo['cupon'], campana_descuento=calculo['campana'],
            descuento_aplicado_pesos=calculo['descuento'],
            estado_reserva=E.ESPERANDO_PAGO, fecha_hora_solicitud_reserva=ahora,
            plazo_subir_comprobante=ahora + datetime.timedelta(hours=settings.BIOTOUR_HORAS_PARA_SUBIR_COMPROBANTE),
        )
        if es_unidad:
            reserva.unidad_reservable = modalidad
            reserva.fecha_llegada, reserva.fecha_salida = datos['llegada'], datos['salida']
            reserva.hora_ingreso_reserva, reserva.hora_salida_reserva = modalidad.hora_ingreso, modalidad.hora_salida
        else:
            reserva.servicio_recreativo = modalidad
            reserva.fecha_actividad, reserva.hora_inicio_actividad = datos['fecha'], datos['hora']
            reserva.hora_fin_actividad = modalidad.hora_termino(datos['hora'])
        reserva.save()
        for servicio, subtotal in calculo['detalle_adicionales']:
            ServicioComplementarioDeLaReserva.objects.create(
                reserva=reserva, servicio_complementario=servicio, cantidad_contratada=1,
                precio_unitario_pesos=servicio.precio_servicio_pesos, subtotal_pesos=subtotal,
            )
    crear_aviso(
        _usuario_pyme(reserva), 'reserva_nueva',
        f'Nueva reserva {reserva.codigo_reserva} en {lugar}: {reserva.modalidad}. El viajero debe subir el comprobante de la transferencia.',
        reserva=reserva, lugar=lugar,
    )
    return reserva


def subir_comprobante(reserva, archivo):
    if reserva.estado_reserva != E.ESPERANDO_PAGO:
        raise NoSePuede('Esta reserva ya no espera un comprobante.')
    reserva.archivo_comprobante_transferencia = archivo
    reserva.fecha_hora_subida_comprobante = timezone.now()
    reserva.estado_reserva = E.PENDIENTE_CONFIRMACION
    reserva.save()
    crear_aviso(
        _usuario_pyme(reserva), 'comprobante_recibido',
        f'El viajero subió el comprobante de la reserva {reserva.codigo_reserva}. Revísalo y acepta la reserva.',
        reserva=reserva, lugar=reserva.lugar,
    )


# ---------------------------------------------------------------------------
# Cancelar (viajero: Integrante 3 · pyme: Integrante 4)
# ---------------------------------------------------------------------------

def puede_cancelar(reserva):
    return reserva.estado_reserva in (E.ESPERANDO_PAGO, E.PENDIENTE_CONFIRMACION, E.ACEPTADA) and \
        reglas.inicio_del_servicio(reserva) > timezone.now()


def cancelar(reserva, quien, usuario, motivo):
    """Regla 21: el viajero recibe el tramo de su política congelada; si cancela la pyme, el 100 %."""
    if not puede_cancelar(reserva):
        raise NoSePuede('Esta reserva ya no se puede cancelar.')
    ahora = timezone.now()
    if reserva.estado_reserva == E.ESPERANDO_PAGO:
        porcentaje, monto = 0, 0  # Todavía no pagó: no hay nada que devolver.
    else:
        porcentaje, monto = reglas.devolucion_por_cancelacion(reserva, quien, ahora)
    reserva.estado_reserva = E.CANCELADA
    reserva.cancelada_por = quien
    reserva.motivo_cancelacion = motivo
    reserva.fecha_hora_solicitud_cancelacion = ahora
    reserva.fecha_hora_respuesta_cancelacion = ahora
    reserva.porcentaje_devolucion_aplicado = porcentaje
    reserva.monto_devolucion_pesos = monto
    reserva.save()
    texto_devolucion = f' Se devuelve el {porcentaje} %.' if monto else ''
    if quien == opciones.QuienCancelaReserva.VIAJERO:
        crear_aviso(_usuario_pyme(reserva), 'reserva_cancelada',
                    f'El viajero canceló la reserva {reserva.codigo_reserva}.{texto_devolucion} Motivo: {motivo}',
                    reserva=reserva, lugar=reserva.lugar)
    else:
        crear_aviso(_usuario_viajero(reserva), 'reserva_cancelada',
                    f'{reserva.lugar} canceló tu reserva {reserva.codigo_reserva}.{texto_devolucion} Motivo: {motivo}',
                    reserva=reserva, lugar=reserva.lugar)
    HistorialDeAccion.registrar(usuario, 'Canceló una reserva', reserva, motivo, seccion='Reservas')
    return porcentaje, monto


# ---------------------------------------------------------------------------
# Acciones de la pyme (Integrante 4)
# ---------------------------------------------------------------------------

def aceptar(reserva, usuario):
    if reserva.estado_reserva != E.PENDIENTE_CONFIRMACION:
        raise NoSePuede('Solo se acepta una reserva que tiene el comprobante subido.')
    reserva.estado_reserva = E.ACEPTADA
    reserva.fecha_hora_respuesta_pyme = timezone.now()
    reserva.usuario_que_respondio = usuario
    # Último día para evaluar: desde que termina el servicio (regla 22).
    fin = reserva.fecha_salida if reserva.es_de_unidad else reserva.fecha_actividad
    reserva.fecha_limite_evaluacion = fin + datetime.timedelta(days=settings.BIOTOUR_DIAS_PARA_EVALUAR)
    reserva.save()
    crear_aviso(_usuario_viajero(reserva), 'reserva_aceptada',
                f'¡{reserva.lugar} aceptó tu reserva {reserva.codigo_reserva}! Ya puedes ver tu voucher.',
                reserva=reserva, lugar=reserva.lugar)
    HistorialDeAccion.registrar(usuario, 'Aceptó una reserva', reserva, seccion='Reservas')


def servicio_terminado(reserva):
    if reserva.es_de_unidad:
        fin = timezone.make_aware(datetime.datetime.combine(reserva.fecha_salida, reserva.hora_salida_reserva))
    else:
        fin = timezone.make_aware(datetime.datetime.combine(reserva.fecha_actividad, reserva.hora_fin_actividad))
    return fin <= timezone.now()


def marcar_no_se_presento(reserva, usuario, motivo):
    if reserva.estado_reserva != E.ACEPTADA or reglas.inicio_del_servicio(reserva) > timezone.now():
        raise NoSePuede('Solo se marca "no se presentó" en una reserva aceptada, después de la hora de llegada.')
    reserva.estado_reserva = E.NO_SE_PRESENTO
    reserva.save()
    crear_aviso(_usuario_viajero(reserva), 'no_se_presento',
                f'{reserva.lugar} marcó que no llegaste a tu reserva {reserva.codigo_reserva}. Si es un error, escríbenos. Motivo: {motivo}',
                reserva=reserva, lugar=reserva.lugar)
    HistorialDeAccion.registrar(usuario, 'Marcó que el viajero no se presentó', reserva, motivo, seccion='Reservas')


def registrar_devolucion(reserva, usuario, archivo):
    if reserva.estado_reserva != E.CANCELADA or not reserva.monto_devolucion_pesos:
        raise NoSePuede('Esta reserva no tiene una devolución pendiente.')
    reserva.archivo_comprobante_devolucion = archivo
    reserva.fecha_hora_devolucion = timezone.now()
    reserva.save()
    crear_aviso(_usuario_viajero(reserva), 'devolucion_registrada',
                f'{reserva.lugar} registró la devolución de tu reserva {reserva.codigo_reserva}.',
                reserva=reserva, lugar=reserva.lugar)
    HistorialDeAccion.registrar(usuario, 'Registró una devolución', reserva, seccion='Reservas')


def expirar_sin_comprobante(momento=None):
    """
    Reservas que esperaban el comprobante y se pasó el plazo: quedan canceladas y liberan las fechas (regla 19).
    Lo corre "python manage.py actualizar_programados". Devuelve cuántas expiraron.
    """
    momento = momento or timezone.now()
    vencidas = Reserva.objects.filter(estado_reserva=E.ESPERANDO_PAGO, plazo_subir_comprobante__lt=momento)
    total = 0
    for reserva in vencidas.select_related('viajero__usuario', 'lugar'):
        reserva.estado_reserva = E.CANCELADA
        reserva.motivo_cancelacion = 'Se venció el plazo para subir el comprobante de la transferencia.'
        reserva.fecha_hora_solicitud_cancelacion = momento
        reserva.porcentaje_devolucion_aplicado = 0
        reserva.monto_devolucion_pesos = 0
        reserva.save()
        crear_aviso(_usuario_viajero(reserva), 'reserva_expirada',
                    f'Tu reserva {reserva.codigo_reserva} se canceló porque no alcanzaste a subir el comprobante.',
                    reserva=reserva, lugar=reserva.lugar)
        total += 1
    return total
