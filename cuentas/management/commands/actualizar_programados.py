from django.core.management.base import BaseCommand

from cuentas.servicios import reactivar_suspensiones_terminadas
from reservas.servicios import expirar_sin_comprobante


class Command(BaseCommand):
    help = "Reactiva las cuentas cuya suspensión ya terminó y cancela las reservas sin comprobante a tiempo."

    def handle(self, *args, **opciones):
        cantidad = reactivar_suspensiones_terminadas()
        self.stdout.write(self.style.SUCCESS(f"Cuentas reactivadas: {cantidad}"))
        vencidas = expirar_sin_comprobante()
        self.stdout.write(self.style.SUCCESS(f"Reservas canceladas por no subir el comprobante a tiempo: {vencidas}"))
        from panel.views_lugares import levantar_sanciones_vencidas
        self.stdout.write(self.style.SUCCESS(f"Lugares que terminaron su sanción: {levantar_sanciones_vencidas()}"))
        from fichas.calidad import avisar_fin_de_seguimiento
        self.stdout.write(self.style.SUCCESS(f"Seguimientos de 90 días terminados (aviso a la administradora): {avisar_fin_de_seguimiento()}"))
