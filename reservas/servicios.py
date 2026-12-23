import datetime
import hashlib

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from catalogos import opciones
from cuentas.avisos import crear_aviso
from panel.models import HistorialDeAccion

from . import correos, reglas
from .models import ComprobanteTransferencia, EventoReserva, ReprogramacionReserva, Reserva, ServicioComplementarioDeLaReserva

E = opciones.EstadoReserva


class NoSePuede(Exception):
    pass


def _usuario_pyme(reserva):
    return reserva.lugar.emprendedor.usuario


def _administradoras():
    from cuentas.models import Usuario
    return Usuario.objects.filter(rol_usuario=opciones.RolUsuario.ADMINISTRADORA, estado_cuenta=opciones.EstadoCuenta.ACTIVA)


def _usuario_viajero(reserva):
    return reserva.viajero.usuario


def registrar_evento(reserva, usuario, accion, detalle=''):
    return EventoReserva.objects.create(reserva=reserva, usuario_que_actuo=usuario, accion_reserva=accion[:80],
                                        detalle_evento_reserva=detalle or None)


def _bloquear(reserva):
    Reserva.objects.select_for_update().only('pk').get(pk=reserva.pk)
    reserva.refresh_from_db()
    if hasattr(reserva, '_prefetched_objects_cache'):
        reserva._prefetched_objects_cache = {}
    return reserva


def _bloquear_modalidad(modalidad):
    return type(modalidad).objects.select_for_update(of=('self',)).select_related(
        'lugar__emprendedor', 'lugar__politica_cancelacion').get(pk=modalidad.pk)


def _sigue_reservable(modalidad):
    from fichas.models import LugarTuristico
    activa = modalidad.unidad_activa if hasattr(modalidad, 'nombre_unidad') else modalidad.servicio_recreativo_activo
    return bool(activa) and modalidad.lugar.emprendedor.puede_tener_reservas and \
        LugarTuristico.objects.visibles_en_portal().filter(pk=modalidad.lugar_id, reservas_habilitadas=True).exists()


def _nuevo_plazo_pago(desde=None):
    from .models import ConfiguracionReservas
    return (desde or timezone.now()) + datetime.timedelta(minutes=ConfiguracionReservas.obtener().plazo_pago_minutos)


