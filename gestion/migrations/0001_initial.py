import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("fichas", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="ArchivoSolicitudReincorporacion",
            fields=[
                (
                    "id_archivo_solicitud",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "archivo_adjunto",
                    models.FileField(
                        max_length=255, upload_to="reincorporaciones/%Y/%m/"
                    ),
                ),
            ],
            options={
                "verbose_name": "archivo de solicitud",
                "verbose_name_plural": "archivos de solicitud",
                "db_table": "archivos_solicitud_reincorporacion",
            },
        ),
        migrations.CreateModel(
            name="Cupon",
            fields=[
                ("id_cupon", models.AutoField(primary_key=True, serialize=False)),
                ("codigo_cupon", models.CharField(max_length=30, unique=True)),
                (
                    "descripcion_cupon",
                    models.CharField(blank=True, max_length=150, null=True),
                ),
                (
                    "tipo_descuento",
                    models.CharField(
                        choices=[
                            ("porcentaje", "Porcentaje"),
                            ("monto_fijo", "Monto fijo"),
                        ],
                        max_length=20,
                    ),
                ),
                ("valor_descuento", models.IntegerField()),
                (
                    "alcance_cupon",
                    models.CharField(
                        choices=[
                            (
                                "todas_las_cabanas_de_biotour",
                                "Todas las cabañas de BioTour",
                            ),
                            (
                                "todas_las_cabanas_de_un_emprendedor",
                                "Todas las cabañas de un emprendedor",
                            ),
                            ("una_sola_unidad", "Una sola unidad"),
                        ],
                        default="todas_las_cabanas_de_biotour",
                        max_length=40,
                    ),
                ),
                ("nota_acuerdo_pyme", models.TextField(blank=True, null=True)),
                ("fecha_hora_inicio_cupon", models.DateTimeField()),
                ("fecha_hora_fin_cupon", models.DateTimeField(blank=True, null=True)),
                (
                    "usos_maximos_cupon",
                    models.IntegerField(
                        blank=True, help_text="Vacío = sin límite", null=True
                    ),
                ),
                ("cupon_activo", models.BooleanField(default=True)),
            ],
            options={
                "verbose_name": "cupón",
                "verbose_name_plural": "cupones",
                "db_table": "cupones",
            },
        ),
        migrations.CreateModel(
            name="LugarEnCampana",
            fields=[
                (
                    "id_lugar_en_campana",
                    models.AutoField(primary_key=True, serialize=False),
                ),
            ],
            options={
                "verbose_name": "lugar en campaña",
                "verbose_name_plural": "lugares en campaña",
                "db_table": "lugares_en_campana",
            },
        ),
        migrations.CreateModel(
            name="SancionDeLugar",
            fields=[
                ("id_sancion", models.AutoField(primary_key=True, serialize=False)),
                (
                    "tipo_sancion",
                    models.CharField(
                        choices=[
                            ("penalizacion", "Penalización"),
                            ("baja_calificacion", "Baja calificación"),
                            ("falta_de_pago", "Falta de pago"),
                        ],
                        max_length=30,
                    ),
                ),
                ("motivo_sancion", models.TextField()),
                ("fecha_hora_inicio_sancion", models.DateTimeField()),
                ("fecha_hora_fin_sancion", models.DateTimeField(blank=True, null=True)),
                (
                    "fecha_hora_registro_sancion",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
            ],
            options={
                "verbose_name": "sanción de lugar",
                "verbose_name_plural": "sanciones de lugar",
                "db_table": "sanciones_de_lugar",
            },
        ),
        migrations.CreateModel(
            name="SolicitudReincorporacion",
            fields=[
                (
                    "id_solicitud_reincorporacion",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("antecedentes_mejora", models.TextField()),
                ("es_revision_por_error", models.BooleanField(default=False)),
                (
                    "fecha_hora_solicitud_reincorporacion",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                ("fecha_limite_respuesta", models.DateField()),
                (
                    "estado_solicitud",
                    models.CharField(
                        choices=[
                            ("pendiente", "Pendiente"),
                            ("aprobada", "Aprobada"),
                            ("rechazada", "Rechazada"),
                        ],
                        default="pendiente",
                        max_length=20,
                    ),
                ),
                ("motivo_respuesta_solicitud", models.TextField(blank=True, null=True)),
                ("fecha_fin_seguimiento", models.DateField(blank=True, null=True)),
                (
                    "fecha_hora_respuesta_solicitud",
                    models.DateTimeField(blank=True, null=True),
                ),
            ],
            options={
                "verbose_name": "solicitud de reincorporación",
                "verbose_name_plural": "solicitudes de reincorporación",
                "db_table": "solicitudes_reincorporacion",
            },
        ),
        migrations.CreateModel(
            name="Aviso",
            fields=[
                ("id_aviso", models.AutoField(primary_key=True, serialize=False)),
                (
                    "tipo_aviso",
                    models.CharField(
                        help_text="Ej.: reserva_aceptada, postulacion_rechazada, alerta_baja_calificacion",
                        max_length=40,
                    ),
                ),
                ("mensaje_aviso", models.TextField(blank=True, null=True)),
                (
                    "fecha_hora_aviso",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                ("aviso_leido", models.BooleanField(default=False)),
                (
                    "lugar",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_lugar",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="avisos",
                        to="fichas.lugarturistico",
                    ),
                ),
            ],
            options={
                "verbose_name": "aviso",
                "verbose_name_plural": "avisos",
                "db_table": "avisos",
                "ordering": ["-fecha_hora_aviso"],
            },
        ),
    ]
