import datetime
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("catalogos", "0001_initial"),
        ("cuentas", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="LugarTuristico",
            fields=[
                ("id_lugar", models.AutoField(primary_key=True, serialize=False)),
                ("nombre_lugar", models.CharField(max_length=150)),
                ("descripcion_lugar", models.TextField(blank=True, null=True)),
                (
                    "sector_lugar",
                    models.CharField(blank=True, max_length=100, null=True),
                ),
                (
                    "direccion_lugar",
                    models.CharField(
                        blank=True,
                        help_text="Visible solo con sesión iniciada",
                        max_length=255,
                        null=True,
                    ),
                ),
                (
                    "telefono_lugar",
                    models.CharField(
                        blank=True,
                        help_text="Visible solo con sesión iniciada",
                        max_length=20,
                        null=True,
                    ),
                ),
                (
                    "whatsapp_lugar",
                    models.CharField(
                        blank=True,
                        help_text="Visible solo con sesión iniciada",
                        max_length=20,
                        null=True,
                    ),
                ),
                (
                    "latitud_lugar",
                    models.DecimalField(
                        blank=True, decimal_places=6, max_digits=9, null=True
                    ),
                ),
                (
                    "longitud_lugar",
                    models.DecimalField(
                        blank=True, decimal_places=6, max_digits=9, null=True
                    ),
                ),
                ("reservas_habilitadas", models.BooleanField(default=False)),
                (
                    "banco_cuenta",
                    models.CharField(blank=True, max_length=80, null=True),
                ),
                (
                    "tipo_cuenta_bancaria",
                    models.CharField(blank=True, max_length=40, null=True),
                ),
                (
                    "numero_cuenta_bancaria",
                    models.CharField(blank=True, max_length=40, null=True),
                ),
                (
                    "titular_cuenta_bancaria",
                    models.CharField(blank=True, max_length=100, null=True),
                ),
                (
                    "rut_titular_cuenta",
                    models.CharField(blank=True, max_length=12, null=True),
                ),
                (
                    "estado_lugar",
                    models.CharField(
                        choices=[
                            ("borrador", "Borrador"),
                            ("publicado", "Publicado"),
                            ("pausado_por_pyme", "Pausado por la pyme"),
                            ("bajado_por_penalizacion", "Bajado por penalización"),
                            (
                                "suspendido_por_calificacion",
                                "Suspendido por calificación",
                            ),
                            (
                                "suspendido_por_falta_de_pago",
                                "Suspendido por falta de pago",
                            ),
                        ],
                        default="borrador",
                        max_length=40,
                    ),
                ),
                ("verificado_en_visita", models.BooleanField(default=False)),
                (
                    "id_lugar_en_google_maps",
                    models.CharField(blank=True, max_length=120, null=True),
                ),
                (
                    "calificacion_google",
                    models.DecimalField(
                        blank=True, decimal_places=1, max_digits=2, null=True
                    ),
                ),
                ("total_resenas_google", models.IntegerField(blank=True, null=True)),
                (
                    "fecha_hora_sincronizacion_google",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "fecha_hora_creacion_ficha",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "fecha_hora_primera_publicacion",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "comuna",
                    models.ForeignKey(
                        db_column="id_comuna",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="lugares",
                        to="catalogos.comuna",
                    ),
                ),
                (
                    "emprendedor",
                    models.ForeignKey(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="lugares",
                        to="cuentas.emprendedor",
                    ),
                ),
                (
                    "politica_cancelacion",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_politica_cancelacion",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="lugares",
                        to="catalogos.politicacancelacion",
                    ),
                ),
            ],
            options={
                "verbose_name": "lugar turístico",
                "verbose_name_plural": "lugares turísticos",
                "db_table": "lugares_turisticos",
            },
        ),
        migrations.CreateModel(
            name="LugarFavorito",
            fields=[
                (
                    "id_lugar_favorito",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "fecha_hora_guardado",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "viajero",
                    models.ForeignKey(
                        db_column="id_viajero",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="favoritos",
                        to="cuentas.viajero",
                    ),
                ),
                (
                    "lugar",
                    models.ForeignKey(
                        db_column="id_lugar",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="favoritos",
                        to="fichas.lugarturistico",
                    ),
                ),
            ],
            options={
                "verbose_name": "lugar favorito",
                "verbose_name_plural": "lugares favoritos",
                "db_table": "lugares_favoritos",
            },
        ),
        migrations.CreateModel(
            name="CategoriaDelLugar",
            fields=[
                (
                    "id_categoria_del_lugar",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "categoria",
                    models.ForeignKey(
                        db_column="id_categoria",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="lugares_en_categoria",
                        to="catalogos.categoria",
                    ),
                ),
                (
                    "lugar",
                    models.ForeignKey(
                        db_column="id_lugar",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="categorias_del_lugar",
                        to="fichas.lugarturistico",
                    ),
                ),
            ],
            options={
                "verbose_name": "categoría del lugar",
                "verbose_name_plural": "categorías del lugar",
                "db_table": "categorias_del_lugar",
            },
        ),
        migrations.CreateModel(
            name="ResenaGoogle",
            fields=[
                (
                    "id_resena_google",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("id_resena_en_google", models.CharField(max_length=120)),
                ("autor_resena_google", models.CharField(max_length=120)),
                ("estrellas_google", models.IntegerField()),
                ("texto_resena_google", models.TextField(blank=True, null=True)),
                (
                    "fecha_hora_publicacion_google",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "fecha_hora_sincronizacion_resena",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "lugar",
                    models.ForeignKey(
                        db_column="id_lugar",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="resenas_google",
                        to="fichas.lugarturistico",
                    ),
                ),
            ],
            options={
                "verbose_name": "reseña de Google",
                "verbose_name_plural": "reseñas de Google",
                "db_table": "resenas_google",
            },
        ),
        migrations.CreateModel(
            name="ServicioComplementario",
            fields=[
                (
                    "id_servicio_complementario",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("nombre_servicio_complementario", models.CharField(max_length=100)),
                (
                    "descripcion_servicio_complementario",
                    models.TextField(blank=True, null=True),
                ),
                ("es_adicional_pagado", models.BooleanField(default=False)),
                ("precio_servicio_pesos", models.IntegerField(default=0)),
                (
                    "tipo_cobro_servicio",
                    models.CharField(
                        choices=[
                            ("incluido", "Incluido"),
                            ("por_reserva", "Por reserva"),
                            ("por_persona", "Por persona"),
                            ("por_noche", "Por noche"),
                        ],
                        default="incluido",
                        max_length=20,
                    ),
                ),
                (
                    "fecha_inicio_disponibilidad",
                    models.DateField(
                        blank=True, help_text="Vacío = permanente", null=True
                    ),
                ),
                (
                    "fecha_fin_disponibilidad",
                    models.DateField(
                        blank=True, help_text="Vacío = permanente", null=True
                    ),
                ),
                ("servicio_complementario_activo", models.BooleanField(default=True)),
                (
                    "comodidad",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_comodidad",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.comodidad",
                    ),
                ),
                (
                    "lugar",
                    models.ForeignKey(
                        db_column="id_lugar",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="servicios_complementarios",
                        to="fichas.lugarturistico",
                    ),
                ),
            ],
            options={
                "verbose_name": "servicio complementario",
                "verbose_name_plural": "servicios complementarios",
                "db_table": "servicios_complementarios",
            },
        ),
        migrations.CreateModel(
            name="ServicioRecreativo",
            fields=[
                (
                    "id_servicio_recreativo",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("nombre_servicio_recreativo", models.CharField(max_length=100)),
                (
                    "descripcion_servicio_recreativo",
                    models.TextField(blank=True, null=True),
                ),
                ("requisitos_participacion", models.TextField(blank=True, null=True)),
                ("condiciones_seguridad", models.TextField(blank=True, null=True)),
                (
                    "tipo_ocupacion",
                    models.CharField(
                        choices=[
                            ("ocupacion_completa", "Espacio completo"),
                            ("por_cupos", "Por cupos"),
                        ],
                        default="por_cupos",
                        max_length=20,
                    ),
                ),
                ("capacidad_personas", models.IntegerField()),
                ("duracion_minutos", models.IntegerField()),
                (
                    "hora_inicio_operacion",
                    models.TimeField(default=datetime.time(9, 0)),
                ),
                ("hora_fin_operacion", models.TimeField(default=datetime.time(18, 0))),
                (
                    "precio_base_pesos",
                    models.IntegerField(
                        help_text="Por persona si es por cupos; por grupo si es completa"
                    ),
                ),
                (
                    "id_calendario_google",
                    models.CharField(blank=True, max_length=255, null=True),
                ),
                ("servicio_recreativo_activo", models.BooleanField(default=True)),
                (
                    "lugar",
                    models.ForeignKey(
                        db_column="id_lugar",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="actividades",
                        to="fichas.lugarturistico",
                    ),
                ),
                (
                    "tipo_servicio",
                    models.ForeignKey(
                        db_column="id_tipo_servicio",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.tiposervicio",
                    ),
                ),
            ],
            options={
                "verbose_name": "actividad (servicio recreativo)",
                "verbose_name_plural": "actividades (servicios recreativos)",
                "db_table": "servicios_recreativos",
            },
        ),
        migrations.CreateModel(
            name="UnidadReservable",
            fields=[
                (
                    "id_unidad_reservable",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("nombre_unidad", models.CharField(max_length=100)),
                ("descripcion_unidad", models.TextField(blank=True, null=True)),
                (
                    "tipo_ocupacion",
                    models.CharField(
                        choices=[
                            ("ocupacion_completa", "Espacio completo"),
                            ("por_cupos", "Por cupos"),
                        ],
                        default="ocupacion_completa",
                        max_length=20,
                    ),
                ),
                ("capacidad_personas", models.IntegerField()),
                (
                    "precio_base_pesos",
                    models.IntegerField(
                        help_text="Por noche, o por jornada en espacios"
                    ),
                ),
                ("hora_ingreso", models.TimeField(default=datetime.time(15, 0))),
                ("hora_salida", models.TimeField(default=datetime.time(11, 0))),
                (
                    "id_calendario_google",
                    models.CharField(blank=True, max_length=255, null=True),
                ),
                ("unidad_activa", models.BooleanField(default=True)),
                (
                    "lugar",
                    models.ForeignKey(
                        db_column="id_lugar",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="unidades",
                        to="fichas.lugarturistico",
                    ),
                ),
                (
                    "tipo_servicio",
                    models.ForeignKey(
                        db_column="id_tipo_servicio",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.tiposervicio",
                    ),
                ),
            ],
            options={
                "verbose_name": "unidad reservable",
                "verbose_name_plural": "unidades reservables",
                "db_table": "unidades_reservables",
            },
        ),
        migrations.CreateModel(
            name="ServicioComplementarioCompatible",
            fields=[
                (
                    "id_compatibilidad",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "servicio_complementario",
                    models.ForeignKey(
                        db_column="id_servicio_complementario",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="compatibilidades",
                        to="fichas.serviciocomplementario",
                    ),
                ),
                (
                    "servicio_recreativo",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_servicio_recreativo",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="servicios_compatibles",
                        to="fichas.serviciorecreativo",
                    ),
                ),
                (
                    "unidad_reservable",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_unidad_reservable",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="servicios_compatibles",
                        to="fichas.unidadreservable",
                    ),
                ),
            ],
            options={
                "verbose_name": "compatibilidad de servicio",
                "verbose_name_plural": "compatibilidades de servicios",
                "db_table": "servicios_complementarios_compatibles",
            },
        ),
        migrations.CreateModel(
            name="FotoDelLugar",
            fields=[
                ("id_foto", models.AutoField(primary_key=True, serialize=False)),
                (
                    "archivo_foto",
                    models.ImageField(max_length=255, upload_to="fotos/%Y/%m/"),
                ),
                (
                    "orden_en_galeria",
                    models.IntegerField(default=0, help_text="0 = foto principal"),
                ),
                (
                    "lugar",
                    models.ForeignKey(
                        db_column="id_lugar",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="fotos",
                        to="fichas.lugarturistico",
                    ),
                ),
                (
                    "servicio_recreativo",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_servicio_recreativo",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="fotos",
                        to="fichas.serviciorecreativo",
                    ),
                ),
                (
                    "unidad_reservable",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_unidad_reservable",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="fotos",
                        to="fichas.unidadreservable",
                    ),
                ),
            ],
            options={
                "verbose_name": "foto",
                "verbose_name_plural": "fotos",
                "db_table": "fotos_del_lugar",
                "ordering": ["orden_en_galeria", "id_foto"],
            },
        ),
        migrations.CreateModel(
            name="FechaBloqueada",
            fields=[
                ("id_bloqueo", models.AutoField(primary_key=True, serialize=False)),
                ("fecha_inicio_bloqueo", models.DateField()),
                ("fecha_fin_bloqueo", models.DateField()),
                (
                    "motivo_bloqueo",
                    models.CharField(blank=True, max_length=150, null=True),
                ),
                (
                    "id_evento_google_calendar",
                    models.CharField(blank=True, max_length=255, null=True),
                ),
                (
                    "fecha_hora_registro_bloqueo",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "servicio_recreativo",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_servicio_recreativo",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="bloqueos",
                        to="fichas.serviciorecreativo",
                    ),
                ),
                (
                    "unidad_reservable",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_unidad_reservable",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="bloqueos",
                        to="fichas.unidadreservable",
                    ),
                ),
            ],
            options={
                "verbose_name": "fecha bloqueada",
                "verbose_name_plural": "fechas bloqueadas",
                "db_table": "fechas_bloqueadas",
            },
        ),
        migrations.CreateModel(
            name="VideoDelLugar",
            fields=[
                ("id_video", models.AutoField(primary_key=True, serialize=False)),
                ("enlace_video", models.URLField(max_length=255)),
                (
                    "plataforma_video",
                    models.CharField(
                        blank=True,
                        help_text="TikTok o Instagram",
                        max_length=40,
                        null=True,
                    ),
                ),
                (
                    "lugar",
                    models.ForeignKey(
                        db_column="id_lugar",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="videos",
                        to="fichas.lugarturistico",
                    ),
                ),
                (
                    "servicio_recreativo",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_servicio_recreativo",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="videos",
                        to="fichas.serviciorecreativo",
                    ),
                ),
                (
                    "unidad_reservable",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_unidad_reservable",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="videos",
                        to="fichas.unidadreservable",
                    ),
                ),
            ],
            options={
                "verbose_name": "video",
                "verbose_name_plural": "videos",
                "db_table": "videos_del_lugar",
            },
        ),
        migrations.AddIndex(
            model_name="lugarturistico",
            index=models.Index(
                fields=["estado_lugar", "comuna"], name="lugares_estado_comuna_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="lugarturistico",
            index=models.Index(
                fields=["estado_lugar", "reservas_habilitadas"],
                name="lugares_estado_reservas_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="lugarturistico",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("reservas_habilitadas", False),
                    ("politica_cancelacion__isnull", False),
                    _connector="OR",
                ),
                name="lugar_con_reservas_tiene_politica",
            ),
        ),
        migrations.AddConstraint(
            model_name="lugarfavorito",
            constraint=models.UniqueConstraint(
                fields=("viajero", "lugar"), name="favorito_unico"
            ),
        ),
        migrations.AddConstraint(
            model_name="categoriadellugar",
            constraint=models.UniqueConstraint(
                fields=("lugar", "categoria"), name="categoria_unica_por_lugar"
            ),
        ),
        migrations.AddConstraint(
            model_name="resenagoogle",
            constraint=models.UniqueConstraint(
                fields=("lugar", "id_resena_en_google"), name="resena_google_unica"
            ),
        ),
        migrations.AddConstraint(
            model_name="resenagoogle",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("estrellas_google__gte", 1), ("estrellas_google__lte", 5)
                ),
                name="resena_google_estrellas_1_a_5",
            ),
        ),
        migrations.AddIndex(
            model_name="serviciocomplementario",
            index=models.Index(
                fields=["lugar", "servicio_complementario_activo"],
                name="servcomp_lugar_activo_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="serviciocomplementario",
            index=models.Index(
                fields=[
                    "lugar",
                    "fecha_inicio_disponibilidad",
                    "fecha_fin_disponibilidad",
                ],
                name="servcomp_lugar_fechas_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciocomplementario",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("es_adicional_pagado", False),
                        ("precio_servicio_pesos", 0),
                        ("tipo_cobro_servicio", "incluido"),
                    ),
                    models.Q(
                        ("es_adicional_pagado", True),
                        ("precio_servicio_pesos__gt", 0),
                        models.Q(("tipo_cobro_servicio", "incluido"), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="servcomp_incluido_o_pagado",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciocomplementario",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("fecha_inicio_disponibilidad__isnull", True),
                    ("fecha_fin_disponibilidad__isnull", True),
                    (
                        "fecha_fin_disponibilidad__gte",
                        models.F("fecha_inicio_disponibilidad"),
                    ),
                    _connector="OR",
                ),
                name="servcomp_fechas_validas",
            ),
        ),
        migrations.AddIndex(
            model_name="serviciorecreativo",
            index=models.Index(
                fields=["lugar", "servicio_recreativo_activo"],
                name="actividades_lugar_activa_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciorecreativo",
            constraint=models.CheckConstraint(
                condition=models.Q(("capacidad_personas__gte", 1)),
                name="actividad_capacidad_minima_1",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciorecreativo",
            constraint=models.CheckConstraint(
                condition=models.Q(("precio_base_pesos__gt", 0)),
                name="actividad_precio_mayor_que_cero",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciorecreativo",
            constraint=models.CheckConstraint(
                condition=models.Q(("duracion_minutos__gt", 0)),
                name="actividad_duracion_mayor_que_cero",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciorecreativo",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("hora_fin_operacion__gt", models.F("hora_inicio_operacion"))
                ),
                name="actividad_horario_valido",
            ),
        ),
        migrations.AddConstraint(
            model_name="unidadreservable",
            constraint=models.CheckConstraint(
                condition=models.Q(("capacidad_personas__gte", 1)),
                name="unidad_capacidad_minima_1",
            ),
        ),
        migrations.AddConstraint(
            model_name="unidadreservable",
            constraint=models.CheckConstraint(
                condition=models.Q(("precio_base_pesos__gt", 0)),
                name="unidad_precio_mayor_que_cero",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciocomplementariocompatible",
            constraint=models.UniqueConstraint(
                fields=("servicio_complementario", "unidad_reservable"),
                name="compatible_unico_con_unidad",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciocomplementariocompatible",
            constraint=models.UniqueConstraint(
                fields=("servicio_complementario", "servicio_recreativo"),
                name="compatible_unico_con_actividad",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviciocomplementariocompatible",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("servicio_recreativo__isnull", True),
                        ("unidad_reservable__isnull", False),
                    ),
                    models.Q(
                        ("servicio_recreativo__isnull", False),
                        ("unidad_reservable__isnull", True),
                    ),
                    _connector="OR",
                ),
                name="compatible_exactamente_una_modalidad",
            ),
        ),
        migrations.AddIndex(
            model_name="fotodellugar",
            index=models.Index(
                fields=["lugar", "unidad_reservable", "orden_en_galeria"],
                name="fotos_lugar_unidad_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="fotodellugar",
            index=models.Index(
                fields=["lugar", "servicio_recreativo", "orden_en_galeria"],
                name="fotos_lugar_actividad_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="fotodellugar",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("unidad_reservable__isnull", True),
                    ("servicio_recreativo__isnull", True),
                    _connector="OR",
                ),
                name="foto_como_maximo_una_modalidad",
            ),
        ),
        migrations.AddIndex(
            model_name="fechabloqueada",
            index=models.Index(
                fields=[
                    "unidad_reservable",
                    "fecha_inicio_bloqueo",
                    "fecha_fin_bloqueo",
                ],
                name="bloqueos_unidad_fechas_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="fechabloqueada",
            index=models.Index(
                fields=[
                    "servicio_recreativo",
                    "fecha_inicio_bloqueo",
                    "fecha_fin_bloqueo",
                ],
                name="bloqueos_actividad_fechas_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="fechabloqueada",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("servicio_recreativo__isnull", True),
                        ("unidad_reservable__isnull", False),
                    ),
                    models.Q(
                        ("servicio_recreativo__isnull", False),
                        ("unidad_reservable__isnull", True),
                    ),
                    _connector="OR",
                ),
                name="bloqueo_exactamente_una_modalidad",
            ),
        ),
        migrations.AddConstraint(
            model_name="fechabloqueada",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("fecha_fin_bloqueo__gte", models.F("fecha_inicio_bloqueo"))
                ),
                name="bloqueo_fechas_validas",
            ),
        ),
        migrations.AddConstraint(
            model_name="videodellugar",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("unidad_reservable__isnull", True),
                    ("servicio_recreativo__isnull", True),
                    _connector="OR",
                ),
                name="video_como_maximo_una_modalidad",
            ),
        ),
    ]
