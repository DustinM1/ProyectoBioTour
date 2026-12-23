from django.core.management.base import BaseCommand

from cuentas.models import Emprendedor
from cuentas.opciones import EstadoPostulacion
from pagos import servicios


class Command(BaseCommand):
    help = "Crea las mensualidades vencidas y envía los avisos de renovación."

    def handle(self, *args, **opciones):
        cuotas = avisos = 0
        for emprendedor in Emprendedor.objects.filter(estado_postulacion=EstadoPostulacion.APROBADA):
            if servicios.renovar(emprendedor):
                cuotas += 1
            emprendedor.refresh_from_db()
            if servicios.enviar_aviso_renovacion(emprendedor):
                avisos += 1
        self.stdout.write(self.style.SUCCESS(f"Mensualidades creadas: {cuotas}. Avisos enviados: {avisos}."))
