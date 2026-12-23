import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


def separar_iva(apps, schema_editor):
    Reserva = apps.get_model('reservas', 'Reserva')
    for r in Reserva.objects.filter(precio_neto_pesos=0, precio_total_pesos__gt=0):
        r.precio_neto_pesos = round(r.precio_total_pesos * 100 / 119)
        r.iva_pesos = r.precio_total_pesos - r.precio_neto_pesos
        r.save(update_fields=['precio_neto_pesos', 'iva_pesos'])


class Migration(migrations.Migration):

    dependencies = [
        ("reservas", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="reserva",
            name="cargo_procesamiento_pesos",
            field=models.IntegerField(
                default=0, help_text="Solo con tarjeta (todavía no se usa)"
            ),
        ),
        migrations.AddField(
            model_name="reserva",
            name="datos_cuenta_bancaria_al_reservar",
            field=models.JSONField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="reserva",
            name="iva_pesos",
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name="reserva",
            name="precio_neto_pesos",
            field=models.IntegerField(default=0),
        ),
        migrations.AlterField(
            model_name="reserva",
            name="estado_reserva",
            field=models.CharField(
                choices=[
                    ("esperando_pago", "Esperando pago"),
                    ("pendiente_confirmacion", "Pendiente de confirmación"),
                    ("pago_observado", "Pago observado"),
                    ("pago_rechazado", "Pago rechazado"),
                    ("aceptada", "Aceptada"),
                    ("expirada", "Expirada"),
                    ("cancelada", "Cancelada"),
                    ("no_se_presento", "No se presentó"),
                ],
                default="esperando_pago",
                max_length=30,
            ),
        ),
        migrations.AlterField(
            model_name="reserva",
            name="plazo_subir_comprobante",
            field=models.DateTimeField(
                blank=True, db_column="fecha_hora_limite_pago", null=True
            ),
        ),
        migrations.CreateModel(
            name="ComprobanteTransferencia",
            fields=[
                ("id_comprobante", models.AutoField(primary_key=True, serialize=False)),
                (
                    "archivo_comprobante",
                    models.FileField(max_length=255, upload_to="comprobantes/%Y/%m/"),
                ),
                (
                    "huella_archivo",
                    models.CharField(
                        help_text="SHA-256 del archivo. Detecta un comprobante repetido (regla 40)",
                        max_length=64,
                        unique=True,
                    ),
                ),
                ("numero_operacion", models.CharField(max_length=80)),
                ("titular_transferencia", models.CharField(max_length=150)),
                (
                    "estado_comprobante",
                    models.CharField(
                        choices=[
                            ("pendiente", "Pendiente de revisión"),
                            ("observado", "Observado"),
                            ("rechazado", "Rechazado"),
                            ("aprobado", "Aprobado"),
                        ],
                        default="pendiente",
                        max_length=20,
                    ),
                ),
                (
                    "nota_revision_comprobante",
                    models.TextField(
                        blank=True,
                        help_text="Qué debe corregir, si se observa o rechaza",
                        null=True,
                    ),
                ),
                (
                    "fecha_hora_revision_comprobante",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "fecha_hora_subida_comprobante",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "reserva",
                    models.ForeignKey(
                        db_column="id_reserva",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="comprobantes",
                        to="reservas.reserva",
                    ),
                ),
                (
                    "usuario_revisor",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_usuario_revisor",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "comprobante de transferencia",
                "verbose_name_plural": "comprobantes de transferencia",
                "db_table": "comprobantes_transferencia",
                "ordering": ["-fecha_hora_subida_comprobante"],
            },
        ),
        migrations.CreateModel(
            name="EventoReserva",
            fields=[
                (
                    "id_evento_reserva",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("accion_reserva", models.CharField(max_length=80)),
                ("detalle_evento_reserva", models.TextField(blank=True, null=True)),
                (
                    "fecha_hora_evento_reserva",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "reserva",
                    models.ForeignKey(
                        db_column="id_reserva",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="eventos",
                        to="reservas.reserva",
                    ),
                ),
                (
                    "usuario_que_actuo",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_usuario_que_actuo",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "evento de la reserva",
                "verbose_name_plural": "eventos de la reserva",
                "db_table": "eventos_reserva",
                "ordering": ["fecha_hora_evento_reserva", "id_evento_reserva"],
            },
        ),
        migrations.CreateModel(
            name="ReprogramacionReserva",
            fields=[
                (
                    "id_reprogramacion",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("motivo_reprogramacion", models.TextField()),
                ("nueva_fecha_llegada", models.DateField(blank=True, null=True)),
                ("nueva_fecha_salida", models.DateField(blank=True, null=True)),
                ("nueva_fecha_actividad", models.DateField(blank=True, null=True)),
                (
                    "nueva_hora_inicio_actividad",
                    models.TimeField(blank=True, null=True),
                ),
                (
                    "estado_reprogramacion",
                    models.CharField(
                        choices=[
                            ("pendiente", "Esperando respuesta del viajero"),
                            ("aceptada", "Aceptada"),
                            ("rechazada", "Rechazada"),
                            ("anulada", "Anulada"),
                        ],
                        default="pendiente",
                        max_length=20,
                    ),
                ),
                (
                    "fecha_hora_propuesta",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                ("fecha_hora_respuesta", models.DateTimeField(blank=True, null=True)),
                (
                    "propuesta_por",
                    models.ForeignKey(
                        db_column="id_usuario_propone",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "reserva",
                    models.ForeignKey(
                        db_column="id_reserva",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="reprogramaciones",
                        to="reservas.reserva",
                    ),
                ),
            ],
            options={
                "verbose_name": "reprogramación de reserva",
                "verbose_name_plural": "reprogramaciones de reserva",
                "db_table": "reprogramaciones_reserva",
                "ordering": ["-fecha_hora_propuesta"],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(
                                ("nueva_fecha_actividad__isnull", True),
                                ("nueva_fecha_llegada__isnull", False),
                                ("nueva_fecha_salida__isnull", False),
                            ),
                            models.Q(
                                ("nueva_fecha_actividad__isnull", False),
                                ("nueva_fecha_llegada__isnull", True),
                                ("nueva_fecha_salida__isnull", True),
                                ("nueva_hora_inicio_actividad__isnull", False),
                            ),
                            _connector="OR",
                        ),
                        name="reprogramacion_de_unidad_o_de_actividad",
                    )
                ],
            },
        ),
        migrations.RunPython(separar_iva, migrations.RunPython.noop),
    ]
