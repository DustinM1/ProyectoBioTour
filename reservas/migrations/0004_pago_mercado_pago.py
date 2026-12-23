import django.db.models.deletion
import reservas.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("reservas", "0003_configuracion_reservas"),
    ]

    operations = [
        migrations.AlterField(
            model_name="reserva",
            name="cargo_procesamiento_pesos",
            field=models.IntegerField(
                default=0,
                help_text="Solo con Mercado Pago: configuracion_reservas.cargo_tarjeta_porcentaje",
            ),
        ),
        migrations.CreateModel(
            name="OrdenPagoReserva",
            fields=[
                (
                    "id_orden_pago_reserva",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "clave_idempotencia",
                    models.CharField(
                        default=reservas.models._nuevo_uuid,
                        editable=False,
                        max_length=36,
                        unique=True,
                    ),
                ),
                (
                    "modo_pago_mercado_pago",
                    models.CharField(
                        choices=[
                            ("demo", "Demo (simulado)"),
                            ("test", "Prueba de Mercado Pago"),
                        ],
                        max_length=8,
                    ),
                ),
                (
                    "id_orden_mercado_pago",
                    models.CharField(
                        blank=True, max_length=100, null=True, unique=True
                    ),
                ),
                ("url_checkout", models.URLField(blank=True, max_length=1000)),
                (
                    "estado_orden_mercado_pago",
                    models.CharField(default="local", max_length=40),
                ),
                ("monto_orden_pesos", models.IntegerField()),
                ("datos_solicitud_orden", models.JSONField(default=dict)),
                ("fecha_hora_creacion_orden", models.DateTimeField(auto_now_add=True)),
                ("fecha_hora_actualizacion_orden", models.DateTimeField(auto_now=True)),
                (
                    "reserva",
                    models.ForeignKey(
                        db_column="id_reserva",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="ordenes_pago",
                        to="reservas.reserva",
                    ),
                ),
            ],
            options={
                "db_table": "ordenes_pago_reserva",
                "ordering": ["fecha_hora_creacion_orden"],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(("monto_orden_pesos__gt", 0)),
                        name="orden_reserva_monto_mayor_que_cero",
                    )
                ],
            },
        ),
    ]
