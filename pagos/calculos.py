"""Cálculos de facturación (copiados de portal/facturacion.py del prototipo del profesor).

No usan la base de datos, por eso se prueban fácil.
"""
import calendar
from decimal import ROUND_HALF_UP, Decimal


def siguiente_mes(fecha, dia_ancla=None):
    """La misma fecha el mes siguiente, respetando el día ancla.

    Ej.: 31 de enero con ancla 31 -> 28 (o 29) de febrero -> 31 de marzo.
    """
    anio = fecha.year + (fecha.month == 12)
    mes = fecha.month % 12 + 1
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    return fecha.replace(year=anio, month=mes, day=min(dia_ancla or fecha.day, ultimo_dia))


def prorrateo(precio_actual, precio_nuevo, inicio, fin, hoy):
    """Cobro proporcional al subir de plan (regla 38).

    Usa días civiles: el día de inicio cuenta, el día de renovación no.
    Devuelve (monto, días restantes, días del ciclo).
    Ej.: de $24.990 a $119.990 con 15 de 31 días restantes = $45.968.
    """
    if fin <= inicio or hoy > fin:
        raise ValueError("El ciclo actual ya terminó o necesita revisión.")
    total = (fin - inicio).days
    restantes = max(1, (fin - max(hoy, inicio)).days)
    diferencia = max(0, precio_nuevo - precio_actual)
    monto = int((Decimal(diferencia) * restantes / total).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return (max(1, monto) if diferencia else 0), restantes, total
