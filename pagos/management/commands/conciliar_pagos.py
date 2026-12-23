from django.conf import settings
from django.core.management.base import BaseCommand

from pagos import mercado_pago, servicios
from pagos.models import OrdenPagoMercadoPago


class Command(BaseCommand):
    help = "Consulta en Mercado Pago las órdenes abiertas y acredita las pagadas."

    def handle(self, *args, **opciones):
        if settings.MP_MODE != "test":
            self.stdout.write("MP_MODE no es test: no hay órdenes reales que consultar.")
            return
        ordenes = OrdenPagoMercadoPago.objects.filter(
            modo_pago_mercado_pago="test",
            id_orden_mercado_pago__isnull=False,
            cuota__fecha_hora_pago_cuota__isnull=True,
            cuota__cuota_anulada=False,
        ).exclude(estado_orden_mercado_pago__in=("canceled", "expired", "failed"))
        acreditadas = 0
        for orden in ordenes:
            try:
                cuota = servicios.conciliar_orden(orden)
                if cuota.fecha_hora_pago_cuota:
                    acreditadas += 1
            except mercado_pago.ErrorMercadoPago as error:
                self.stdout.write(f"Orden {orden.id_orden_mercado_pago}: {error}")
        self.stdout.write(self.style.SUCCESS(f"Cuotas acreditadas: {acreditadas}."))
        from reservas import pago_mercado_pago
        from reservas.models import OrdenPagoReserva
        confirmadas = tardios = 0
        for orden in OrdenPagoReserva.objects.filter(
            modo_pago_mercado_pago="test", id_orden_mercado_pago__isnull=False,
            reserva__estado_pago_mercado_pago__in=("pendiente", "rechazado"), reserva__medio_pago_reserva="mercado_pago",
        ).exclude(estado_orden_mercado_pago__in=("canceled", "expired", "failed")):
            try:
                resultado = pago_mercado_pago.conciliar(orden)
                confirmadas += resultado == "aprobado"
                tardios += resultado == "fuera_de_plazo"
            except mercado_pago.ErrorMercadoPago as error:
                self.stdout.write(f"Orden {orden.id_orden_mercado_pago}: {error}")
        self.stdout.write(self.style.SUCCESS(f"Reservas confirmadas: {confirmadas}."))
        if tardios:
            self.stdout.write(self.style.WARNING(f"Pagos que llegaron después de que la reserva expiró (hay que devolverlos): {tardios}."))
