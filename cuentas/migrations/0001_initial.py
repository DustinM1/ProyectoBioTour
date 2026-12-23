import cuentas.models
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("catalogos", "0001_initial"),
        ("contenido", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Usuario",
            fields=[
                ("id_usuario", models.AutoField(primary_key=True, serialize=False)),
                (
                    "correo_usuario",
                    models.EmailField(
                        max_length=150, unique=True, verbose_name="correo"
                    ),
                ),
                (
                    "password",
                    models.CharField(
                        blank=True,
                        db_column="contrasena_cifrada",
                        max_length=255,
                        verbose_name="contraseña cifrada",
                    ),
                ),
                (
                    "last_login",
                    models.DateTimeField(
                        blank=True,
                        db_column="fecha_hora_ultimo_ingreso",
                        null=True,
                        verbose_name="último ingreso",
                    ),
                ),
                (
                    "rol_usuario",
                    models.CharField(
                        choices=[
                            ("viajero", "Viajero"),
                            ("emprendedor", "Emprendedor"),
                            ("administradora", "Administradora"),
                        ],
                        max_length=20,
                        verbose_name="rol",
                    ),
                ),
                (
                    "estado_cuenta",
                    models.CharField(
                        choices=[
                            ("activa", "Activa"),
                            ("suspendida", "Suspendida"),
                            ("cerrada_por_usuario", "Cerrada por el usuario"),
                        ],
                        default="activa",
                        max_length=20,
                        verbose_name="estado de la cuenta",
                    ),
                ),
                (
                    "correo_verificado",
                    models.BooleanField(
                        default=False, verbose_name="correo verificado"
                    ),
                ),
                (
                    "fecha_hora_verificacion_correo",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="verificación del correo"
                    ),
                ),
                (
                    "fecha_hora_registro_cuenta",
                    models.DateTimeField(
                        default=django.utils.timezone.now,
                        verbose_name="registro de la cuenta",
                    ),
                ),
            ],
            options={
                "verbose_name": "usuario",
                "verbose_name_plural": "usuarios",
                "db_table": "usuarios",
            },
            managers=[
                ("objects", cuentas.models.GestorUsuarios()),
            ],
        ),
        migrations.CreateModel(
            name="Emprendedor",
            fields=[
                ("id_emprendedor", models.AutoField(primary_key=True, serialize=False)),
                (
                    "nombre_emprendimiento",
                    models.CharField(
                        max_length=150, verbose_name="nombre del emprendimiento"
                    ),
                ),
                (
                    "otro_tipo_servicio",
                    models.CharField(
                        blank=True, max_length=100, verbose_name="otro tipo de servicio"
                    ),
                ),
                (
                    "descripcion_emprendimiento",
                    models.TextField(blank=True, verbose_name="descripción"),
                ),
                (
                    "nombre_contacto",
                    models.CharField(max_length=100, verbose_name="nombre"),
                ),
                (
                    "apellido_paterno_contacto",
                    models.CharField(max_length=100, verbose_name="apellido paterno"),
                ),
                (
                    "apellido_materno_contacto",
                    models.CharField(max_length=100, verbose_name="apellido materno"),
                ),
                (
                    "correo_postulacion",
                    models.EmailField(
                        max_length=150, verbose_name="correo de la postulación"
                    ),
                ),
                (
                    "telefono_contacto",
                    models.CharField(max_length=20, verbose_name="teléfono"),
                ),
                (
                    "situacion_tributaria",
                    models.CharField(
                        choices=[
                            ("empresa", "Empresa"),
                            (
                                "persona_con_inicio_actividades",
                                "Persona con inicio de actividades",
                            ),
                            ("no_formalizado", "No formalizado"),
                        ],
                        max_length=40,
                        verbose_name="situación tributaria",
                    ),
                ),
                (
                    "rut_emprendimiento",
                    models.CharField(blank=True, max_length=12, verbose_name="RUT"),
                ),
                (
                    "razon_social",
                    models.CharField(
                        blank=True,
                        max_length=150,
                        verbose_name="razón social o nombre legal",
                    ),
                ),
                (
                    "representante_legal",
                    models.CharField(
                        blank=True, max_length=150, verbose_name="representante legal"
                    ),
                ),
                (
                    "giro_tributario",
                    models.CharField(
                        blank=True,
                        max_length=200,
                        verbose_name="giro o actividad económica",
                    ),
                ),
                (
                    "categoria_tributaria",
                    models.CharField(
                        choices=[
                            ("pendiente", "Por determinar"),
                            ("primera", "Primera categoría"),
                            ("segunda", "Segunda categoría"),
                            ("ambas", "Primera y segunda categoría"),
                        ],
                        default="pendiente",
                        max_length=20,
                        verbose_name="categoría tributaria",
                    ),
                ),
                (
                    "tratamiento_iva",
                    models.CharField(
                        choices=[
                            ("pendiente", "Por determinar"),
                            ("afecto", "Afecto a IVA"),
                            ("exento", "Exento"),
                            ("no_afecto", "No afecto"),
                        ],
                        default="pendiente",
                        max_length=20,
                        verbose_name="tratamiento de IVA",
                    ),
                ),
                (
                    "estado_permisos",
                    models.CharField(
                        choices=[
                            ("pendiente", "Pendiente"),
                            ("validado", "Validado"),
                            ("no_requerido", "No requerido"),
                        ],
                        default="pendiente",
                        max_length=20,
                        verbose_name="permisos sectoriales",
                    ),
                ),
                (
                    "numero_registro_sernatur",
                    models.CharField(
                        blank=True, max_length=30, verbose_name="registro SERNATUR"
                    ),
                ),
                (
                    "estado_revision_tributaria",
                    models.CharField(
                        choices=[
                            ("pendiente", "Pendiente"),
                            ("aprobada", "Aprobada"),
                            ("rechazada", "Rechazada"),
                            ("no_aplica", "No aplica"),
                        ],
                        default="pendiente",
                        max_length=20,
                        verbose_name="revisión tributaria",
                    ),
                ),
                (
                    "fecha_hora_revision_sii",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="revisión en el SII"
                    ),
                ),
                (
                    "resultado_revision_sii",
                    models.TextField(
                        blank=True, verbose_name="resultado de la revisión en el SII"
                    ),
                ),
                (
                    "publicidad_autorizada",
                    models.BooleanField(
                        default=False,
                        help_text="Pyme no formalizada que puede publicarse solo como publicidad.",
                        verbose_name="publicidad autorizada",
                    ),
                ),
                (
                    "pago_tarjeta_autorizado",
                    models.BooleanField(
                        default=False, verbose_name="pago con tarjeta autorizado"
                    ),
                ),
                (
                    "fecha_hora_aceptacion_aviso_sin_formalizar",
                    models.DateTimeField(
                        blank=True,
                        null=True,
                        verbose_name="aceptó el aviso de pyme no formalizada",
                    ),
                ),
                (
                    "fecha_hora_aceptacion_terminos_postulacion",
                    models.DateTimeField(
                        blank=True,
                        null=True,
                        verbose_name="aceptó los términos al postular",
                    ),
                ),
                (
                    "solicita_cotizacion_plan",
                    models.BooleanField(
                        default=False, verbose_name="pidió cotizar BioTour a tu Medida"
                    ),
                ),
                (
                    "precio_plan_acordado_pesos",
                    models.PositiveIntegerField(
                        blank=True,
                        help_text="Solo BioTour a tu Medida.",
                        null=True,
                        verbose_name="cotización acordada ($)",
                    ),
                ),
                (
                    "fecha_hora_inicio_prueba",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="inicio de la prueba gratis"
                    ),
                ),
                (
                    "dias_prueba_asignados",
                    models.PositiveSmallIntegerField(
                        default=7, verbose_name="días de prueba"
                    ),
                ),
                (
                    "fecha_hora_inicio_ciclo_plan",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="inicio del ciclo"
                    ),
                ),
                (
                    "fecha_hora_fin_ciclo_plan",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="plan pagado hasta"
                    ),
                ),
                (
                    "dia_facturacion",
                    models.PositiveSmallIntegerField(
                        blank=True, null=True, verbose_name="día de facturación"
                    ),
                ),
                (
                    "precio_ciclo_pesos",
                    models.PositiveIntegerField(
                        blank=True, null=True, verbose_name="precio del ciclo ($)"
                    ),
                ),
                (
                    "fecha_hora_aviso_renovacion",
                    models.DateTimeField(
                        blank=True,
                        null=True,
                        verbose_name="aviso de renovación enviado",
                    ),
                ),
                (
                    "renovacion_suscripcion_activa",
                    models.BooleanField(default=True, verbose_name="renovación activa"),
                ),
                (
                    "estado_postulacion",
                    models.CharField(
                        choices=[
                            ("recibida", "Recibida"),
                            ("visita_por_agendar", "Visita por agendar"),
                            ("visita_agendada", "Visita agendada"),
                            ("visita_realizada", "Visita realizada"),
                            ("aprobada", "Aprobada"),
                            ("rechazada", "Rechazada"),
                        ],
                        default="recibida",
                        max_length=20,
                        verbose_name="estado de la postulación",
                    ),
                ),
                (
                    "fecha_hora_visita",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="visita agendada"
                    ),
                ),
                (
                    "recordatorio_visita",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("un_dia_antes", "Un día antes"),
                            ("dos_horas_antes", "Dos horas antes"),
                            ("una_hora_antes", "Una hora antes"),
                            ("sin_recordatorio", "Sin recordatorio"),
                        ],
                        max_length=20,
                        verbose_name="recordatorio",
                    ),
                ),
                (
                    "fecha_visita_realizada",
                    models.DateField(
                        blank=True, null=True, verbose_name="visita realizada"
                    ),
                ),
                (
                    "motivo_rechazo_postulacion",
                    models.TextField(blank=True, verbose_name="motivo del rechazo"),
                ),
                (
                    "fecha_hora_postulacion",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="postulación"
                    ),
                ),
                (
                    "fecha_hora_respuesta_postulacion",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="respuesta"
                    ),
                ),
                (
                    "administradora_postulacion",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_administradora_postulacion",
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="postulaciones_revisadas",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="revisó la postulación",
                    ),
                ),
                (
                    "administradora_revision_sii",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_administradora_revision_sii",
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="revisiones_sii_hechas",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="revisó el SII",
                    ),
                ),
                (
                    "comuna",
                    models.ForeignKey(
                        db_column="id_comuna",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="emprendedores",
                        to="catalogos.comuna",
                    ),
                ),
                (
                    "plan_suscripcion_postulacion",
                    models.ForeignKey(
                        db_column="id_plan_suscripcion_postulacion",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.plansuscripcion",
                        verbose_name="plan elegido al postular",
                    ),
                ),
                (
                    "plan_suscripcion_siguiente",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_plan_suscripcion_siguiente",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.plansuscripcion",
                        verbose_name="descenso programado",
                    ),
                ),
                (
                    "plan_suscripcion_vigente",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_plan_suscripcion_vigente",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="catalogos.plansuscripcion",
                        verbose_name="plan pagado vigente",
                    ),
                ),
                (
                    "usuario",
                    models.OneToOneField(
                        blank=True,
                        db_column="id_usuario",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="emprendedor",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "version_terminos_al_postular",
                    models.ForeignKey(
                        blank=True,
                        db_column="id_version_terminos_al_postular",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="contenido.versionterminos",
                        verbose_name="términos aceptados al postular",
                    ),
                ),
            ],
            options={
                "verbose_name": "emprendedor",
                "verbose_name_plural": "emprendedores",
                "db_table": "emprendedores",
                "ordering": ["-fecha_hora_postulacion"],
            },
        ),
        migrations.CreateModel(
            name="IntegracionGoogleCalendar",
            fields=[
                (
                    "emprendedor",
                    models.OneToOneField(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.PROTECT,
                        primary_key=True,
                        related_name="integracion_google_calendar",
                        serialize=False,
                        to="cuentas.emprendedor",
                    ),
                ),
                ("correo_cuenta_google", models.EmailField(max_length=150)),
                ("token_acceso_cifrado", models.TextField()),
                ("token_renovacion_cifrado", models.TextField()),
                ("fecha_hora_expiracion_token", models.DateTimeField()),
                ("sincronizacion_activa", models.BooleanField(default=True)),
                (
                    "fecha_hora_vinculacion",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "fecha_hora_ultima_sincronizacion",
                    models.DateTimeField(blank=True, null=True),
                ),
            ],
            options={
                "verbose_name": "integración con Google Calendar",
                "verbose_name_plural": "integraciones con Google Calendar",
                "db_table": "integraciones_google_calendar",
            },
        ),
        migrations.CreateModel(
            name="IntegracionMercadoPago",
            fields=[
                (
                    "emprendedor",
                    models.OneToOneField(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.PROTECT,
                        primary_key=True,
                        related_name="integracion_mercado_pago",
                        serialize=False,
                        to="cuentas.emprendedor",
                    ),
                ),
                ("id_cuenta_mercado_pago", models.CharField(max_length=120)),
                ("token_acceso_cifrado", models.TextField()),
                ("token_renovacion_cifrado", models.TextField()),
                ("fecha_hora_expiracion_token", models.DateTimeField()),
                ("conexion_activa", models.BooleanField(default=True)),
                (
                    "fecha_hora_vinculacion",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
            ],
            options={
                "verbose_name": "integración con Mercado Pago",
                "verbose_name_plural": "integraciones con Mercado Pago",
                "db_table": "integraciones_mercado_pago",
            },
        ),
        migrations.CreateModel(
            name="SuspensionCuenta",
            fields=[
                ("id_suspension", models.AutoField(primary_key=True, serialize=False)),
                (
                    "tipo_medida_cuenta",
                    models.CharField(
                        choices=[
                            ("suspension_temporal", "Suspensión temporal"),
                            ("suspension_preventiva", "Suspensión preventiva"),
                            ("desvinculacion_definitiva", "Desvinculación definitiva"),
                        ],
                        max_length=30,
                        verbose_name="medida",
                    ),
                ),
                (
                    "motivo_suspension",
                    models.TextField(
                        help_text="Se le informa a la persona.", verbose_name="motivo"
                    ),
                ),
                (
                    "fecha_hora_inicio_suspension",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="desde"
                    ),
                ),
                (
                    "fecha_hora_fin_suspension",
                    models.DateTimeField(blank=True, null=True, verbose_name="hasta"),
                ),
                (
                    "fecha_hora_registro_suspension",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="registrada"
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
                    "usuario",
                    models.ForeignKey(
                        db_column="id_usuario",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="suspensiones",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="cuenta suspendida",
                    ),
                ),
            ],
            options={
                "verbose_name": "suspensión de cuenta",
                "verbose_name_plural": "suspensiones de cuenta",
                "db_table": "suspensiones_de_cuenta",
                "ordering": ["-fecha_hora_inicio_suspension"],
            },
        ),
        migrations.CreateModel(
            name="Viajero",
            fields=[
                ("id_viajero", models.AutoField(primary_key=True, serialize=False)),
                (
                    "nombre_viajero",
                    models.CharField(max_length=100, verbose_name="nombre"),
                ),
                (
                    "apellido_paterno_viajero",
                    models.CharField(max_length=100, verbose_name="apellido paterno"),
                ),
                (
                    "apellido_materno_viajero",
                    models.CharField(max_length=100, verbose_name="apellido materno"),
                ),
                (
                    "telefono_viajero",
                    models.CharField(
                        blank=True, max_length=20, null=True, verbose_name="teléfono"
                    ),
                ),
                (
                    "usuario",
                    models.OneToOneField(
                        db_column="id_usuario",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="viajero",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "viajero",
                "verbose_name_plural": "viajeros",
                "db_table": "viajeros",
            },
        ),
        migrations.AddIndex(
            model_name="emprendedor",
            index=models.Index(
                fields=["estado_postulacion"], name="emp_estado_postulacion_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="emprendedor",
            index=models.Index(
                fields=["situacion_tributaria", "estado_revision_tributaria"],
                name="emp_situacion_revision_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="emprendedor",
            index=models.Index(
                fields=["fecha_hora_fin_ciclo_plan"], name="emp_fin_ciclo_idx"
            ),
        ),
    ]
