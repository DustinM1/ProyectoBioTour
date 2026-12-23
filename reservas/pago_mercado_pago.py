import datetime
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from catalogos import opciones
from cuentas.avisos import crear_aviso
from pagos import mercado_pago

from .models import ConfiguracionReservas, OrdenPagoReserva, Reserva

E = opciones.EstadoReserva
EP = opciones.EstadoPagoMercadoPago
MP = opciones.MedioPagoReserva
CERRADAS = ('canceled', 'expired', 'failed')


class NoSePuedePagar(Exception):
    pass


def modo():
    return settings.MP_MODE


def acepta_mercado_pago(lugar):
    return bool(lugar.emprendedor.pago_tarjeta_autorizado)


def acepta_transferencia(lugar):
    return bool(lugar.datos_bancarios_completos)


def medios_disponibles(lugar):
    medios = []
    if acepta_transferencia(lugar):
        medios.append(MP.TRANSFERENCIA)
    if acepta_mercado_pago(lugar):
        medios.append(MP.MERCADO_PAGO)
    return medios


def cargo_por_tarjeta(total):
    porcentaje = ConfiguracionReservas.obtener().cargo_tarjeta_porcentaje
    return int((Decimal(total) * Decimal(porcentaje) / 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _orden_vigente(reserva):
    orden = reserva.ordenes_pago.filter(modo_pago_mercado_pago=modo()).last()
    if orden and orden.estado_orden_mercado_pago in CERRADAS:
        return None
    if orden and orden.monto_orden_pesos != reserva.precio_total_pesos:
        return None
    return orden


def iniciar_pago(reserva):
    with transaction.atomic():
        reserva = Reserva.objects.select_for_update().get(pk=reserva.pk)
        if not reserva.espera_pago_mercado_pago:
            raise NoSePuedePagar('Esta reserva ya no espera un pago con Mercado Pago.')
        if reserva.plazo_subir_comprobante and reserva.plazo_subir_comprobante < timezone.now():
            raise NoSePuedePagar('Se venció el plazo para pagar. La reserva se va a liberar.')
        orden = _orden_vigente(reserva)
        if orden is None:
            retorno = (settings.PUBLIC_BASE_URL + reverse('reservas:retorno_mercado_pago', args=[reserva.codigo_reserva])
                       if settings.PUBLIC_BASE_URL else '')
            orden = OrdenPagoReserva.objects.create(
                reserva=reserva, modo_pago_mercado_pago=modo(), monto_orden_pesos=reserva.precio_total_pesos,
                datos_solicitud_orden=mercado_pago.datos_orden(
                    reserva.precio_total_pesos, reserva.codigo_reserva, f'Reserva {reserva.codigo_reserva} · {reserva.lugar}', retorno),
            )
    if modo() == 'demo':
        return reverse('reservas:pago_simulado', args=[reserva.codigo_reserva])
    if not orden.id_orden_mercado_pago:
        datos = mercado_pago.crear_orden(settings.MP_ACCESS_TOKEN, settings.MP_TEST_USER_ID,
                                         orden.datos_solicitud_orden, orden.clave_idempotencia)
        with transaction.atomic():
            orden = OrdenPagoReserva.objects.select_for_update().get(pk=orden.pk)
            if not orden.id_orden_mercado_pago:
                orden.id_orden_mercado_pago = datos['id']
                orden.url_checkout = datos['checkout_url']
                orden.estado_orden_mercado_pago = datos.get('status', 'created')
                orden.save(update_fields=['id_orden_mercado_pago', 'url_checkout', 'estado_orden_mercado_pago',
                                          'fecha_hora_actualizacion_orden'])
    return orden.url_checkout


CONFIRMADA = 'confirmada'
FUERA_DE_PLAZO = 'fuera_de_plazo'
YA_REGISTRADO = 'ya_registrado'


def acreditar(reserva, orden, id_pago):
    from . import correos, servicios
    with transaction.atomic():
        reserva = Reserva.objects.select_for_update().get(pk=reserva.pk)
        if reserva.estado_pago_mercado_pago in (EP.APROBADO, EP.REEMBOLSADO):
            return YA_REGISTRADO
        if reserva.estado_reserva != E.ESPERANDO_PAGO:
            reserva.estado_pago_mercado_pago = EP.APROBADO
            reserva.id_pago_mercado_pago = id_pago
            reserva.fecha_hora_pago_mercado_pago = timezone.now()
            reserva.save()
            servicios.registrar_evento(reserva, None, 'Mercado Pago aprobó un pago de una reserva que ya no estaba vigente',
                                       'Hay que devolverlo.')
            for admin in servicios._administradoras():
                crear_aviso(admin, 'pago_fuera_de_plazo',
                            f'Mercado Pago aprobó el pago de la reserva {reserva.codigo_reserva}, que ya estaba '
                            f'{reserva.get_estado_reserva_display().lower()}. Hay que devolverlo.', reserva=reserva)
            return FUERA_DE_PLAZO
        ahora = timezone.now()
        reserva.estado_pago_mercado_pago = EP.APROBADO
        reserva.id_pago_mercado_pago = id_pago
        reserva.fecha_hora_pago_mercado_pago = ahora
        reserva.estado_reserva = E.ACEPTADA
        reserva.fecha_hora_respuesta_pyme = ahora
        fin = reserva.fecha_salida if reserva.es_de_unidad else reserva.fecha_actividad
        reserva.fecha_limite_evaluacion = fin + datetime.timedelta(days=settings.BIOTOUR_DIAS_PARA_EVALUAR)
        reserva.save()
        if orden.modo_pago_mercado_pago == 'demo':
            OrdenPagoReserva.objects.filter(pk=orden.pk).update(estado_orden_mercado_pago='demo_aprobado')
            orden.estado_orden_mercado_pago = 'demo_aprobado'
        texto_modo = ' (simulado, no se movió dinero)' if orden.modo_pago_mercado_pago == 'demo' else ' (ambiente de prueba)'
        servicios.registrar_evento(reserva, reserva.viajero.usuario, 'Pagada con Mercado Pago y confirmada', f'Pago {id_pago}{texto_modo}')
    crear_aviso(servicios._usuario_pyme(reserva), 'reserva_nueva',
                f'Nueva reserva {reserva.codigo_reserva} en {reserva.lugar}: {reserva.modalidad}. Ya está pagada con Mercado Pago '
                'y confirmada; no tienes que revisar un comprobante.', reserva=reserva, lugar=reserva.lugar)
    crear_aviso(servicios._usuario_viajero(reserva), 'reserva_aceptada',
                f'¡Tu pago se aprobó! La reserva {reserva.codigo_reserva} está confirmada. Ya puedes ver tu voucher.',
                reserva=reserva, lugar=reserva.lugar)
    correos.enviar_voucher(reserva)
    return CONFIRMADA


def rechazo(reserva, orden):
    from . import servicios
    cambiadas = Reserva.objects.filter(pk=reserva.pk).exclude(
        estado_pago_mercado_pago__in=(EP.APROBADO, EP.REEMBOLSADO)).update(estado_pago_mercado_pago=EP.RECHAZADO)
    if cambiadas:
        reserva.estado_pago_mercado_pago = EP.RECHAZADO
        servicios.registrar_evento(reserva, reserva.viajero.usuario, 'Mercado Pago rechazó el pago',
                                   'Puede intentar otra vez antes de que venza el plazo.')
    return bool(cambiadas)


def pago_simulado(reserva, aprobado):
    if modo() != 'demo':
        raise NoSePuedePagar('La simulación solo existe en modo demo.')
    with transaction.atomic():
        reserva = Reserva.objects.select_for_update().get(pk=reserva.pk)
        orden = reserva.ordenes_pago.filter(modo_pago_mercado_pago='demo').last()
        if orden is None or not reserva.espera_pago_mercado_pago:
            raise NoSePuedePagar('Esta reserva no tiene un pago por hacer.')
        if reserva.plazo_subir_comprobante and reserva.plazo_subir_comprobante < timezone.now():
            raise NoSePuedePagar('Se venció el plazo para pagar. La reserva se va a liberar.')
        if aprobado:
            return acreditar(reserva, orden, f'DEMO-{reserva.codigo_reserva}-{orden.pk}') == CONFIRMADA
        if rechazo(reserva, orden):
            OrdenPagoReserva.objects.filter(pk=orden.pk).update(estado_orden_mercado_pago='demo_rechazado')
    return False


def conciliar(orden):
    if modo() != 'test' or orden.modo_pago_mercado_pago != 'test' or not orden.id_orden_mercado_pago:
        raise mercado_pago.ErrorMercadoPago('No hay una orden de prueba de Mercado Pago para consultar.')
    datos = mercado_pago.consultar_orden(settings.MP_ACCESS_TOKEN, settings.MP_TEST_USER_ID, orden.id_orden_mercado_pago)
    orden.estado_orden_mercado_pago = datos.get('status', 'unknown')
    orden.save(update_fields=['estado_orden_mercado_pago', 'fecha_hora_actualizacion_orden'])
    reserva = orden.reserva
    if mercado_pago.esta_pagada(datos, orden.id_orden_mercado_pago, reserva.codigo_reserva, orden.monto_orden_pesos):
        resultado = acreditar(reserva, orden, orden.id_orden_mercado_pago)
        return {CONFIRMADA: 'aprobado', FUERA_DE_PLAZO: 'fuera_de_plazo', YA_REGISTRADO: 'ya_registrado'}[resultado]
    reserva.refresh_from_db(fields=['estado_pago_mercado_pago'])
    if reserva.estado_pago_mercado_pago in (EP.APROBADO, EP.REEMBOLSADO):
        return 'ya_registrado'
    if orden.estado_orden_mercado_pago in CERRADAS or datos.get('status_detail') in ('rejected', 'cc_rejected_other_reason'):
        return 'rechazado' if rechazo(reserva, orden) else 'ya_registrado'
    return 'pendiente'


def reembolsar_si_corresponde(reserva, usuario):
    from . import servicios
    if not (reserva.es_mercado_pago and reserva.estado_pago_mercado_pago == EP.APROBADO and reserva.monto_devolucion_pesos):
        return False
    reserva.estado_pago_mercado_pago = EP.REEMBOLSADO
    reserva.fecha_hora_devolucion = timezone.now()
    reserva.save(update_fields=['estado_pago_mercado_pago', 'fecha_hora_devolucion'])
    monto = f'{reserva.monto_devolucion_pesos:,}'.replace(',', '.')
    servicios.registrar_evento(reserva, usuario, 'Devolución por Mercado Pago',
                               f'${monto} a la misma tarjeta (simulado en esta versión, no se movió dinero).')
    crear_aviso(servicios._usuario_viajero(reserva), 'devolucion_registrada',
                f'Se devolvieron ${monto} de tu reserva {reserva.codigo_reserva} a la tarjeta con que pagaste en Mercado Pago.',
                reserva=reserva, lugar=reserva.lugar)
    return True