def crear_reserva(viajero, datos, adicionales, cupon=None, medio=opciones.MedioPagoReserva.TRANSFERENCIA):
    from gestion.models import Cupon
    from .forms import buscar_cupon
    es_unidad = hasattr(datos['modalidad'], 'nombre_unidad')
    personas = datos['adultos'] + datos['ninos']
    with transaction.atomic():
        modalidad = _bloquear_modalidad(datos['modalidad'])
        lugar = modalidad.lugar
        if not _sigue_reservable(modalidad):
            raise NoSePuede('Este lugar ya no está recibiendo reservas por la página. Revisa la ficha o elige otro.')
        if personas > modalidad.capacidad_personas:
            raise NoSePuede(f'Caben como máximo {modalidad.capacidad_personas} personas.')
        if es_unidad:
            if datos['llegada'] < timezone.localdate():
                raise NoSePuede('La fecha de llegada ya pasó. Elige otras fechas.')
            if datos['salida'] <= datos['llegada']:
                raise NoSePuede('La salida tiene que ser después de la llegada.')
            noches = reglas.cantidad_de_noches(datos['llegada'], datos['salida'])
            if not reglas.unidad_disponible(modalidad, datos['llegada'], datos['salida'], personas):
                raise NoSePuede('Esas fechas ya no están disponibles. Elige otras.')
        else:
            noches = 1
            inicio = timezone.make_aware(datetime.datetime.combine(datos['fecha'], datos['hora']))
            if inicio <= timezone.now():
                raise NoSePuede('Esa hora ya pasó. Elige otro día u otra hora.')
            if datos['hora'] not in reglas.horas_de_inicio_validas(modalidad):
                raise NoSePuede('Esa hora ya no está dentro del horario de la actividad.')
            if reglas.cupos_disponibles_actividad(modalidad, datos['fecha'], datos['hora']) < personas:
                raise NoSePuede('Ya no quedan cupos suficientes a esa hora. Elige otra hora u otro día.')
        if cupon is not None:
            cupon = Cupon.objects.select_for_update().filter(pk=cupon.pk).first()
            cupon, error = buscar_cupon(cupon.codigo_cupon if cupon else '', modalidad)
            if error or cupon is None:
                raise NoSePuede(error or 'Ese cupón ya no está vigente.')
        calculo = reglas.calcular_total(modalidad, personas, noches, adicionales, cupon, reglas.campanas_vigentes(lugar))
        from . import pago_mercado_pago
        gratis = calculo['total'] == 0
        if gratis:
            medio = opciones.MedioPagoReserva.TRANSFERENCIA
        elif medio not in pago_mercado_pago.medios_disponibles(lugar):
            raise NoSePuede('Este lugar no recibe ese medio de pago. Elige otro.')
        con_tarjeta = medio == opciones.MedioPagoReserva.MERCADO_PAGO
        cargo = pago_mercado_pago.cargo_por_tarjeta(calculo['total']) if con_tarjeta else 0
        ahora = timezone.now()
        reserva = Reserva(
            viajero=viajero, lugar=lugar, medio_pago_reserva=medio, cargo_procesamiento_pesos=cargo,
            estado_pago_mercado_pago=opciones.EstadoPagoMercadoPago.PENDIENTE if con_tarjeta else None,
            politica_cancelacion_al_reservar=lugar.politica_cancelacion,
            cantidad_adultos=datos['adultos'], cantidad_ninos=datos['ninos'],
            precio_total_pesos=calculo['total'] + cargo, cupon=calculo['cupon'], campana_descuento=calculo['campana'],
            descuento_aplicado_pesos=calculo['descuento'],
            estado_reserva=E.ACEPTADA if gratis else E.ESPERANDO_PAGO, fecha_hora_solicitud_reserva=ahora,
            plazo_subir_comprobante=None if gratis else _nuevo_plazo_pago(ahora),
        )
        cuenta = lugar.cuenta_bancaria
        if cuenta and not con_tarjeta and not gratis:
            reserva.datos_cuenta_bancaria_al_reservar = cuenta.como_datos()
        if es_unidad:
            reserva.unidad_reservable = modalidad
            reserva.fecha_llegada, reserva.fecha_salida = datos['llegada'], datos['salida']
            reserva.hora_ingreso_reserva, reserva.hora_salida_reserva = modalidad.hora_ingreso, modalidad.hora_salida
        else:
            reserva.servicio_recreativo = modalidad
            reserva.fecha_actividad, reserva.hora_inicio_actividad = datos['fecha'], datos['hora']
            reserva.hora_fin_actividad = modalidad.hora_termino(datos['hora'])
        if gratis:
            reserva.fecha_hora_respuesta_pyme = ahora
            fin = reserva.fecha_salida if es_unidad else reserva.fecha_actividad
            reserva.fecha_limite_evaluacion = fin + datetime.timedelta(days=settings.BIOTOUR_DIAS_PARA_EVALUAR)
        reserva.save()
        for servicio, subtotal in calculo['detalle_adicionales']:
            ServicioComplementarioDeLaReserva.objects.create(
                reserva=reserva, servicio_complementario=servicio, cantidad_contratada=1,
                precio_unitario_pesos=servicio.precio_servicio_pesos, subtotal_pesos=subtotal,
            )
        registrar_evento(reserva, viajero.usuario, 'Reserva creada', f'Total {reserva.precio_total_pesos:,} pesos'.replace(',', '.'))
        if gratis:
            registrar_evento(reserva, None, 'Confirmada sin pago', 'El descuento cubrió el total: no había nada que pagar.')
    if gratis:
        crear_aviso(_usuario_pyme(reserva), 'reserva_nueva',
                    f'Nueva reserva {reserva.codigo_reserva} en {lugar}: {reserva.modalidad}. El descuento cubrió el total, '
                    'así que no hay pago que revisar: quedó confirmada.', reserva=reserva, lugar=lugar)
        crear_aviso(_usuario_viajero(reserva), 'reserva_aceptada',
                    f'Tu reserva {reserva.codigo_reserva} quedó confirmada. Ya puedes ver tu voucher.', reserva=reserva, lugar=lugar)
        correos.enviar_voucher(reserva)
    elif not con_tarjeta:
        crear_aviso(
            _usuario_pyme(reserva), 'reserva_nueva',
            f'Nueva reserva {reserva.codigo_reserva} en {lugar}: {reserva.modalidad}. El viajero debe subir el comprobante de la transferencia.',
            reserva=reserva, lugar=lugar,
        )
    return reserva


