"""Comando: python manage.py actualizar_programados

Regla general 5 de la v6: lo programado empieza y termina solo según sus fechas.
Los banners, anuncios, campañas y términos ya se muestran según sus fechas al abrir
la página. Lo que sí hay que cambiar en la base de datos es el estado de las cuentas
cuya suspensión terminó, y las reservas a las que se les venció el plazo para subir el comprobante.

Se puede correr a mano, o programarlo para que corra cada cierto tiempo
(Programador de tareas de Windows, o el servidor donde se publique la página).
"""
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
        # Equipo B: calificación mínima (términos para prestadores, puntos 16 y 17)
        from fichas.calidad import avisar_fin_de_seguimiento, suspender_por_calificacion
        self.stdout.write(self.style.SUCCESS(f"Pymes suspendidas por calificación: {suspender_por_calificacion()}"))
        self.stdout.write(self.style.SUCCESS(f"Seguimientos de 90 días terminados (aviso a la administradora): {avisar_fin_de_seguimiento()}"))
