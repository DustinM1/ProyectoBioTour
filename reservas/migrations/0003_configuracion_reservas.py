import datetime
import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("reservas", "0002_reservas_v11"),
    ]

    operations = [
        migrations.CreateModel(
            name="ConfiguracionReservas",
            fields=[
                (
                    "id_configuracion_reservas",
                    models.PositiveSmallIntegerField(
                        default=1, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "tasa_iva_porcentaje",
                    models.DecimalField(
                        decimal_places=2,
                        default=19,
                        help_text="Tasa del IVA en Chile. Hoy es 19 %. Si la ley la cambia, se cambia aquí y vale para las reservas nuevas.",
                        max_digits=5,
                        validators=[
                            django.core.validators.MinValueValidator(0),
                            django.core.validators.MaxValueValidator(50),
                        ],
                        verbose_name="IVA (%)",
                    ),
                ),
                (
                    "cargo_tarjeta_porcentaje",
                    models.DecimalField(
                        decimal_places=2,
                        default=2,
                        max_digits=5,
                        validators=[
                            django.core.validators.MinValueValidator(0),
                            django.core.validators.MaxValueValidator(100),
                        ],
                    ),
                ),
                (
                    "plazo_pago_minutos",
                    models.PositiveIntegerField(
                        default=1440,
                        help_text="Tiempo que tiene el viajero para transferir y subir el comprobante.",
                        validators=[
                            django.core.validators.MinValueValidator(5),
                            django.core.validators.MaxValueValidator(1440),
                        ],
                    ),
                ),
                (
                    "hora_inicio_revision_pagos",
                    models.TimeField(default=datetime.time(8, 30)),
                ),
                (
                    "hora_fin_revision_pagos",
                    models.TimeField(default=datetime.time(22, 0)),
                ),
                (
                    "publicaciones_informativas_habilitadas",
                    models.BooleanField(default=True),
                ),
            ],
            options={
                "verbose_name": "configuración de reservas",
                "verbose_name_plural": "configuración de reservas",
                "db_table": "configuracion_reservas",
            },
        ),
        migrations.AddField(
            model_name="reserva",
            name="tasa_iva_aplicada",
            field=models.DecimalField(
                decimal_places=2,
                default=19,
                help_text="La tasa de IVA vigente al reservar. No cambia si después cambia la tasa.",
                max_digits=5,
            ),
        ),
    ]
