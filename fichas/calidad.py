"""
Calificación mínima y permanencia (términos para prestadores, puntos 16 y 17). Equipo B.

- Es POR PRESTADOR (pyme), con el promedio real de las calificaciones generales, sin redondear.
- Se suspende solo si el promedio es menor a 3,0 Y tiene al menos 5 evaluaciones verificadas (publicadas).
- Al suspender, todos los lugares de la pyme quedan "Suspendido por calificación" (una sanción por lugar,
  para que el panel de la administradora y la reincorporación funcionen igual que una sanción manual).
- Seguimiento (17.1): después de una reincorporación aprobada, solo cuentan las evaluaciones NUEVAS
  (desde la fecha de aprobación). Si llegan 5 nuevas con promedio menor a 3,0, se suspende de nuevo.
  Al terminar los 90 días se sigue contando desde la reincorporación y se avisa a la administradora
  para que evalúe la continuidad (los términos dicen que BioTour "evaluará fundadamente").
Los valores se cambian en el .env: BIOTOUR_CALIFICACION_MINIMA y BIOTOUR_EVALUACIONES_MINIMAS.
"""
import datetime

from django.conf import settings
from django.db import transaction
from django.db.models import Avg, Count
from django.utils import timezone

from catalogos import opciones
from cuentas.avisos import crear_aviso

L = opciones.EstadoLugar

ESTADOS_PERMANENCIA = [  # (desde, texto) del punto 16.3
    (4.5, 'Activo destacado'), (4.0, 'Activo'), (3.0, 'Activo en observación'), (0, 'Bajo la calificación mínima'),
]


def _administradoras():
    from cuentas.models import Usuario
    return Usuario.objects.filter(rol_usuario=opciones.RolUsuario.ADMINISTRADORA, estado_cuenta=opciones.EstadoCuenta.ACTIVA)


def inicio_del_conteo(emprendedor):
    """Desde cuándo cuentan las evaluaciones: la última reincorporación aprobada por baja calificación, o desde siempre."""
    from gestion.models import SolicitudReincorporacion
    solicitud = SolicitudReincorporacion.objects.filter(
        sancion__lugar__emprendedor=emprendedor, sancion__tipo_sancion=opciones.TipoSancionLugar.BAJA_CALIFICACION,
        estado_solicitud=opciones.EstadoSolicitudReincorporacion.APROBADA,
    ).order_by('-fecha_hora_respuesta_solicitud').first()
    return solicitud


def calificacion_de(emprendedor):
    """(promedio real o None, cantidad de evaluaciones verificadas, solicitud de reincorporación que marca el inicio o None)."""
    from reservas.models import Evaluacion
    solicitud = inicio_del_conteo(emprendedor)
    evaluaciones = Evaluacion.objects.filter(
        reserva__lugar__emprendedor=emprendedor, tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
        estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
    )
    if solicitud and solicitud.fecha_hora_respuesta_solicitud:
        evaluaciones = evaluaciones.filter(fecha_hora_evaluacion__gte=solicitud.fecha_hora_respuesta_solicitud)
    datos = evaluaciones.aggregate(promedio=Avg('estrellas_generales'), total=Count('id_evaluacion'))
    return (float(datos['promedio']) if datos['promedio'] is not None else None), datos['total'], solicitud


def estado_de_permanencia(promedio, total):
    if promedio is None or total == 0:
        return 'Nuevo en BioTour'
    for desde, texto in ESTADOS_PERMANENCIA:
        if promedio >= desde:
            return texto
    return ESTADOS_PERMANENCIA[-1][1]


def debe_suspenderse(promedio, total):
    return promedio is not None and total >= settings.BIOTOUR_EVALUACIONES_MINIMAS and promedio < settings.BIOTOUR_CALIFICACION_MINIMA


