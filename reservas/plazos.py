import datetime

from django.conf import settings
from django.utils import timezone

DIAS_HABILES_DEVOLUCION = 3
EVENTO_PAGO_CONFIRMADO_DESPUES = 'La pyme confirmó que le llegó el pago'
HORAS_REVISAR_COMPROBANTE = 24

FERIADOS_FIJOS = [(1, 1), (5, 1), (5, 21), (7, 16), (8, 15), (9, 18), (9, 19), (11, 1), (12, 8), (12, 25)]
LUNES, MARTES, MIERCOLES, JUEVES, VIERNES, SABADO, DOMINGO = range(7)


def _ley_19668(fecha):
    dia = fecha.weekday()
    if dia in (MARTES, MIERCOLES, JUEVES):
        return fecha - datetime.timedelta(days=dia)
    if dia == VIERNES:
        return fecha + datetime.timedelta(days=3)
    return fecha


def _iglesias_evangelicas(anio):
    fecha = datetime.date(anio, 10, 31)
    if fecha.weekday() == MARTES:
        return fecha - datetime.timedelta(days=4)
    if fecha.weekday() == MIERCOLES:
        return fecha + datetime.timedelta(days=2)
    return fecha


_MEEUS = [(485, 324.96, 1934.136), (203, 337.23, 32964.467), (199, 342.08, 20.186), (182, 27.85, 445267.112),
          (156, 73.14, 45036.886), (136, 171.52, 22518.443), (77, 222.54, 65928.934), (74, 296.72, 3034.906),
          (70, 243.58, 9037.513), (58, 119.81, 33718.147), (52, 297.17, 150.678), (50, 21.02, 2281.226),
          (45, 247.54, 29929.562), (44, 325.15, 31555.956), (29, 60.93, 4443.417), (18, 155.12, 67555.328),
          (17, 288.79, 4562.452), (16, 198.04, 62894.029), (14, 199.76, 31436.921), (12, 95.39, 14577.848),
          (12, 287.11, 31931.756), (12, 320.81, 34777.259), (9, 227.73, 1222.114), (8, 15.45, 16859.074)]


def solsticio_de_invierno(anio):
    import math
    y = (anio - 2000) / 1000
    jde0 = 2451716.56767 + 365241.62603 * y + 0.00325 * y ** 2 + 0.00888 * y ** 3 - 0.00030 * y ** 4
    t = (jde0 - 2451545.0) / 36525
    w = math.radians(35999.373 * t - 2.47)
    delta = 1 + 0.0334 * math.cos(w) + 0.0007 * math.cos(2 * w)
    suma = sum(a * math.cos(math.radians(b + c * t)) for a, b, c in _MEEUS)
    jde = jde0 + 0.00001 * suma / delta
    momento = datetime.datetime(2000, 1, 1, 12) + datetime.timedelta(days=jde - 2451545.0)
    return (momento - datetime.timedelta(hours=4)).date()


def feriados_moviles(anio):
    dias = {_ley_19668(datetime.date(anio, 6, 29)), _ley_19668(datetime.date(anio, 10, 12)),
            _iglesias_evangelicas(anio), solsticio_de_invierno(anio)}
    dieciocho = datetime.date(anio, 9, 18).weekday()
    if dieciocho == MARTES:
        dias.add(datetime.date(anio, 9, 17))
    elif dieciocho == MIERCOLES:
        dias.add(datetime.date(anio, 9, 20))
    elif dieciocho == SABADO:
        dias.add(datetime.date(anio, 9, 17))
    if datetime.date(anio, 1, 1).weekday() == DOMINGO:
        dias.add(datetime.date(anio, 1, 2))
    return dias


def _domingo_de_pascua(anio):
    a, b, c = anio % 19, anio // 100, anio % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    mes = (h + m - 7 * n + 114) // 31
    dia = (h + m - 7 * n + 114) % 31 + 1
    return datetime.date(anio, mes, dia)


def feriados(anio):
    pascua = _domingo_de_pascua(anio)
    dias = {datetime.date(anio, m, d) for m, d in FERIADOS_FIJOS}
    dias |= {pascua - datetime.timedelta(days=2), pascua - datetime.timedelta(days=1)}
    dias |= feriados_moviles(anio)
    for texto in getattr(settings, 'BIOTOUR_FERIADOS_EXTRA', []):
        try:
            fecha = datetime.date.fromisoformat(texto.strip())
        except ValueError:
            continue
        if fecha.year == anio:
            dias.add(fecha)
    return dias


def es_dia_habil(fecha):
    return fecha.weekday() < 5 and fecha not in feriados(fecha.year)


def sumar_dias_habiles(fecha, dias):
    while dias > 0:
        fecha += datetime.timedelta(days=1)
        if es_dia_habil(fecha):
            dias -= 1
    return fecha


def dias_habiles_entre(desde, hasta):
    if hasta < desde:
        return -dias_habiles_entre(hasta, desde)
    total, fecha = 0, desde
    while fecha < hasta:
        fecha += datetime.timedelta(days=1)
        if es_dia_habil(fecha):
            total += 1
    return total


def precargar_confirmaciones(reservas):
    from django.db.models import Prefetch
    from .models import EventoReserva
    return reservas.prefetch_related('comprobantes', Prefetch(
        'eventos', queryset=EventoReserva.objects.filter(accion_reserva=EVENTO_PAGO_CONFIRMADO_DESPUES),
        to_attr='confirmaciones_de_pago'))


def limite_devolucion(reserva):
    momento = reserva.fecha_hora_solicitud_cancelacion or reserva.fecha_hora_respuesta_cancelacion or timezone.now()
    if hasattr(reserva, 'confirmaciones_de_pago'):
        confirmaciones = reserva.confirmaciones_de_pago
    else:
        confirmaciones = list(reserva.eventos.filter(accion_reserva=EVENTO_PAGO_CONFIRMADO_DESPUES))
    if confirmaciones:
        ultima = max(c.fecha_hora_evento_reserva for c in confirmaciones)
        if ultima > momento:
            momento = ultima
    return sumar_dias_habiles(timezone.localtime(momento).date(), DIAS_HABILES_DEVOLUCION)


def texto_plazo_devolucion(reserva, hoy=None):
    hoy = hoy or timezone.localdate()
    limite = limite_devolucion(reserva)
    quedan = dias_habiles_entre(hoy, limite)
    if limite < hoy:
        return f'el plazo venció el {limite:%d-%m-%Y}. Devuélvelo hoy.', 'vencido'
    if quedan == 0:
        return f'hoy es el último día ({limite:%d-%m-%Y}).', 'urgente'
    if quedan == 1:
        return f'te queda 1 día hábil (hasta el {limite:%d-%m-%Y}).', 'urgente'
    return f'te quedan {quedan} días hábiles (hasta el {limite:%d-%m-%Y}).', 'normal'


def horas_esperando_comprobante(reserva, ahora=None):
    ahora = ahora or timezone.now()
    if not reserva.fecha_hora_subida_comprobante:
        return 0
    return int((ahora - reserva.fecha_hora_subida_comprobante).total_seconds() // 3600)
