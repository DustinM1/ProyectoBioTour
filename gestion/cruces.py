from django.db.models import Q

from catalogos import opciones

A = opciones.AlcanceCupon


def _se_cruzan_fechas(inicio_a, fin_a, inicio_b, fin_b):
    return (fin_b is None or inicio_a <= fin_b) and (fin_a is None or inicio_b <= fin_a)


def lugares_del_cupon(cupon):
    from fichas.models import LugarTuristico
    if cupon.alcance_cupon == A.TODAS_LAS_CABANAS_DE_BIOTOUR:
        return None
    if cupon.alcance_cupon == A.TODAS_LAS_CABANAS_DE_UN_EMPRENDEDOR:
        return set(LugarTuristico.objects.filter(emprendedor_id=cupon.emprendedor_id).values_list('pk', flat=True))
    if cupon.unidad_reservable_id:
        return {cupon.unidad_reservable.lugar_id}
    return set()


def _nombres(ids):
    from fichas.models import LugarTuristico
    return ', '.join(LugarTuristico.objects.filter(pk__in=ids).order_by('nombre_lugar').values_list('nombre_lugar', flat=True))


def cruces_del_cupon(cupon):
    from contenido.models import CampanaDescuento
    if not cupon.cupon_activo:
        return []
    mensajes = []
    mios = lugares_del_cupon(cupon)
    for campana in CampanaDescuento.objects.filter(campana_activa=True).prefetch_related('lugares_en_campana'):
        if not _se_cruzan_fechas(cupon.fecha_hora_inicio_cupon, cupon.fecha_hora_fin_cupon,
                                 campana.fecha_hora_inicio_campana, campana.fecha_hora_fin_campana):
            continue
        suyos = {l.lugar_id for l in campana.lugares_en_campana.all() if l.estado_participacion == 'aceptada'}
        comunes = suyos if mios is None else (mios & suyos)
        if comunes:
            mensajes.append(f'la campaña "{campana.nombre_campana}" en {_nombres(comunes)}')
    return mensajes


def cruces_de_la_campana(campana):
    from gestion.models import Cupon
    if not campana.campana_activa:
        return []
    mensajes = []
    suyos = {l.lugar_id for l in campana.lugares_en_campana.all() if l.estado_participacion == 'aceptada'}
    if not suyos:
        return []
    for cupon in Cupon.objects.filter(cupon_activo=True).filter(
        Q(fecha_hora_fin_cupon__isnull=True) | Q(fecha_hora_fin_cupon__gte=campana.fecha_hora_inicio_campana),
        fecha_hora_inicio_cupon__lte=campana.fecha_hora_fin_campana,
    ):
        mios = lugares_del_cupon(cupon)
        comunes = suyos if mios is None else (mios & suyos)
        if comunes:
            mensajes.append(f'el cupón {cupon.codigo_cupon} en {_nombres(comunes)}')
    return mensajes


def aviso_de_cruces(objeto):
    from contenido.models import CampanaDescuento
    from gestion.models import Cupon
    if isinstance(objeto, Cupon):
        cruces = cruces_del_cupon(objeto)
    elif isinstance(objeto, CampanaDescuento):
        cruces = cruces_de_la_campana(objeto)
    else:
        return ''
    if not cruces:
        return ''
    return ('Ojo, se topa en las mismas fechas con ' + '; '.join(cruces) + '. Lo ideal es que no se crucen. '
            'Si un viajero queda con los dos, se usa solo el descuento mayor y nunca se suman.')
