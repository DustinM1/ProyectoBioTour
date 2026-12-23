import django.core.validators
import django.db.models.deletion
import django.utils.timezone
import pagos.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("catalogos", "0001_initial"),
        ("cuentas", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ConfiguracionPlanes",
            fields=[
                (
                    "id_configuracion_planes",
                    models.PositiveSmallIntegerField(
                        default=1, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "dias_prueba_gratis",
                    models.PositiveSmallIntegerField(
                        default=7,
                        validators=[
                            django.core.validators.MinValueValidator(1),
                            django.core.validators.MaxValueValidator(90),
                        ],
                        verbose_name="días de prueba gratis",
                    ),
                ),
                (
                    "dias_gracia_pago",
                    models.PositiveSmallIntegerField(
                        default=5,
                        help_text="Días corridos desde el vencimiento (términos para prestadores, punto 5.5).",
                        validators=[django.core.validators.MaxValueValidator(15)],
                        verbose_name="días de gracia",
                    ),
                ),
                (
                    "dias_aviso_renovacion",
                    models.PositiveSmallIntegerField(
                        default=5,
                        validators=[django.core.validators.MaxValueValidator(15)],
                        verbose_name="días de aviso antes de renovar",
                    ),
                ),
                (
                    "cambios_plan_por_ciclo",
                    models.PositiveSmallIntegerField(
                        default=1,
                        validators=[
                            django.core.validators.MinValueValidator(1),
                            django.core.validators.MaxValueValidator(5),
                        ],
                        verbose_name="cambios de plan por ciclo",
                    ),
                ),
                (
                    "prorratear_ascenso_plan",
                    models.BooleanField(
                        default=True,
                        help_text="Si se desmarca, se cobra la diferencia completa.",
                        verbose_name="cobrar proporcional al subir de plan",
                    ),
                ),
            ],
            options={
                "verbose_name": "configuración de planes",
                "verbose_name_plural": "configuración de planes",
                "db_table": "configuracion_planes",
            },
        ),
        migrations.CreateModel(
            name="CuotaSuscripcion",
            fields=[
                ("id_cuota", models.AutoField(primary_key=True, serialize=False)),
                (
                    "referencia_cuota",
                    models.CharField(
                        default=pagos.models.nuevo_uuid,
                        editable=False,
                        max_length=36,
                        unique=True,
                    ),
                ),
                (
                    "monto_cuota_pesos",
                    models.PositiveIntegerField(verbose_name="monto ($)"),
                ),
                (
                    "concepto_cuota",
                    models.CharField(max_length=150, verbose_name="concepto"),
                ),
                (
                    "tipo_cuota",
                    models.CharField(
                        choices=[
                            ("mensualidad", "Mensualidad"),
                            ("ascenso_plan", "Cambio de plan (ascenso)"),
                        ],
                        default="mensualidad",
                        max_length=20,
                        verbose_name="tipo",
                    ),
                ),
                (
                    "fecha_hora_vencimiento_cuota",
                    models.DateTimeField(verbose_name="vence"),
                ),
                (
                    "fecha_hora_creacion_cuota",
                    models.DateTimeField(auto_now_add=True, verbose_name="creada"),
                ),
                (
                    "fecha_hora_pago_cuota",
                    models.DateTimeField(blank=True, null=True, verbose_name="pagada"),
                ),
                (
                    "fecha_hora_inicio_periodo",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="cubre desde"
                    ),
                ),
                (
                    "fecha_hora_fin_periodo",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="cubre hasta"
                    ),
                ),
                (
                    "precio_plan_objetivo_pesos",
                    models.PositiveIntegerField(
                        blank=True,
                        null=True,
                        verbose_name="precio mensual del plan ($)",
                    ),
                ),
                (
                    "fecha_hora_limite_ciclo",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="fin del ciclo del ascenso"
                    ),
                ),
                (
                    "dias_restantes_cobro",
                    models.PositiveSmallIntegerField(blank=True, null=True),
                ),
                (
                    "dias_ciclo_cobro",
                    models.PositiveSmallIntegerField(blank=True, null=True),
                ),
                (
                    "diferencia_cobro_pesos",
                    models.PositiveIntegerField(blank=True, null=True),
                ),
                (
                    "es_renovacion",
                    models.BooleanField(default=False, verbose_name="renovación"),
                ),
                (
                    "en_revision",
                    models.BooleanField(default=False, verbose_name="en revisión"),
                ),
                (
                    "cuota_anulada",
                    models.BooleanField(default=False, verbose_name="anulada"),
                ),
                (
                    "monto_devuelto_pesos",
                    models.PositiveIntegerField(
                        blank=True, null=True, verbose_name="monto devuelto ($)"
                    ),
                ),
                (
                    "fecha_hora_devolucion_cuota",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="devuelta"
                    ),
                ),
                (
                    "emprendedor",
                    models.ForeignKey(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="cuotas",
                        to="cuentas.emprendedor",
                    ),
                ),
                (
                    "plan_suscripcion",
                    models.ForeignKey(
                        db_column="id_plan_suscripcion",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.plansuscripcion",
                        verbose_name="plan",
                    ),
                ),
                (
                    "plan_suscripcion_origen",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_plan_suscripcion_origen",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.plansuscripcion",
                        verbose_name="plan desde el que sube",
                    ),
                ),
            ],
            options={
                "verbose_name": "cuota de suscripción",
                "verbose_name_plural": "cuotas de suscripción",
                "db_table": "cuotas_suscripcion",
                "ordering": ["-fecha_hora_creacion_cuota"],
            },
        ),
        migrations.CreateModel(
            name="CambioPlan",
            fields=[
                ("id_cambio_plan", models.AutoField(primary_key=True, serialize=False)),
                (
                    "tipo_cambio_plan",
                    models.CharField(
                        choices=[("ascenso", "Ascenso"), ("descenso", "Descenso")],
                        max_length=12,
                        verbose_name="tipo",
                    ),
                ),
                (
                    "estado_cambio_plan",
                    models.CharField(
                        choices=[
                            ("pendiente_pago", "Pendiente de pago"),
                            ("programado", "Programado"),
                            ("aplicado", "Aplicado"),
                            ("cancelado", "Cancelado"),
                        ],
                        max_length=16,
                        verbose_name="estado",
                    ),
                ),
                (
                    "fecha_hora_fin_ciclo_cambio",
                    models.DateTimeField(verbose_name="fin del ciclo en que se pidió"),
                ),
                ("fecha_hora_creacion_cambio", models.DateTimeField(auto_now_add=True)),
                (
                    "fecha_hora_actualizacion_cambio",
                    models.DateTimeField(auto_now=True),
                ),
                (
                    "fecha_hora_aplicacion_cambio",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "emprendedor",
                    models.ForeignKey(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="cambios_plan",
                        to="cuentas.emprendedor",
                    ),
                ),
                (
                    "plan_suscripcion_destino",
                    models.ForeignKey(
                        db_column="id_plan_suscripcion_destino",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.plansuscripcion",
                        verbose_name="hacia",
                    ),
                ),
                (
                    "plan_suscripcion_origen",
                    models.ForeignKey(
                        db_column="id_plan_suscripcion_origen",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.plansuscripcion",
                        verbose_name="desde",
                    ),
                ),
                (
                    "cuota",
                    models.OneToOneField(
                        blank=True,
                        db_column="id_cuota",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="cambio_plan",
                        to="pagos.cuotasuscripcion",
                    ),
                ),
            ],
            options={
                "verbose_name": "cambio de plan",
                "verbose_name_plural": "cambios de plan",
                "db_table": "cambios_de_plan",
                "ordering": ["-fecha_hora_creacion_cambio"],
            },
        ),
        migrations.CreateModel(
            name="OrdenPagoMercadoPago",
            fields=[
                ("id_orden_pago", models.AutoField(primary_key=True, serialize=False)),
                (
                    "clave_idempotencia",
                    models.CharField(
                        default=pagos.models.nuevo_uuid,
                        editable=False,
                        max_length=36,
                        unique=True,
                    ),
                ),
                (
                    "modo_pago_mercado_pago",
                    models.CharField(
                        choices=[
                            ("demo", "Simulación local"),
                            ("test", "Ambiente de prueba de Mercado Pago"),
                        ],
                        max_length=8,
                        verbose_name="modo",
                    ),
                ),
                (
                    "id_orden_mercado_pago",
                    models.CharField(
                        blank=True,
                        max_length=100,
                        null=True,
                        unique=True,
                        verbose_name="orden en Mercado Pago",
                    ),
                ),
                (
                    "url_checkout",
                    models.URLField(
                        blank=True, max_length=1000, verbose_name="página de pago"
                    ),
                ),
                (
                    "estado_orden_mercado_pago",
                    models.CharField(
                        default="local",
                        max_length=40,
                        verbose_name="estado en Mercado Pago",
                    ),
                ),
                (
                    "datos_solicitud_orden",
                    models.JSONField(default=dict, verbose_name="lo que se envió"),
                ),
                ("fecha_hora_creacion_orden", models.DateTimeField(auto_now_add=True)),
                ("fecha_hora_actualizacion_orden", models.DateTimeField(auto_now=True)),
                (
                    "cuota",
                    models.ForeignKey(
                        db_column="id_cuota",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="ordenes",
                        to="pagos.cuotasuscripcion",
                    ),
                ),
            ],
            options={
                "verbose_name": "orden de pago en Mercado Pago",
                "verbose_name_plural": "órdenes de pago en Mercado Pago",
                "db_table": "ordenes_pago_mercado_pago",
                "ordering": ["fecha_hora_creacion_orden"],
            },
        ),
        migrations.CreateModel(
            name="VideoProducido",
            fields=[
                (
                    "id_video_producido",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "fecha_mes_video",
                    models.DateField(
                        help_text="Primer día del mes. Ej.: 2027-01-01",
                        verbose_name="mes que cubre",
                    ),
                ),
                (
                    "titulo_video_producido",
                    models.CharField(max_length=150, verbose_name="título"),
                ),
                (
                    "enlace_video_producido",
                    models.CharField(
                        blank=True, max_length=255, verbose_name="dónde se publicó"
                    ),
                ),
                (
                    "redes_publicacion_video",
                    models.CharField(
                        blank=True,
                        help_text="Ej.: Instagram, Facebook, YouTube, TikTok",
                        max_length=150,
                        verbose_name="redes",
                    ),
                ),
                (
                    "fecha_hora_publicacion_video",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="publicado"
                    ),
                ),
                (
                    "fecha_hora_registro_video",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="registrado"
                    ),
                ),
                (
                    "administradora",
                    models.ForeignKey(
                        db_column="id_administradora",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "emprendedor",
                    models.ForeignKey(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="videos_producidos",
                        to="cuentas.emprendedor",
                    ),
                ),
            ],
            options={
                "verbose_name": "video producido por BioTour",
                "verbose_name_plural": "videos producidos por BioTour",
                "db_table": "videos_producidos_por_biotour",
                "ordering": ["-fecha_mes_video"],
            },
        ),
        migrations.AddIndex(
            model_name="cuotasuscripcion",
            index=models.Index(
                fields=["emprendedor", "fecha_hora_pago_cuota"],
                name="cuota_emprendedor_pago_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="videoproducido",
            index=models.Index(
                fields=["emprendedor", "fecha_mes_video"],
                name="video_emprendedor_mes_idx",
            ),
        ),
    ]
