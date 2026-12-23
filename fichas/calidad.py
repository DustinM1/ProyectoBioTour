import datetime

from django.utils import timezone

from catalogos import opciones
from cuentas.avisos import crear_aviso
from gestion import calificacion

ESTADOS_PERMANENCIA = [
    (4.5, 'Activo destacado'), (4.0, 'Activo'), (3.0, 'Activo en observación'), (0, 'Bajo la calificación mínima'),
]


def calificacion_de(emprendedor):
    promedio, total = calificacion.promedio_emprendedor(emprendedor)
    return promedio, total, calificacion.ultima_reincorporacion(emprendedor)


def estado_de_permanencia(promedio, total):
    if promedio is None or total == 0:
        return 'Nuevo en BioTour'
    for desde, texto in ESTADOS_PERMANENCIA:
        if float(promedio) >= desde:
            return texto
    return ESTADOS_PERMANENCIA[-1][1]


def avisar_fin_de_seguimiento(hoy=None):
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
        texto = 'sin evaluaciones nuevas' if not total else f'promedio {promedio} con {total} evaluaciones nuevas'.replace('.', ',')
        for admin in calificacion._administradoras():
            crear_aviso(admin, 'fin_seguimiento', f'Terminó el seguimiento de 90 días de {lugar} ({texto}). Evalúa su continuidad.', lugar=lugar)
        avisos += 1
    return avisos