def huella(archivo):
    digest = hashlib.sha256()
    for trozo in archivo.chunks():
        digest.update(trozo)
    archivo.seek(0)
    return digest.hexdigest()


def subir_comprobante(reserva, archivo, numero_operacion='', titular='', usuario=None):
    codigo_huella = huella(archivo)
    ahora = timezone.now()
    try:
        with transaction.atomic():
            _bloquear(reserva)
            if not reserva.espera_comprobante:
                raise NoSePuede('Esta reserva ya no espera un comprobante.')
            if reserva.plazo_subir_comprobante and reserva.plazo_subir_comprobante < ahora:
                raise NoSePuede('Se venció el plazo para subir el comprobante. La reserva se va a liberar; si ya transferiste, '
                                'escríbele al lugar con tu comprobante.')
            if ComprobanteTransferencia.objects.filter(huella_archivo=codigo_huella).exists():
                raise NoSePuede('Ese mismo archivo ya se subió antes. Sube el comprobante de esta transferencia.')
            nuevo = ComprobanteTransferencia.objects.create(
                reserva=reserva, archivo_comprobante=archivo, huella_archivo=codigo_huella,
                numero_operacion=numero_operacion or 'sin número', titular_transferencia=titular or reserva.viajero.nombre_completo,
                fecha_hora_subida_comprobante=ahora,
            )
            habia_observacion = reserva.estado_reserva == E.PAGO_OBSERVADO
            reserva.archivo_comprobante_transferencia = nuevo.archivo_comprobante
            reserva.fecha_hora_subida_comprobante = ahora
            reserva.estado_reserva = E.PENDIENTE_CONFIRMACION
            reserva.save()
            registrar_evento(reserva, usuario or _usuario_viajero(reserva),
                             'Comprobante subido de nuevo' if habia_observacion else 'Comprobante subido',
                             f'Operación {numero_operacion}' if numero_operacion else '')
    except IntegrityError:
        raise NoSePuede('Ese mismo archivo ya se subió antes. Sube el comprobante de esta transferencia.')
    crear_aviso(
        _usuario_pyme(reserva), 'comprobante_recibido',
        f'El viajero subió {"un nuevo" if habia_observacion else "el"} comprobante de la reserva {reserva.codigo_reserva}. Revísalo y acepta la reserva.',
        reserva=reserva, lugar=reserva.lugar,
    )


def _revisar_comprobante(reserva, usuario, estado, nota=''):
    comprobante = reserva.comprobante_actual
    if comprobante:
        comprobante.estado_comprobante = estado
        comprobante.nota_revision_comprobante = nota or None
        comprobante.usuario_revisor = usuario
        comprobante.fecha_hora_revision_comprobante = timezone.now()
        comprobante.save()


def observar_pago(reserva, usuario, nota):
    if not (nota or '').strip():
        raise NoSePuede('Cuéntale al viajero qué pasó (por ejemplo: "no me ha llegado la transferencia").')
    with transaction.atomic():
        _bloquear(reserva)
        if reserva.estado_reserva != E.PENDIENTE_CONFIRMACION:
            raise NoSePuede('Solo se puede observar el pago de una reserva que tiene un comprobante por revisar.')
        _revisar_comprobante(reserva, usuario, opciones.EstadoComprobante.OBSERVADO, nota)
        reserva.estado_reserva = E.PAGO_OBSERVADO
        reserva.plazo_subir_comprobante = _nuevo_plazo_pago()
        reserva.save()
        registrar_evento(reserva, usuario, 'La pyme pidió revisar el pago', nota)
    crear_aviso(_usuario_viajero(reserva), 'pago_observado',
                f'{reserva.lugar} revisó tu pago de la reserva {reserva.codigo_reserva} y te pide: {nota} '
                f'Sube un nuevo comprobante antes del {timezone.localtime(reserva.plazo_subir_comprobante):%d-%m-%Y %H:%M}.',
                reserva=reserva, lugar=reserva.lugar)