def suspender_por_calificacion(ahora=None):
    """Revisa todas las pymes y suspende las que cumplen las dos condiciones. Devuelve cuántas suspendió."""
    from cuentas.models import Emprendedor
    from gestion.models import SancionDeLugar
    from panel.models import HistorialDeAccion
    from panel.views_lugares import sancion_vigente

    ahora = ahora or timezone.now()
    administradora = _administradoras().first()
    if administradora is None:  # la tabla de sanciones exige una administradora responsable
        return 0
    suspendidas = 0
    for emprendedor in Emprendedor.objects.filter(lugares__isnull=False).distinct():
        lugares = [lugar for lugar in emprendedor.lugares.all()
                   if lugar.estado_lugar in (L.PUBLICADO, L.PAUSADO_POR_PYME) and sancion_vigente(lugar) is None]
        if not lugares:
            continue
        promedio, total, solicitud = calificacion_de(emprendedor)
        if not debe_suspenderse(promedio, total):
            continue
        texto = f'{promedio:.2f}'.replace('.', ',')
        minimo = f'{settings.BIOTOUR_CALIFICACION_MINIMA:.1f}'.replace('.', ',')
        motivo = (f'Suspensión automática (términos para prestadores, punto 16.1): promedio {texto} con {total} evaluaciones '
                  f'verificadas{" desde la reincorporación" if solicitud else ""}, bajo el mínimo de {minimo}.')
        with transaction.atomic():
            for lugar in lugares:
                sancion = SancionDeLugar.objects.create(
                    lugar=lugar, tipo_sancion=opciones.TipoSancionLugar.BAJA_CALIFICACION, motivo_sancion=motivo,
                    fecha_hora_inicio_sancion=ahora, fecha_hora_fin_sancion=None, administradora=administradora,
                )
                lugar.estado_lugar = L.SUSPENDIDO_POR_CALIFICACION
                lugar.save(update_fields=['estado_lugar'])
                HistorialDeAccion.registrar(administradora, 'Suspensión automática por calificación', sancion, motivo, seccion='Lugares')
        nombres = ', '.join(str(lugar) for lugar in lugares)
        crear_aviso(emprendedor.usuario, 'suspension_por_calificacion',
                    f'{nombres} dejó de aparecer en BioTour. {motivo} Las reservas ya aceptadas se cumplen. '
                    'Puedes pedir volver desde el paso 5 de la ficha, 30 días después (o antes, si crees que es un error).',
                    lugar=lugares[0])
        for admin in _administradoras():
            crear_aviso(admin, 'suspension_por_calificacion', f'Se suspendió automáticamente a {emprendedor}: {motivo}', lugar=lugares[0])
        suspendidas += 1
    return suspendidas


def avisar_fin_de_seguimiento(hoy=None):
    """Al terminar los 90 días de seguimiento, la administradora decide la continuidad (17.1). Un aviso por solicitud."""
    from gestion.models import Aviso, SolicitudReincorporacion
    hoy = hoy or timezone.localdate()
    avisos = 0
    for solicitud in SolicitudReincorporacion.objects.filter(
            estado_solicitud=opciones.EstadoSolicitudReincorporacion.APROBADA, fecha_fin_seguimiento__lte=hoy,
            sancion__tipo_sancion=opciones.TipoSancionLugar.BAJA_CALIFICACION).select_related('sancion__lugar__emprendedor'):
        lugar = solicitud.sancion.lugar
        desde = timezone.make_aware(datetime.datetime.combine(solicitud.fecha_fin_seguimiento, datetime.time.min))
        if Aviso.objects.filter(tipo_aviso='fin_seguimiento', lugar=lugar, fecha_hora_aviso__gte=desde).exists():
            continue
        promedio, total, _ = calificacion_de(lugar.emprendedor)
        texto = 'sin evaluaciones nuevas' if not total else f'promedio {promedio:.2f} con {total} evaluaciones nuevas'.replace('.', ',')
        for admin in _administradoras():
            crear_aviso(admin, 'fin_seguimiento', f'Terminó el seguimiento de 90 días de {lugar} ({texto}). Evalúa su continuidad.', lugar=lugar)
        avisos += 1
    return avisos
