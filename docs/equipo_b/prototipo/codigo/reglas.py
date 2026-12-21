from django.core.exceptions import ValidationError


def calcular_precio_final(
    tipo_reserva,
    categoria,
    precio_base,
    dias,
    personas,
    capacidad_maxima,
    capacidad_base=None,
    precio_persona_extra=0,
    cupon_porcentaje=0,
):
    if dias < 1:
        raise ValidationError("La estadía debe ser de al menos 1 día.")
    if personas < 1 or personas > capacidad_maxima:
        raise ValidationError("La cantidad de personas excede la capacidad máxima.")

    # Regla de negocio: cupones del Admin solo aplican a cabañas
    if cupon_porcentaje > 0 and categoria.lower() != "cabañas":
        raise ValidationError("Los cupones promocionales son válidos solo para cabañas.")

    if tipo_reserva == "Por_Exclusividad":
        base = capacidad_base if capacidad_base is not None else capacidad_maxima
        extras = max(0, personas - base)
        subtotal = (precio_base + (extras * precio_persona_extra)) * dias
    else:
        subtotal = precio_base * personas * dias

    descuento = int(subtotal * (cupon_porcentaje / 100))
    return subtotal - descuento


def verificar_penalizacion(calificaciones, umbral=2.5, minimo_resenas=3):
    if len(calificaciones) < minimo_resenas:
        return False, 0.0
    promedio = round(sum(calificaciones) / len(calificaciones), 2)
    return promedio < umbral, promedio


def hay_bloqueo_fechas(inicio_reserva, fin_reserva, bloqueos):
    for inicio_bloq, fin_bloq in bloqueos:
        if inicio_reserva <= fin_bloq and fin_reserva >= inicio_bloq:
            return True
    return False