def rechazar_pago(reserva, usuario, nota):
    if not (nota or '').strip():
        raise NoSePuede('Escribe el motivo. El viajero lo va a ver.')
    with transaction.atomic():
        _bloquear(reserva)
        if reserva.estado_reserva not in (E.PENDIENTE_CONFIRMACION, E.PAGO_OBSERVADO):
            raise NoSePuede('Esta reserva no tiene un pago por revisar.')
        _revisar_comprobante(reserva, usuario, opciones.EstadoComprobante.RECHAZADO, nota)
        reserva.estado_reserva = E.PAGO_RECHAZADO
        reserva.fecha_hora_respuesta_pyme = timezone.now()
        reserva.usuario_que_respondio = usuario
        reserva.save()
        _anular_reprogramaciones_pendientes(reserva, 'La pyme rechazó el pago.')
        registrar_evento(reserva, usuario, 'La pyme rechazó el pago', nota)
        HistorialDeAccion.registrar(usuario, 'Rechazó el pago de una reserva', reserva, nota, seccion='Reservas')
    crear_aviso(_usuario_viajero(reserva), 'pago_rechazado',
                f'{reserva.lugar} no recibió el pago de tu reserva {reserva.codigo_reserva} y la dio por terminada. Motivo: {nota} '
                'Si transferiste, escríbele al lugar o a BioTour con tu comprobante.',
                reserva=reserva, lugar=reserva.lugar)


def _anular_reprogramaciones_pendientes(reserva, motivo):
    anuladas = ReprogramacionReserva.objects.filter(
        reserva=reserva, estado_reprogramacion=opciones.EstadoReprogramacion.PENDIENTE,
    ).update(estado_reprogramacion=opciones.EstadoReprogramacion.ANULADA, fecha_hora_respuesta=timezone.now())
    if anuladas:
        registrar_evento(reserva, None, 'Se anuló la propuesta de otra fecha', motivo)
    return anuladas


def puede_cancelar(reserva):
    return reserva.estado_reserva in (E.ESPERANDO_PAGO, E.PENDIENTE_CONFIRMACION, E.PAGO_OBSERVADO, E.ACEPTADA) and \
        reglas.inicio_del_servicio(reserva) > timezone.now()


def cancelar(reserva, quien, usuario, motivo, aunque_haya_empezado=False):
    ahora = timezone.now()
    with transaction.atomic():
        _bloquear(reserva)
        if aunque_haya_empezado:
            if reserva.estado_reserva not in (E.PENDIENTE_CONFIRMACION, E.ACEPTADA):
                raise NoSePuede('Esta reserva ya no se puede cancelar.')
        elif not puede_cancelar(reserva):
            raise NoSePuede('Esta reserva ya no se puede cancelar.')
        if reserva.estado_reserva == E.ESPERANDO_PAGO and reserva.estado_pago_mercado_pago != opciones.EstadoPagoMercadoPago.APROBADO:
            porcentaje, monto = 0, 0
        elif quien != opciones.QuienCancelaReserva.VIAJERO:
            porcentaje, monto = 100, reserva.precio_total_pesos
        else:
            porcentaje, monto = reglas.devolucion_por_cancelacion(reserva, quien, ahora)
        sin_confirmar = (not reserva.es_mercado_pago and monto > 0
                         and reserva.estado_reserva in (E.PENDIENTE_CONFIRMACION, E.PAGO_OBSERVADO))
        reserva.estado_reserva = E.CANCELADA
        reserva.cancelada_por = quien
        reserva.motivo_cancelacion = motivo
        reserva.fecha_hora_solicitud_cancelacion = ahora
        reserva.fecha_hora_respuesta_cancelacion = ahora
        reserva.porcentaje_devolucion_aplicado = porcentaje
        reserva.monto_devolucion_pesos = monto
        reserva.save()
        _anular_reprogramaciones_pendientes(reserva, 'La reserva se canceló.')
        from . import pago_mercado_pago
        pago_mercado_pago.reembolsar_si_corresponde(reserva, usuario)
        HistorialDeAccion.registrar(usuario, 'Canceló una reserva', reserva, motivo, seccion='Reservas')
        if sin_confirmar:
            texto_devolucion = f' Si el pago llegó, se devuelve el {porcentaje} %.'
        else:
            texto_devolucion = f' Se devuelve el {porcentaje} %.' if monto else ''
        registrar_evento(reserva, usuario, 'Cancelada por el viajero' if quien == opciones.QuienCancelaReserva.VIAJERO else 'Cancelada por la pyme',
                         f'{motivo}{texto_devolucion}')
    if quien == opciones.QuienCancelaReserva.VIAJERO:
        extra = ' Confirma en la reserva si te llegó su transferencia.' if sin_confirmar else ''
        crear_aviso(_usuario_pyme(reserva), 'reserva_cancelada',
                    f'El viajero canceló la reserva {reserva.codigo_reserva}.{texto_devolucion} Motivo: {motivo}{extra}',
                    reserva=reserva, lugar=reserva.lugar)
    else:
        crear_aviso(_usuario_viajero(reserva), 'reserva_cancelada',
                    f'{reserva.lugar} canceló tu reserva {reserva.codigo_reserva}.{texto_devolucion} Motivo: {motivo}',
                    reserva=reserva, lugar=reserva.lugar)
    return porcentaje, monto


