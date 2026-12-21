"""
python manage.py recordar_evaluaciones  [--dias 3] [--simular]

Recordatorio por correo para evaluar la visita (aporte de Seba, equipo B).
Busca las reservas aceptadas cuyo servicio ya terminó, que todavía se pueden evaluar y cuyo plazo vence
en los próximos días. A cada viajero le manda un correo con el enlace para evaluar y le deja un aviso.
No repite: si la reserva ya tiene un aviso "recordatorio_evaluacion", se salta.
Pensado para correr una vez al día (Programador de tareas de Windows o cron).
"""
import datetime
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.utils import timezone

from catalogos import opciones
from cuentas.avisos import crear_aviso
from gestion.models import Aviso
from reservas import correos, servicios
from reservas.models import Reserva

TIPO = 'recordatorio_evaluacion'
registro = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Recuerda por correo a los viajeros que evalúen su visita antes de que venza el plazo.'

    def add_arguments(self, parser):
        parser.add_argument('--dias', type=int, default=settings.BIOTOUR_DIAS_RECORDATORIO_EVALUACION,
                            help='Cuántos días antes del vencimiento avisar (por defecto: %(default)s).')
        parser.add_argument('--simular', action='store_true', help='Solo muestra a quién se le mandaría.')

    def handle(self, *args, **op):
        hoy = timezone.localdate()
        hasta = hoy + datetime.timedelta(days=max(0, op['dias']))
        candidatas = (Reserva.objects
                      .filter(estado_reserva=opciones.EstadoReserva.ACEPTADA,
                              estado_aviso_evaluacion__in=(opciones.EstadoAvisoEvaluacion.PENDIENTE,
                                                           opciones.EstadoAvisoEvaluacion.RECORDAR_LUEGO),
                              fecha_limite_evaluacion__range=(hoy, hasta))
                      .exclude(evaluaciones__tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR)
                      .select_related('viajero__usuario', 'lugar', 'unidad_reservable', 'servicio_recreativo')
                      .order_by('fecha_limite_evaluacion'))
        enviados = saltados = fallidos = 0
        for reserva in candidatas:
            usuario = reserva.viajero.usuario
            if (not servicios.servicio_terminado(reserva) or not usuario.correo_usuario
                    or Aviso.objects.filter(reserva=reserva, tipo_aviso=TIPO).exists()):
                saltados += 1
                continue
            dias = (reserva.fecha_limite_evaluacion - hoy).days
            plazo = 'vence hoy' if dias == 0 else 'vence mañana' if dias == 1 else f'vence en {dias} días'
            if op['simular']:
                self.stdout.write(f'[simulación] {reserva.codigo_reserva} -> {usuario.correo_usuario} ({plazo})')
                enviados += 1
                continue
            cuerpo = (f'Hola {reserva.viajero.nombre_viajero}:\n\n'
                      f'Tu plazo para evaluar tu visita a {reserva.lugar} ({correos.nombre_modalidad(reserva)}, '
                      f'reserva {reserva.codigo_reserva}) {plazo}.\n\n'
                      f'Tu opinión ayuda a otros viajeros y al emprendimiento. Toma un minuto:\n'
                      f'{correos.enlace("reservas:evaluar", reserva.codigo_reserva)}\n\nEquipo BioTour')
            try:
                send_mail(f'Te quedan pocos días para evaluar tu visita a {reserva.lugar}', cuerpo,
                          settings.DEFAULT_FROM_EMAIL, [usuario.correo_usuario])
            except Exception:  # un correo que falla no detiene a los demás; se reintenta mañana
                registro.warning('No se pudo enviar el recordatorio de %s', reserva.codigo_reserva, exc_info=True)
                fallidos += 1
                continue
            crear_aviso(usuario, TIPO, f'Recuerda evaluar tu visita a {reserva.lugar}: el plazo {plazo}.',
                        reserva=reserva, lugar=reserva.lugar)
            enviados += 1
        self.stdout.write(self.style.SUCCESS(
            f'Recordatorios {"que se enviarían" if op["simular"] else "enviados"}: {enviados} · saltados: {saltados} · con error: {fallidos}.'))
