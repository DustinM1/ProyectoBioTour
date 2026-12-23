from django.db.models import Q
from django.utils import timezone

from catalogos import opciones
from contenido.models import CampanaDescuento
from gestion.models import Cupon, LugarEnCampana

P = opciones.ParticipacionCampana


def lugares_que_pueden_sumarse(emprendedor):
    lugares = emprendedor.lugares.prefetch_related('unidades', 'actividades')
    return [lugar for lugar in lugares
            if lugar.estado_lugar == opciones.EstadoLugar.PUBLICADO and lugar.reservas_habilitadas]


def campanas_abiertas():
    return CampanaDescuento.objects.filter(campana_activa=True, fecha_hora_fin_campana__gt=timezone.now()).order_by('fecha_hora_inicio_campana')


def precio_de_ejemplo(lugar):
    opciones_precio = [(u.nombre_unidad, u.precio_base_pesos) for u in lugar.unidades.all() if u.precio_base_pesos and u.unidad_activa]
    opciones_precio += [(a.nombre_servicio_recreativo, a.precio_base_pesos) for a in lugar.actividades.all()
                        if getattr(a, 'precio_base_pesos', None) and a.servicio_recreativo_activo]
    return min(opciones_precio, key=lambda x: x[1]) if opciones_precio else None


def campanas_para(emprendedor):
    lugares = lugares_que_pueden_sumarse(emprendedor)
    entradas = {(e.campana_descuento_id, e.lugar_id): e for e in LugarEnCampana.objects.filter(lugar__in=lugares)}
    resultado = []
    ejemplos = {lugar.pk: precio_de_ejemplo(lugar) for lugar in lugares}
    for campana in campanas_abiertas():
        filas = []
        for lugar in lugares:
            entrada = entradas.get((campana.pk, lugar.pk))
            ejemplo = ejemplos[lugar.pk]
            if ejemplo:
                descuento = campana.descuento_sobre(ejemplo[1])
                ejemplo = {'nombre': ejemplo[0], 'precio': ejemplo[1], 'con_descuento': ejemplo[1] - descuento}
            filas.append({'lugar': lugar, 'estado': entrada.estado_participacion if entrada else None, 'ejemplo': ejemplo})
        resultado.append({'campana': campana, 'lugares': filas})
    return resultado


def cupones_para(emprendedor):
    ahora = timezone.now()
    return list(Cupon.objects.filter(cupon_activo=True).filter(
        Q(alcance_cupon=opciones.AlcanceCupon.TODAS_LAS_CABANAS_DE_UN_EMPRENDEDOR, emprendedor=emprendedor)
        | Q(alcance_cupon=opciones.AlcanceCupon.UNA_SOLA_UNIDAD, unidad_reservable__lugar__emprendedor=emprendedor)
    ).filter(Q(fecha_hora_fin_cupon__isnull=True) | Q(fecha_hora_fin_cupon__gt=ahora)).select_related('unidad_reservable'))


def pendientes(emprendedor):
    invitaciones = LugarEnCampana.objects.filter(
        lugar__emprendedor=emprendedor, estado_participacion=P.INVITADA,
        campana_descuento__campana_activa=True, campana_descuento__fecha_hora_fin_campana__gt=timezone.now()).count()
    cupones = sum(1 for c in cupones_para(emprendedor) if c.fecha_hora_aceptacion_pyme is None)
    return invitaciones + cupones