def confirmar_pago_de_cancelada(reserva, usuario, llego, nota=''):
    with transaction.atomic():
        _bloquear(reserva)
        if not reserva.devolucion_por_confirmar:
            raise NoSePuede('Esta reserva no tiene un pago por confirmar.')
        if llego:
            _revisar_comprobante(reserva, usuario, opciones.EstadoComprobante.APROBADO, nota)
            from .plazos import EVENTO_PAGO_CONFIRMADO_DESPUES
            registrar_evento(reserva, usuario, EVENTO_PAGO_CONFIRMADO_DESPUES, 'Ahora debe hacer la devolución.')
        else:
            if not (nota or '').strip():
                raise NoSePuede('Cuéntale al viajero qué pasó con el pago. Lo va a ver.')
            _revisar_comprobante(reserva, usuario, opciones.EstadoComprobante.RECHAZADO, nota)
            reserva.monto_devolucion_pesos = 0
            reserva.porcentaje_devolucion_aplicado = 0
            reserva.save(update_fields=['monto_devolucion_pesos', 'porcentaje_devolucion_aplicado'])
            registrar_evento(reserva, usuario, 'La pyme dice que el pago no llegó', nota)
    if llego:
        crear_aviso(_usuario_viajero(reserva), 'devolucion_pendiente',
                    f'{reserva.lugar} confirmó que recibió tu pago de la reserva cancelada {reserva.codigo_reserva}. '
                    f'Te devolverá ${reserva.monto_devolucion_pesos:,}'.replace(',', '.') + ' dentro de 3 días hábiles.',
                    reserva=reserva, lugar=reserva.lugar)
    else:
        crear_aviso(_usuario_viajero(reserva), 'pago_rechazado',
                    f'{reserva.lugar} dice que no le llegó el pago de tu reserva cancelada {reserva.codigo_reserva}, así que no hay '
                    f'devolución. Motivo: {nota} Si transferiste, escríbele al lugar o a BioTour con tu comprobante.',
                    reserva=reserva, lugar=reserva.lugar)


def aceptar(reserva, usuario):
    with transaction.atomic():
        _bloquear(reserva)
        if reserva.estado_reserva != E.PENDIENTE_CONFIRMACION:
            raise NoSePuede('Solo se acepta una reserva que tiene el comprobante subido.')
        reserva.estado_reserva = E.ACEPTADA
        reserva.fecha_hora_respuesta_pyme = timezone.now()
        reserva.usuario_que_respondio = usuario
        fin = reserva.fecha_salida if reserva.es_de_unidad else reserva.fecha_actividad
        reserva.fecha_limite_evaluacion = fin + datetime.timedelta(days=settings.BIOTOUR_DIAS_PARA_EVALUAR)
        reserva.save()
        HistorialDeAccion.registrar(usuario, 'Aceptó una reserva', reserva, seccion='Reservas')
        _revisar_comprobante(reserva, usuario, opciones.EstadoComprobante.APROBADO)
        registrar_evento(reserva, usuario, 'Pago aprobado y reserva aceptada')
    crear_aviso(_usuario_viajero(reserva), 'reserva_aceptada',
                f'¡{reserva.lugar} aceptó tu reserva {reserva.codigo_reserva}! Ya puedes ver tu voucher.',
                reserva=reserva, lugar=reserva.lugar)
    return correos.enviar_voucher(reserva)


def servicio_terminado(reserva):
    if reserva.es_de_unidad:
        fin = timezone.make_aware(datetime.datetime.combine(reserva.fecha_salida, reserva.hora_salida_reserva))
    else:
        fin = timezone.make_aware(datetime.datetime.combine(reserva.fecha_actividad, reserva.hora_fin_actividad))
    return fin <= timezone.now()


