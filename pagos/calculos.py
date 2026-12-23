import calendar
from decimal import ROUND_HALF_UP, Decimal


def siguiente_mes(fecha, dia_ancla=None):
    anio = fecha.year + (fecha.month == 12)
    mes = fecha.month % 12 + 1
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    return fecha.replace(year=anio, month=mes, day=min(dia_ancla or fecha.day, ultimo_dia))


def prorrateo(precio_actual, precio_nuevo, inicio, fin, hoy):
    if fin <= inicio or hoy > fin:
        raise ValueError("El ciclo actual ya terminó o necesita revisión.")
    total = (fin - inicio).days
    restantes = max(1, (fin - max(hoy, inicio)).days)
    diferencia = max(0, precio_nuevo - precio_actual)
    monto = int((Decimal(diferencia) * restantes / total).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return (max(1, monto) if diferencia else 0), restantes, total
