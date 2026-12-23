import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("catalogos", "0001_initial"),
        ("contenido", "0002_initial"),
        ("cuentas", "0001_initial"),
        ("fichas", "0001_initial"),
        ("gestion", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Reserva",
            fields=[
                ("id_reserva", models.AutoField(primary_key=True, serialize=False)),
                (
                    "codigo_reserva",
                    models.CharField(editable=False, max_length=12, unique=True),
                ),
                (
                    "medio_pago_reserva",
                    models.CharField(
                        choices=[
                            ("mercado_pago", "Mercado Pago"),
                            ("transferencia", "Transferencia"),
                        ],
                        max_length=20,
                    ),
                ),
                (
                    "id_pago_mercado_pago",
                    models.CharField(
                        blank=True, max_length=120, null=True, unique=True
                    ),
                ),
                (
                    "estado_pago_mercado_pago",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("pendiente", "Pendiente"),
                            ("aprobado", "Aprobado"),
                            ("rechazado", "Rechazado"),
                            ("cancelado", "Cancelado"),
                            ("reembolsado", "Reembolsado"),
                        ],
                        max_length=20,
                        null=True,
                    ),
                ),
                (
                    "fecha_hora_pago_mercado_pago",
                    models.DateTimeField(blank=True, null=True),
                ),
                ("fecha_llegada", models.DateField(blank=True, null=True)),
                ("fecha_salida", models.DateField(blank=True, null=True)),
                ("hora_ingreso_reserva", models.TimeField(blank=True, null=True)),
                ("hora_salida_reserva", models.TimeField(blank=True, null=True)),
                ("fecha_actividad", models.DateField(blank=True, null=True)),
                ("hora_inicio_actividad", models.TimeField(blank=True, null=True)),
                ("hora_fin_actividad", models.TimeField(blank=True, null=True)),
                ("cantidad_adultos", models.IntegerField()),
                ("cantidad_ninos", models.IntegerField(default=0)),
                ("precio_total_pesos", models.IntegerField()),
                ("descuento_aplicado_pesos", models.IntegerField(default=0)),
                (
                    "estado_reserva",
                    models.CharField(
                        choices=[
                            ("esperando_pago", "Esperando pago"),
                            ("pendiente_confirmacion", "Pendiente de confirmación"),
                            ("aceptada", "Aceptada"),
                            ("cancelada", "Cancelada"),
                            ("no_se_presento", "No se presentó"),
                        ],
                        default="esperando_pago",
                        max_length=30,
                    ),
                ),
                (
                    "archivo_comprobante_transferencia",
                    models.FileField(
                        blank=True,
                        max_length=255,
                        null=True,
                        upload_to="comprobantes/%Y/%m/",
                    ),
                ),
                (
                    "plazo_subir_comprobante",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "cancelada_por",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("viajero", "Viajero"),
                            ("emprendedor", "Emprendedor"),
                        ],
                        max_length=20,
                        null=True,
                    ),
                ),
                ("motivo_cancelacion", models.TextField(blank=True, null=True)),
                (
                    "fecha_hora_solicitud_cancelacion",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "fecha_hora_respuesta_cancelacion",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "porcentaje_devolucion_aplicado",
                    models.IntegerField(blank=True, null=True),
                ),
                ("monto_devolucion_pesos", models.IntegerField(blank=True, null=True)),
                ("fecha_hora_devolucion", models.DateTimeField(blank=True, null=True)),
                (
                    "archivo_comprobante_devolucion",
                    models.FileField(
                        blank=True,
                        max_length=255,
                        null=True,
                        upload_to="devoluciones/%Y/%m/",
                    ),
                ),
                (
                    "id_evento_google_calendar",
                    models.CharField(blank=True, max_length=255, null=True),
                ),
                (
                    "estado_aviso_evaluacion",
                    models.CharField(
                        choices=[
                            ("pendiente", "Pendiente"),
                            ("recordar_luego", "Recordar luego"),
                            ("descartado", "Descartado"),
                            ("respondido", "Respondido"),
                        ],
                        default="pendiente",
                        max_length=20,
                    ),
                ),
                ("fecha_limite_evaluacion", models.DateField(blank=True, null=True)),
                (
                    "fecha_hora_interaccion_aviso",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "fecha_hora_solicitud_reserva",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "fecha_hora_subida_comprobante",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "fecha_hora_respuesta_pyme",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "campana_descuento",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_campana_descuento",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reservas",
                        to="contenido.campanadescuento",
                    ),
                ),
                (
                    "cupon",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_cupon",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reservas",
                        to="gestion.cupon",
                    ),
                ),
                (
                    "lugar",
                    models.ForeignKey(
                        db_column="id_lugar",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reservas",
                        to="fichas.lugarturistico",
                    ),
                ),
                (
                    "politica_cancelacion_al_reservar",
                    models.ForeignKey(
                        db_column="id_politica_cancelacion_al_reservar",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.politicacancelacion",
                    ),
                ),
                (
                    "servicio_recreativo",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_servicio_recreativo",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reservas",
                        to="fichas.serviciorecreativo",
                    ),
                ),
                (
                    "unidad_reservable",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_unidad_reservable",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reservas",
                        to="fichas.unidadreservable",
                    ),
                ),
                (
                    "usuario_que_respondio",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_usuario_que_respondio",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "viajero",
                    models.ForeignKey(
                        db_column="id_viajero",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reservas",
                        to="cuentas.viajero",
                    ),
                ),
            ],
            options={
                "verbose_name": "reserva",
                "verbose_name_plural": "reservas",
                "db_table": "reservas",
                "ordering": ["-fecha_hora_solicitud_reserva"],
            },
        ),
        migrations.CreateModel(
            name="Evaluacion",
            fields=[
                ("id_evaluacion", models.AutoField(primary_key=True, serialize=False)),
                (
                    "tipo_evaluacion",
                    models.CharField(
                        choices=[
                            ("viajero_a_lugar", "Viajero al lugar"),
                            ("emprendedor_a_viajero", "Emprendedor al viajero"),
                        ],
                        default="viajero_a_lugar",
                        max_length=30,
                    ),
                ),
                ("estrellas_generales", models.IntegerField()),
                ("texto_evaluacion", models.TextField(blank=True, null=True)),
                (
                    "fecha_hora_evaluacion",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "estado_evaluacion",
                    models.CharField(
                        choices=[
                            ("por_revisar", "Por revisar"),
                            ("publicada", "Publicada"),
                            ("no_publicada", "No publicada"),
                            ("retirada_tras_reporte", "Retirada tras reporte"),
                        ],
                        default="por_revisar",
                        max_length=30,
                    ),
                ),
                ("motivo_no_publicacion", models.TextField(blank=True, null=True)),
                ("motivo_reporte_evaluacion", models.TextField(blank=True, null=True)),
                (
                    "fecha_hora_reporte_evaluacion",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "fecha_hora_revision_evaluacion",
                    models.DateTimeField(blank=True, null=True),
                ),
                ("respuesta_emprendedor", models.TextField(blank=True, null=True)),
                (
                    "estado_respuesta_emprendedor",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("por_revisar", "Por revisar"),
                            ("publicada", "Publicada"),
                            ("no_publicada", "No publicada"),
                        ],
                        max_length=20,
                        null=True,
                    ),
                ),
                (
                    "motivo_no_publicacion_respuesta",
                    models.TextField(blank=True, null=True),
                ),
                (
                    "fecha_hora_respuesta_emprendedor",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "fecha_hora_revision_respuesta",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "administradora_revision_evaluacion",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_administradora_revision_evaluacion",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "administradora_revision_respuesta",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_administradora_revision_respuesta",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "usuario_autor",
                    models.ForeignKey(
                        db_column="id_usuario_autor",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="evaluaciones_escritas",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "reserva",
                    models.ForeignKey(
                        db_column="id_reserva",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="evaluaciones",
                        to="reservas.reserva",
                    ),
                ),
            ],
            options={
                "verbose_name": "evaluación",
                "verbose_name_plural": "evaluaciones",
                "db_table": "evaluaciones",
                "ordering": ["-fecha_hora_evaluacion"],
            },
        ),
        migrations.CreateModel(
            name="ServicioComplementarioDeLaReserva",
            fields=[
                (
                    "id_servicio_de_la_reserva",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("cantidad_contratada", models.IntegerField(default=1)),
                ("precio_unitario_pesos", models.IntegerField()),
                ("subtotal_pesos", models.IntegerField()),
                (
                    "reserva",
                    models.ForeignKey(
                        db_column="id_reserva",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="adicionales",
                        to="reservas.reserva",
                    ),
                ),
                (
                    "servicio_complementario",
                    models.ForeignKey(
                        db_column="id_servicio_complementario",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="fichas.serviciocomplementario",
                    ),
                ),
            ],
            options={
                "verbose_name": "adicional de la reserva",
                "verbose_name_plural": "adicionales de la reserva",
                "db_table": "servicios_complementarios_de_la_reserva",
            },
        ),
        migrations.CreateModel(
            name="CalificacionPorCriterio",
            fields=[
                (
                    "id_calificacion_por_criterio",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("estrellas_criterio", models.IntegerField()),
                (
                    "criterio_evaluacion",
                    models.ForeignKey(
                        db_column="id_criterio_evaluacion",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.criterioevaluacion",
                    ),
                ),
                (
                    "evaluacion",
                    models.ForeignKey(
                        db_column="id_evaluacion",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="calificaciones",
                        to="reservas.evaluacion",
                    ),
                ),
            ],
            options={
                "verbose_name": "calificación por criterio",
                "verbose_name_plural": "calificaciones por criterio",
                "db_table": "calificaciones_por_criterio",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("evaluacion", "criterio_evaluacion"),
                        name="criterio_unico_por_evaluacion",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("estrellas_criterio__gte", 1),
                            ("estrellas_criterio__lte", 5),
                        ),
                        name="criterio_estrellas_1_a_5",
                    ),
                ],
            },
        ),
        migrations.AddIndex(
            model_name="reserva",
            index=models.Index(
                fields=[
                    "unidad_reservable",
                    "fecha_llegada",
                    "fecha_salida",
                    "estado_reserva",
                ],
                name="reservas_unidad_fechas_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="reserva",
            index=models.Index(
                fields=[
                    "servicio_recreativo",
                    "fecha_actividad",
                    "hora_inicio_actividad",
                    "estado_reserva",
                ],
                name="reservas_actividad_fecha_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="reserva",
            index=models.Index(
                fields=[
                    "viajero",
                    "estado_aviso_evaluacion",
                    "fecha_limite_evaluacion",
                ],
                name="reservas_aviso_eval_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="reserva",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("fecha_actividad__isnull", True),
                        ("fecha_llegada__isnull", False),
                        ("fecha_salida__gte", models.F("fecha_llegada")),
                        ("fecha_salida__isnull", False),
                        ("hora_fin_actividad__isnull", True),
                        ("hora_ingreso_reserva__isnull", False),
                        ("hora_inicio_actividad__isnull", True),
                        ("hora_salida_reserva__isnull", False),
                        ("servicio_recreativo__isnull", True),
                        ("unidad_reservable__isnull", False),
                    ),
                    models.Q(
                        ("fecha_actividad__isnull", False),
                        ("fecha_llegada__isnull", True),
                        ("fecha_salida__isnull", True),
                        ("hora_fin_actividad__isnull", False),
                        ("hora_ingreso_reserva__isnull", True),
                        ("hora_inicio_actividad__isnull", False),
                        ("hora_salida_reserva__isnull", True),
                        ("servicio_recreativo__isnull", False),
                        ("unidad_reservable__isnull", True),
                    ),
                    _connector="OR",
                ),
                name="reserva_de_unidad_o_de_actividad",
            ),
        ),
        migrations.AddConstraint(
            model_name="reserva",
            constraint=models.CheckConstraint(
                condition=models.Q(("cantidad_adultos__gte", 1)),
                name="reserva_al_menos_un_adulto",
            ),
        ),
        migrations.AddConstraint(
            model_name="reserva",
            constraint=models.CheckConstraint(
                condition=models.Q(("cantidad_ninos__gte", 0)),
                name="reserva_ninos_no_negativos",
            ),
        ),
        migrations.AddConstraint(
            model_name="reserva",
            constraint=models.CheckConstraint(
                condition=models.Q(("precio_total_pesos__gte", 0)),
                name="reserva_total_no_negativo",
            ),
        ),
        migrations.AddConstraint(
            model_name="reserva",
            constraint=models.CheckConstraint(
                condition=models.Q(("descuento_aplicado_pesos__gte", 0)),
                name="reserva_descuento_no_negativo",
            ),
        ),
        migrations.AddConstraint(
            model_name="reserva",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("porcentaje_devolucion_aplicado__isnull", True),
                    models.Q(
                        ("porcentaje_devolucion_aplicado__gte", 0),
                        ("porcentaje_devolucion_aplicado__lte", 100),
                    ),
                    _connector="OR",
                ),
                name="reserva_porcentaje_devolucion_valido",
            ),
        ),
        migrations.AddIndex(
            model_name="evaluacion",
            index=models.Index(
                fields=["estado_evaluacion"], name="evaluaciones_estado_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="evaluacion",
            index=models.Index(
                fields=["estado_respuesta_emprendedor"],
                name="evaluaciones_estado_resp_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="evaluacion",
            constraint=models.UniqueConstraint(
                fields=("reserva", "tipo_evaluacion"),
                name="una_evaluacion_por_tipo_y_reserva",
            ),
        ),
        migrations.AddConstraint(
            model_name="evaluacion",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("estrellas_generales__gte", 1), ("estrellas_generales__lte", 5)
                ),
                name="evaluacion_estrellas_1_a_5",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciocomplementariodelareserva",
            constraint=models.UniqueConstraint(
                fields=("reserva", "servicio_complementario"),
                name="adicional_unico_por_reserva",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciocomplementariodelareserva",
            constraint=models.CheckConstraint(
                condition=models.Q(("cantidad_contratada__gte", 1)),
                name="adicional_cantidad_minima_1",
            ),
        ),
    ]