def marcar_no_se_presento(reserva, usuario, motivo):
    with transaction.atomic():
        _bloquear(reserva)
        if reserva.estado_reserva != E.ACEPTADA or reglas.inicio_del_servicio(reserva) > timezone.now():
            raise NoSePuede('Solo se marca "no se presentó" en una reserva aceptada, después de la hora de llegada.')
        reserva.estado_reserva = E.NO_SE_PRESENTO
        reserva.save()
        _anular_reprogramaciones_pendientes(reserva, 'El viajero no se presentó.')
        HistorialDeAccion.registrar(usuario, 'Marcó que el viajero no se presentó', reserva, motivo, seccion='Reservas')
        registrar_evento(reserva, usuario, 'El viajero no se presentó', motivo)
    crear_aviso(_usuario_viajero(reserva), 'no_se_presento',
                f'{reserva.lugar} marcó que no llegaste a tu reserva {reserva.codigo_reserva}. Si es un error, escríbenos. Motivo: {motivo}',
                reserva=reserva, lugar=reserva.lugar)


def registrar_devolucion(reserva, usuario, archivo):
    with transaction.atomic():
        _bloquear(reserva)
        if reserva.es_mercado_pago:
            raise NoSePuede('Esta reserva se pagó con Mercado Pago: la devolución se hace a la tarjeta, no por transferencia.')
        if reserva.fecha_hora_devolucion:
            raise NoSePuede('La devolución de esta reserva ya estaba registrada.')
        if reserva.estado_reserva != E.CANCELADA or not reserva.monto_devolucion_pesos:
            raise NoSePuede('Esta reserva no tiene una devolución pendiente.')
        if reserva.devolucion_por_confirmar:
            _revisar_comprobante(reserva, usuario, opciones.EstadoComprobante.APROBADO, 'Pago confirmado al registrar la devolución.')
        reserva.archivo_comprobante_devolucion = archivo
        reserva.fecha_hora_devolucion = timezone.now()
        reserva.save()
        HistorialDeAccion.registrar(usuario, 'Registró una devolución', reserva, seccion='Reservas')
        registrar_evento(reserva, usuario, 'Devolución registrada', f'{reserva.monto_devolucion_pesos:,} pesos'.replace(',', '.'))
    crear_aviso(_usuario_viajero(reserva), 'devolucion_registrada',
                f'{reserva.lugar} registró la devolución de tu reserva {reserva.codigo_reserva}.',
                reserva=reserva, lugar=reserva.lugar)


def expirar_sin_comprobante(momento=None):
    momento = momento or timezone.now()
    estados = (E.ESPERANDO_PAGO, E.PAGO_OBSERVADO)
    ids = list(Reserva.objects.filter(estado_reserva__in=estados, plazo_subir_comprobante__lt=momento).values_list('pk', flat=True))
    total = 0
    for pk in ids:
        with transaction.atomic():
            reserva = Reserva.objects.select_for_update().select_related('viajero__usuario', 'lugar').filter(pk=pk).first()
            if reserva is None or reserva.estado_reserva not in estados or not reserva.plazo_subir_comprobante \
                    or reserva.plazo_subir_comprobante >= momento:
                continue
            if reserva.estado_pago_mercado_pago == opciones.EstadoPagoMercadoPago.APROBADO:
                continue
            reserva.estado_reserva = E.EXPIRADA
            reserva.motivo_cancelacion = ('Se venció el plazo para pagar con Mercado Pago.' if reserva.es_mercado_pago
                                          else 'Se venció el plazo para subir el comprobante de la transferencia.')
            reserva.fecha_hora_solicitud_cancelacion = momento
            reserva.porcentaje_devolucion_aplicado = 0
            reserva.monto_devolucion_pesos = 0
            reserva.save()
            _anular_reprogramaciones_pendientes(reserva, 'La reserva expiró.')
            registrar_evento(reserva, None, 'Reserva expirada', reserva.motivo_cancelacion)
        crear_aviso(_usuario_viajero(reserva), 'reserva_expirada',
                    f'Tu reserva {reserva.codigo_reserva} se canceló porque no alcanzaste a '
                    f'{"pagar con Mercado Pago" if reserva.es_mercado_pago else "subir el comprobante"}.',
                    reserva=reserva, lugar=reserva.lugar)
        total += 1
    return total


