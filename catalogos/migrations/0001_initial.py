import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Categoria",
            fields=[
                ("id_categoria", models.AutoField(primary_key=True, serialize=False)),
                (
                    "nombre_categoria",
                    models.CharField(
                        max_length=60, unique=True, verbose_name="categoría"
                    ),
                ),
                (
                    "categoria_activa",
                    models.BooleanField(default=True, verbose_name="activa"),
                ),
            ],
            options={
                "verbose_name": "categoría",
                "verbose_name_plural": "categorías",
                "db_table": "categorias",
                "ordering": ["nombre_categoria"],
            },
        ),
        migrations.CreateModel(
            name="Comodidad",
            fields=[
                ("id_comodidad", models.AutoField(primary_key=True, serialize=False)),
                (
                    "nombre_comodidad",
                    models.CharField(
                        max_length=80, unique=True, verbose_name="comodidad"
                    ),
                ),
                (
                    "comodidad_activa",
                    models.BooleanField(default=True, verbose_name="activa"),
                ),
            ],
            options={
                "verbose_name": "comodidad",
                "verbose_name_plural": "comodidades",
                "db_table": "comodidades",
                "ordering": ["nombre_comodidad"],
            },
        ),
        migrations.CreateModel(
            name="Comuna",
            fields=[
                ("id_comuna", models.AutoField(primary_key=True, serialize=False)),
                (
                    "nombre_comuna",
                    models.CharField(max_length=80, unique=True, verbose_name="comuna"),
                ),
                (
                    "comuna_activa",
                    models.BooleanField(default=True, verbose_name="activa"),
                ),
            ],
            options={
                "db_table": "comunas",
                "ordering": ["nombre_comuna"],
            },
        ),
        migrations.CreateModel(
            name="CriterioEvaluacion",
            fields=[
                (
                    "id_criterio_evaluacion",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "nombre_criterio",
                    models.CharField(
                        max_length=80, unique=True, verbose_name="criterio"
                    ),
                ),
                (
                    "descripcion_criterio",
                    models.CharField(
                        blank=True, max_length=200, verbose_name="descripción"
                    ),
                ),
                (
                    "orden_en_formulario",
                    models.PositiveSmallIntegerField(
                        default=0, verbose_name="orden en el formulario"
                    ),
                ),
                (
                    "criterio_activo",
                    models.BooleanField(default=True, verbose_name="activo"),
                ),
            ],
            options={
                "verbose_name": "criterio de evaluación",
                "verbose_name_plural": "criterios de evaluación",
                "db_table": "criterios_evaluacion",
                "ordering": ["orden_en_formulario", "nombre_criterio"],
            },
        ),
        migrations.CreateModel(
            name="PlanSuscripcion",
            fields=[
                (
                    "id_plan_suscripcion",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "codigo_plan",
                    models.CharField(
                        choices=[
                            ("digital", "Presencia Digital"),
                            ("impulso", "Impulso BioTour"),
                            ("medida", "BioTour a tu Medida"),
                        ],
                        max_length=12,
                        unique=True,
                        verbose_name="código",
                    ),
                ),
                (
                    "nombre_plan",
                    models.CharField(
                        help_text="Plan 1, Plan 2, Plan 3",
                        max_length=50,
                        unique=True,
                        verbose_name="plan",
                    ),
                ),
                (
                    "nombre_comercial_plan",
                    models.CharField(max_length=80, verbose_name="nombre comercial"),
                ),
                (
                    "descripcion_plan",
                    models.CharField(
                        blank=True, max_length=255, verbose_name="descripción"
                    ),
                ),
                (
                    "precio_mensual_pesos",
                    models.PositiveIntegerField(
                        blank=True, null=True, verbose_name="precio mensual ($)"
                    ),
                ),
                (
                    "beneficios_plan",
                    models.TextField(
                        blank=True,
                        help_text="Uno por línea.",
                        verbose_name="beneficios",
                    ),
                ),
                (
                    "videos_mensuales_incluidos",
                    models.PositiveSmallIntegerField(
                        blank=True,
                        help_text="Vacío = se acuerda con la pyme.",
                        null=True,
                        verbose_name="videos mensuales incluidos",
                    ),
                ),
                (
                    "orden_en_formulario",
                    models.PositiveSmallIntegerField(
                        default=0, verbose_name="orden en el formulario"
                    ),
                ),
                (
                    "disponible_al_postular",
                    models.BooleanField(
                        default=True, verbose_name="disponible al postular"
                    ),
                ),
            ],
            options={
                "verbose_name": "plan de suscripción",
                "verbose_name_plural": "planes de suscripción",
                "db_table": "planes_suscripcion",
                "ordering": ["orden_en_formulario", "nombre_plan"],
            },
        ),
        migrations.CreateModel(
            name="PoliticaCancelacion",
            fields=[
                (
                    "id_politica_cancelacion",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "nombre_politica",
                    models.CharField(
                        max_length=30, unique=True, verbose_name="política"
                    ),
                ),
                (
                    "detalle_reembolso",
                    models.TextField(verbose_name="detalle del reembolso"),
                ),
                (
                    "politica_activa",
                    models.BooleanField(default=True, verbose_name="activa"),
                ),
            ],
            options={
                "verbose_name": "política de cancelación",
                "verbose_name_plural": "políticas de cancelación",
                "db_table": "politicas_cancelacion",
                "ordering": ["id_politica_cancelacion"],
            },
        ),
        migrations.CreateModel(
            name="TipoServicio",
            fields=[
                (
                    "id_tipo_servicio",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "nombre_tipo_servicio",
                    models.CharField(
                        max_length=60, unique=True, verbose_name="tipo de servicio"
                    ),
                ),
                (
                    "grupo_tipo_servicio",
                    models.CharField(
                        choices=[
                            ("Alojamiento", "Alojamiento"),
                            ("Actividades al aire libre", "Actividades al aire libre"),
                            ("Experiencias", "Experiencias"),
                            (
                                "Espacios y otros servicios",
                                "Espacios y otros servicios",
                            ),
                        ],
                        max_length=40,
                        verbose_name="grupo",
                    ),
                ),
                (
                    "tipo_servicio_activo",
                    models.BooleanField(default=True, verbose_name="activo"),
                ),
            ],
            options={
                "verbose_name": "tipo de servicio",
                "verbose_name_plural": "tipos de servicio",
                "db_table": "tipos_servicio",
                "ordering": ["grupo_tipo_servicio", "nombre_tipo_servicio"],
            },
        ),
        migrations.CreateModel(
            name="TramoPoliticaCancelacion",
            fields=[
                ("id_tramo", models.AutoField(primary_key=True, serialize=False)),
                (
                    "horas_minimas_anticipacion",
                    models.PositiveIntegerField(
                        verbose_name="desde cuántas horas antes"
                    ),
                ),
                (
                    "porcentaje_devolucion",
                    models.PositiveSmallIntegerField(
                        validators=[
                            django.core.validators.MinValueValidator(0),
                            django.core.validators.MaxValueValidator(100),
                        ],
                        verbose_name="porcentaje de devolución",
                    ),
                ),
                (
                    "politica_cancelacion",
                    models.ForeignKey(
                        db_column="id_politica_cancelacion",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="tramos",
                        to="catalogos.politicacancelacion",
                        verbose_name="política",
                    ),
                ),
            ],
            options={
                "verbose_name": "tramo de política de cancelación",
                "verbose_name_plural": "tramos de política de cancelación",
                "db_table": "tramos_politica_cancelacion",
                "ordering": ["politica_cancelacion", "-horas_minimas_anticipacion"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("politica_cancelacion", "horas_minimas_anticipacion"),
                        name="tramo_unico_por_politica",
                    )
                ],
            },
        ),
    ]
