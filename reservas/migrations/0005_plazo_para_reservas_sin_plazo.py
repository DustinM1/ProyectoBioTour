import datetime

from django.db import migrations


def poner_plazo(apps, schema_editor):
    Reserva = apps.get_model('reservas', 'Reserva')
    Configuracion = apps.get_model('reservas', 'ConfiguracionReservas')
    configuracion = Configuracion.objects.filter(pk=1).first()
    minutos = configuracion.plazo_pago_minutos if configuracion else 24 * 60
    for reserva in Reserva.objects.filter(estado_reserva__in=('esperando_pago', 'pago_observado'), plazo_subir_comprobante__isnull=True):
        reserva.plazo_subir_comprobante = reserva.fecha_hora_solicitud_reserva + datetime.timedelta(minutes=minutos)
        reserva.save(update_fields=['plazo_subir_comprobante'])


class Migration(migrations.Migration):
    dependencies = [('reservas', '0004_pago_mercado_pago')]
    operations = [migrations.RunPython(poner_plazo, migrations.RunPython.noop)]
