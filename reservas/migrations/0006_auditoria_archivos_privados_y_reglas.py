import config.archivos_privados
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalogos", "0003_quitar_categorias"),
        ("contenido", "0003_datos_biotour"),
        ("cuentas", "0002_quitar_registro_sernatur"),
        ("fichas", "0003_cuentas_bancarias"),
        (
            "gestion",
            "0004_auditoria_archivos_privados_y_reglas",
        ),
        ("reservas", "0005_plazo_para_reservas_sin_plazo"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="comprobantetransferencia",
            name="archivo_comprobante",
            field=models.FileField(
                max_length=255,
                storage=config.archivos_privados.almacen_privado,
                upload_to="comprobantes/%Y/%m/",
            ),
        ),
        migrations.AlterField(
            model_name="reserva",
            name="archivo_comprobante_devolucion",
            field=models.FileField(
                blank=True,
                max_length=255,
                null=True,
                storage=config.archivos_privados.almacen_privado,
                upload_to="devoluciones/%Y/%m/",
            ),
        ),
        migrations.AlterField(
            model_name="reserva",
            name="archivo_comprobante_transferencia",
            field=models.FileField(
                blank=True,
                max_length=255,
                null=True,
                storage=config.archivos_privados.almacen_privado,
                upload_to="comprobantes/%Y/%m/",
            ),
        ),
        migrations.AddIndex(
            model_name="reserva",
            index=models.Index(
                fields=["estado_reserva", "plazo_subir_comprobante"],
                name="reservas_estado_plazo_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="reserva",
            index=models.Index(
                fields=["lugar", "estado_reserva"], name="reservas_lugar_estado_idx"
            ),
        ),
        migrations.AddConstraint(
            model_name="reprogramacionreserva",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("nueva_fecha_llegada__isnull", True),
                    ("nueva_fecha_salida__gt", models.F("nueva_fecha_llegada")),
                    _connector="OR",
                ),
                name="reprogramacion_salida_despues_de_llegada",
            ),
        ),
        migrations.AddConstraint(
            model_name="reserva",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("cupon__isnull", True),
                    ("campana_descuento__isnull", True),
                    _connector="OR",
                ),
                name="reserva_un_solo_descuento",
            ),
        ),
        migrations.AddConstraint(
            model_name="reserva",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("hora_inicio_actividad__isnull", True),
                    ("hora_fin_actividad__gt", models.F("hora_inicio_actividad")),
                    _connector="OR",
                ),
                name="reserva_actividad_termina_despues",
            ),
        ),
        migrations.RunPython(config.archivos_privados.mover_a_privado('reservas', 'ComprobanteTransferencia', 'archivo_comprobante'), migrations.RunPython.noop),
        migrations.RunPython(config.archivos_privados.mover_a_privado('reservas', 'Reserva', 'archivo_comprobante_transferencia', 'archivo_comprobante_devolucion'), migrations.RunPython.noop),
    ]
