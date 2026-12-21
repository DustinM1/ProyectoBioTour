"""
python manage.py recordar_plazos   (una vez al día, por ejemplo a las 9:00)

Recuerda a las pymes los plazos de los términos para prestadores (punto 12), con un aviso y un correo:
- Devoluciones pendientes cuyo plazo de 3 días hábiles vence hoy o mañana (o ya venció).
- Comprobantes que llevan más de 24 horas sin revisar.
No repite el mismo recordatorio el mismo día.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from catalogos import opciones
from cuentas.avisos import crear_aviso
from gestion.models import Aviso
from reservas import plazos
from reservas.models import Reserva

E = opciones.EstadoReserva


class Command(BaseCommand):
    help = 'Recuerda a las pymes las devoluciones y los comprobantes con el plazo encima.'

    def handle(self, *args, **opciones_cmd):
        hoy = timezone.localdate()
        inicio_hoy = timezone.make_aware(timezone.datetime.combine(hoy, timezone.datetime.min.time()))
        enviados = 0

        def ya_avisado(reserva, tipo):
            return Aviso.objects.filter(reserva=reserva, tipo_aviso=tipo, fecha_hora_aviso__gte=inicio_hoy).exists()

        devoluciones = Reserva.objects.filter(estado_reserva=E.CANCELADA, monto_devolucion_pesos__gt=0,
                                              fecha_hora_devolucion__isnull=True).select_related('lugar__emprendedor__usuario')
        for r in devoluciones:
            texto, urgencia = plazos.texto_plazo_devolucion(r, hoy)
            if urgencia == 'normal' or ya_avisado(r, 'plazo_devolucion'):
                continue
            crear_aviso(r.lugar.emprendedor.usuario, 'plazo_devolucion',
                        f'Recuerda devolver {r.monto_devolucion_pesos:,} pesos de la reserva {r.codigo_reserva}: {texto} '.replace(',', '.')
                        + 'Cuando transfieras, sube el comprobante en el detalle de la reserva.', reserva=r, lugar=r.lugar)
            enviados += 1

        for r in Reserva.objects.filter(estado_reserva=E.PENDIENTE_CONFIRMACION).select_related('lugar__emprendedor__usuario'):
            if plazos.horas_esperando_comprobante(r) < plazos.HORAS_REVISAR_COMPROBANTE or ya_avisado(r, 'comprobante_sin_revisar'):
                continue
            crear_aviso(r.lugar.emprendedor.usuario, 'comprobante_sin_revisar',
                        f'El comprobante de la reserva {r.codigo_reserva} lleva más de 24 horas sin revisar. '
                        'Revisa si llegó la transferencia y acepta la reserva, o pídele al viajero que la revise.', reserva=r, lugar=r.lugar)
            enviados += 1
        self.stdout.write(self.style.SUCCESS(f'Recordatorios de plazos enviados: {enviados}.'))
