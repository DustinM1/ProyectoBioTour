"""
Campañas y cupones desde el lado de la pyme (equipo B).

El viajero le transfiere directo a la pyme, así que cualquier descuento sale de lo que ella recibe.
Por eso nada se descuenta sin su "sí":
- Campaña (ej. Black Friday −5 %): la crea la administradora. Cualquier pyme que recibe reservas puede sumar sus lugares
  mientras la campaña no termine, o aceptar la invitación si la administradora la marcó. Se puede salir cuando quiera;
  las reservas ya hechas mantienen su precio.
- Cupón: lo crea la administradora para una pyme o para una cabaña. Funciona solo cuando la pyme lo acepta.
"""
from django.db.models import Q
from django.utils import timezone

from catalogos import opciones
from contenido.models import CampanaDescuento
from gestion.models import Cupon, LugarEnCampana

P = opciones.ParticipacionCampana


def lugares_que_pueden_sumarse(emprendedor):
    """Solo los lugares publicados que reciben reservas: a uno de solo publicidad no se le puede descontar nada."""
    return [lugar for lugar in emprendedor.lugares.all()
            if lugar.estado_lugar == opciones.EstadoLugar.PUBLICADO and lugar.reservas_habilitadas]


def campanas_abiertas():
    """Las campañas activas que todavía no terminan (vigentes o por empezar)."""
    return CampanaDescuento.objects.filter(campana_activa=True, fecha_hora_fin_campana__gt=timezone.now()).order_by('fecha_hora_inicio_campana')


def precio_de_ejemplo(lugar):
    """(nombre, precio) de la cabaña o actividad más barata, para mostrar cuánto recibiría con el descuento."""
    opciones_precio = [(u.nombre_unidad, u.precio_base_pesos) for u in lugar.unidades.all() if u.precio_base_pesos]
    opciones_precio += [(a.nombre_servicio_recreativo, a.precio_base_pesos) for a in lugar.actividades.all()
                        if getattr(a, 'precio_base_pesos', None)]
    return min(opciones_precio, key=lambda x: x[1]) if opciones_precio else None


def campanas_para(emprendedor):
    """Cada campaña abierta con el estado de cada lugar de la pyme: None (no está), 'invitada' o 'aceptada'."""
    lugares = lugares_que_pueden_sumarse(emprendedor)
    entradas = {(e.campana_descuento_id, e.lugar_id): e for e in LugarEnCampana.objects.filter(lugar__in=lugares)}
    resultado = []
    for campana in campanas_abiertas():
        filas = []
        for lugar in lugares:
            entrada = entradas.get((campana.pk, lugar.pk))
            ejemplo = precio_de_ejemplo(lugar)
            if ejemplo:
                descuento = campana.descuento_sobre(ejemplo[1])
                ejemplo = {'nombre': ejemplo[0], 'precio': ejemplo[1], 'con_descuento': ejemplo[1] - descuento}
            filas.append({'lugar': lugar, 'estado': entrada.estado_participacion if entrada else None, 'ejemplo': ejemplo})
        resultado.append({'campana': campana, 'lugares': filas})
    return resultado


def cupones_para(emprendedor):
    """Los cupones activos que asume esta pyme (de toda la pyme o de una de sus cabañas) y que no han terminado."""
    ahora = timezone.now()
    return list(Cupon.objects.filter(cupon_activo=True).filter(
        Q(alcance_cupon=opciones.AlcanceCupon.TODAS_LAS_CABANAS_DE_UN_EMPRENDEDOR, emprendedor=emprendedor)
        | Q(alcance_cupon=opciones.AlcanceCupon.UNA_SOLA_UNIDAD, unidad_reservable__lugar__emprendedor=emprendedor)
    ).filter(Q(fecha_hora_fin_cupon__isnull=True) | Q(fecha_hora_fin_cupon__gt=ahora)).select_related('unidad_reservable'))


def pendientes(emprendedor):
    """Cuántas invitaciones y cupones esperan la respuesta de la pyme (para "Para hacer hoy")."""
    invitaciones = LugarEnCampana.objects.filter(
        lugar__emprendedor=emprendedor, estado_participacion=P.INVITADA,
        campana_descuento__campana_activa=True, campana_descuento__fecha_hora_fin_campana__gt=timezone.now()).count()
    cupones = sum(1 for c in cupones_para(emprendedor) if c.fecha_hora_aceptacion_pyme is None)
    return invitaciones + cupones