R = opciones.EstadoReprogramacion


def puede_reprogramar(reserva):
    return (reserva.estado_reserva in (E.PENDIENTE_CONFIRMACION, E.ACEPTADA)
            and reglas.inicio_del_servicio(reserva) > timezone.now() and reserva.reprogramacion_pendiente is None)


def _revisar_nueva_fecha(reserva, llegada=None, salida=None, fecha=None, hora=None):
    hoy = timezone.localdate()
    if reserva.es_de_unidad:
        if not (llegada and salida):
            raise NoSePuede('Elige la nueva fecha de llegada y de salida.')
        if llegada <= hoy:
            raise NoSePuede('La nueva llegada tiene que ser desde mañana.')
        if (salida - llegada).days != (reserva.fecha_salida - reserva.fecha_llegada).days:
            noches = (reserva.fecha_salida - reserva.fecha_llegada).days
            raise NoSePuede(f'La nueva fecha tiene que ser de {noches} noche{"s" if noches != 1 else ""}, igual que la reserva, para mantener el precio.')
        if (llegada, salida) == (reserva.fecha_llegada, reserva.fecha_salida):
            raise NoSePuede('Esa es la misma fecha que ya tiene la reserva.')
        if not reglas.unidad_disponible(reserva.unidad_reservable, llegada, salida, reserva.total_personas, excluir_reserva=reserva):
            raise NoSePuede('Esas fechas no están disponibles en tu calendario. Elige otras.')
    else:
        if not (fecha and hora):
            raise NoSePuede('Elige el nuevo día y la hora.')
        if fecha <= hoy:
            raise NoSePuede('El nuevo día tiene que ser desde mañana.')
        actividad = reserva.servicio_recreativo
        if hora not in reglas.horas_de_inicio_validas(actividad):
            raise NoSePuede('Esa hora no está dentro del horario de la actividad.')
        if (fecha, hora) == (reserva.fecha_actividad, reserva.hora_inicio_actividad):
            raise NoSePuede('Ese es el mismo día y hora que ya tiene la reserva.')
        if reglas.cupos_disponibles_actividad(actividad, fecha, hora, excluir_reserva=reserva) < reserva.total_personas:
            raise NoSePuede('No quedan cupos suficientes ese día a esa hora. Elige otra.')


def proponer_reprogramacion(reserva, usuario, motivo, llegada=None, salida=None, fecha=None, hora=None):
    if not (motivo or '').strip():
        raise NoSePuede('Cuéntale al viajero por qué propones otra fecha.')
    with transaction.atomic():
        _bloquear_modalidad(reserva.modalidad)
        _bloquear(reserva)
        if not puede_reprogramar(reserva):
            raise NoSePuede('Esta reserva ya no se puede reprogramar (o ya tiene una propuesta esperando respuesta).')
        _revisar_nueva_fecha(reserva, llegada, salida, fecha, hora)
        propuesta = ReprogramacionReserva.objects.create(
            reserva=reserva, propuesta_por=usuario, motivo_reprogramacion=motivo.strip(),
            nueva_fecha_llegada=llegada if reserva.es_de_unidad else None, nueva_fecha_salida=salida if reserva.es_de_unidad else None,
            nueva_fecha_actividad=None if reserva.es_de_unidad else fecha, nueva_hora_inicio_actividad=None if reserva.es_de_unidad else hora,
        )
        registrar_evento(reserva, usuario, 'La pyme propuso otra fecha', motivo)
    if reserva.es_de_unidad:
        texto = f'del {llegada:%d-%m-%Y} al {salida:%d-%m-%Y}'
    else:
        texto = f'el {fecha:%d-%m-%Y} a las {hora:%H:%M}'
    crear_aviso(_usuario_viajero(reserva), 'reprogramacion_propuesta',
                f'{reserva.lugar} te propone cambiar tu reserva {reserva.codigo_reserva} para {texto}. Motivo: {motivo} '
                'Puedes aceptarla o rechazarla desde el detalle de la reserva. Si la rechazas, te devuelven el 100 %.',
                reserva=reserva, lugar=reserva.lugar)
    return propuesta


