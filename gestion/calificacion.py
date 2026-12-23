from decimal import ROUND_DOWN, Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Avg, Count
from django.utils import timezone

from catalogos import opciones

MINIMO = Decimal('3.0')
MINIMO_EVALUACIONES = 5

SUSPENDIDO = 'suspendido'
CERCA = 'cerca'
BIEN = 'bien'


def umbral_aviso():
    return Decimal(str(getattr(settings, 'BIOTOUR_CALIFICACION_AVISO', '3.5')))


def truncar(promedio):
    return Decimal(str(promedio)).quantize(Decimal('0.1'), rounding=ROUND_DOWN)


def ultima_reincorporacion(emprendedor):
    from gestion.models import SolicitudReincorporacion
    return SolicitudReincorporacion.objects.filter(
        sancion__lugar__emprendedor=emprendedor, sancion__tipo_sancion=opciones.TipoSancionLugar.BAJA_CALIFICACION,
        estado_solicitud=opciones.EstadoSolicitudReincorporacion.APROBADA, fecha_hora_respuesta_solicitud__isnull=False,
    ).order_by('-fecha_hora_respuesta_solicitud').first()


def promedio_emprendedor(emprendedor):
    from reservas.models import Evaluacion
    evaluaciones = Evaluacion.objects.filter(
        reserva__lugar__emprendedor=emprendedor,
        tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
        estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
    )
    reincorporacion = ultima_reincorporacion(emprendedor)
    if reincorporacion:
        evaluaciones = evaluaciones.filter(fecha_hora_evaluacion__gte=reincorporacion.fecha_hora_respuesta_solicitud)
    datos = evaluaciones.aggregate(promedio=Avg('estrellas_generales'), total=Count('id_evaluacion'))
    if datos['promedio'] is None:
        return None, 0
    return truncar(datos['promedio']), datos['total']


def situacion(emprendedor):
    promedio, total = promedio_emprendedor(emprendedor)
    if promedio is None or total < MINIMO_EVALUACIONES:
        return BIEN, promedio, total
    if promedio < MINIMO:
        return SUSPENDIDO, promedio, total
    if promedio < umbral_aviso():
        return CERCA, promedio, total
    return BIEN, promedio, total


def pymes_cerca_del_minimo():
    from cuentas.models import Emprendedor
    lista = []
    for emprendedor in Emprendedor.objects.filter(lugares__isnull=False).distinct():
        estado, promedio, total = situacion(emprendedor)
        if estado == CERCA:
            lista.append((emprendedor, promedio, total))
    return lista


def _administradoras():
    from cuentas.models import Usuario
    from cuentas.opciones import EstadoCuenta, RolUsuario
    return Usuario.objects.filter(rol_usuario=RolUsuario.ADMINISTRADORA, estado_cuenta=EstadoCuenta.ACTIVA).order_by('pk')


def revisar_emprendedor(emprendedor, administradora=None):
    from cuentas.avisos import crear_aviso
    from gestion.models import Aviso, SancionDeLugar
    from panel.models import HistorialDeAccion

    estado, promedio, total = situacion(emprendedor)
    texto_promedio = str(promedio).replace('.', ',') if promedio is not None else ''
    administradoras = list(_administradoras())
    if administradora is None and administradoras:
        administradora = administradoras[0]

    if estado == SUSPENDIDO:
        L = opciones.EstadoLugar
        a_suspender = [l for l in emprendedor.lugares.all() if l.estado_lugar in (L.PUBLICADO, L.PAUSADO_POR_PYME)]
        if not a_suspender or administradora is None:
            return estado
        motivo = (f'Suspensión automática (regla 6): el promedio de la pyme es {texto_promedio} con {total} evaluaciones, '
                  'bajo el mínimo de 3,0 de los términos para prestadores (punto 16.1).')
        with transaction.atomic():
            for lugar in a_suspender:
                sancion = SancionDeLugar.objects.create(
                    lugar=lugar, tipo_sancion=opciones.TipoSancionLugar.BAJA_CALIFICACION, motivo_sancion=motivo,
                    fecha_hora_inicio_sancion=timezone.now(), administradora=administradora,
                )
                lugar.estado_lugar = L.SUSPENDIDO_POR_CALIFICACION
                lugar.save(update_fields=['estado_lugar'])
                HistorialDeAccion.registrar(administradora, 'Suspensión automática por calificación (regla 6)', sancion,
                                            motivo, seccion='Lugares')
            emprendedor.renovacion_suscripcion_activa = False
            emprendedor.save(update_fields=['renovacion_suscripcion_activa'])
        crear_aviso(emprendedor.usuario, 'suspension_por_calificacion',
                    f'Tus lugares dejaron de aparecer en BioTour porque tu promedio quedó en {texto_promedio}, '
                    f'con {total} evaluaciones. El mínimo es 3,0. Las reservas ya aceptadas se cumplen.',
                    lugar=a_suspender[0])
        for admin in administradoras:
            crear_aviso(admin, 'suspension_por_calificacion',
                        f'{emprendedor} quedó suspendida automáticamente: promedio {texto_promedio} con {total} evaluaciones.',
                        lugar=a_suspender[0])
        return estado

    if estado == CERCA:
        lugar = emprendedor.lugares.first()
        for admin in administradoras:
            ya_avisado = Aviso.objects.filter(usuario_destinatario=admin, tipo_aviso='alerta_baja_calificacion',
                                              lugar__emprendedor=emprendedor, aviso_leido=False).exists()
            if not ya_avisado:
                crear_aviso(admin, 'alerta_baja_calificacion',
                            f'{emprendedor} está cerca del mínimo: promedio {texto_promedio} con {total} evaluaciones. '
                            'Bajo 3,0 se suspende sola.', lugar=lugar)
    return estado


def revisar_todos():
    from cuentas.models import Emprendedor
    suspendidos = 0
    for emprendedor in Emprendedor.objects.filter(lugares__isnull=False).distinct():
        L = opciones.EstadoLugar
        tenia_publicados = emprendedor.lugares.filter(estado_lugar__in=[L.PUBLICADO, L.PAUSADO_POR_PYME]).exists()
        if revisar_emprendedor(emprendedor) == SUSPENDIDO and tenia_publicados:
            suspendidos += 1
    return suspendidos