def aceptar_reprogramacion(reserva, usuario):
    with transaction.atomic():
        _bloquear_modalidad(reserva.modalidad)
        _bloquear(reserva)
        if reserva.estado_reserva not in (E.PENDIENTE_CONFIRMACION, E.ACEPTADA):
            raise NoSePuede('Esta reserva ya no está vigente, así que no se puede cambiar su fecha.')
        propuesta = reserva.reprogramacion_pendiente
        if propuesta is None:
            raise NoSePuede('Esta reserva no tiene una propuesta de cambio de fecha.')
        p = propuesta
        _revisar_nueva_fecha(reserva, p.nueva_fecha_llegada, p.nueva_fecha_salida, p.nueva_fecha_actividad, p.nueva_hora_inicio_actividad)
        if reserva.es_de_unidad:
            antes = f'{reserva.fecha_llegada:%d-%m-%Y} al {reserva.fecha_salida:%d-%m-%Y}'
            reserva.fecha_llegada, reserva.fecha_salida = p.nueva_fecha_llegada, p.nueva_fecha_salida
            fin = reserva.fecha_salida
            ahora = f'{reserva.fecha_llegada:%d-%m-%Y} al {reserva.fecha_salida:%d-%m-%Y}'
        else:
            antes = f'{reserva.fecha_actividad:%d-%m-%Y} {reserva.hora_inicio_actividad:%H:%M}'
            reserva.fecha_actividad, reserva.hora_inicio_actividad = p.nueva_fecha_actividad, p.nueva_hora_inicio_actividad
            reserva.hora_fin_actividad = reserva.servicio_recreativo.hora_termino(reserva.hora_inicio_actividad)
            fin = reserva.fecha_actividad
            ahora = f'{reserva.fecha_actividad:%d-%m-%Y} {reserva.hora_inicio_actividad:%H:%M}'
        if reserva.fecha_limite_evaluacion:
            reserva.fecha_limite_evaluacion = fin + datetime.timedelta(days=settings.BIOTOUR_DIAS_PARA_EVALUAR)
        reserva.save()
        p.estado_reprogramacion = R.ACEPTADA
        p.fecha_hora_respuesta = timezone.now()
        p.save()
        registrar_evento(reserva, usuario, 'El viajero aceptó la nueva fecha', f'Antes: {antes}. Ahora: {ahora}.')
    crear_aviso(_usuario_pyme(reserva), 'reprogramacion_aceptada',
                f'El viajero aceptó cambiar la reserva {reserva.codigo_reserva} para {ahora}.', reserva=reserva, lugar=reserva.lugar)


def rechazar_reprogramacion(reserva, usuario):
    with transaction.atomic():
        _bloquear(reserva)
        if reserva.estado_reserva not in (E.PENDIENTE_CONFIRMACION, E.ACEPTADA):
            raise NoSePuede('Esta reserva ya no está vigente, así que no se puede cambiar su fecha.')
        propuesta = reserva.reprogramacion_pendiente
        if propuesta is None:
            raise NoSePuede('Esta reserva no tiene una propuesta de cambio de fecha.')
        propuesta.estado_reprogramacion = R.RECHAZADA
        propuesta.fecha_hora_respuesta = timezone.now()
        propuesta.save()
        registrar_evento(reserva, usuario, 'El viajero rechazó la nueva fecha')
        resultado = cancelar(reserva, opciones.QuienCancelaReserva.EMPRENDEDOR, usuario,
                             f'El viajero no aceptó la nueva fecha que propuso el lugar ({propuesta.motivo_reprogramacion}).',
                             aunque_haya_empezado=True)
    return resultado


def anular_reprogramacion(reserva, usuario):
    with transaction.atomic():
        _bloquear(reserva)
        propuesta = reserva.reprogramacion_pendiente
        if propuesta is None:
            raise NoSePuede('No hay una propuesta por anular.')
        propuesta.estado_reprogramacion = R.ANULADA
        propuesta.fecha_hora_respuesta = timezone.now()
        propuesta.save()
        registrar_evento(reserva, usuario, 'La pyme retiró su propuesta de otra fecha')
    crear_aviso(_usuario_viajero(reserva), 'reprogramacion_anulada',
                f'{reserva.lugar} retiró su propuesta de cambiar la fecha de la reserva {reserva.codigo_reserva}. Tu reserva sigue igual.',
                reserva=reserva, lugar=reserva.lugar)
