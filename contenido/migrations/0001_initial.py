import django.core.validators
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="AceptacionTerminos",
            fields=[
                (
                    "id_aceptacion_terminos",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "fecha_hora_aceptacion",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="aceptó"
                    ),
                ),
            ],
            options={
                "verbose_name": "aceptación de términos",
                "verbose_name_plural": "aceptaciones de términos",
                "db_table": "aceptaciones_terminos",
            },
        ),
        migrations.CreateModel(
            name="Anuncio",
            fields=[
                ("id_anuncio", models.AutoField(primary_key=True, serialize=False)),
                (
                    "titulo_anuncio",
                    models.CharField(max_length=120, verbose_name="título"),
                ),
                (
                    "texto_anuncio",
                    models.CharField(blank=True, max_length=255, verbose_name="texto"),
                ),
                (
                    "imagen_anuncio",
                    models.ImageField(
                        max_length=255, upload_to="anuncios/", verbose_name="imagen"
                    ),
                ),
                (
                    "enlace_boton_anuncio",
                    models.CharField(
                        blank=True, max_length=255, verbose_name="enlace del botón"
                    ),
                ),
                (
                    "fecha_hora_inicio_anuncio",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="desde"
                    ),
                ),
                (
                    "fecha_hora_fin_anuncio",
                    models.DateTimeField(blank=True, null=True, verbose_name="hasta"),
                ),
                (
                    "orden_en_carrusel",
                    models.PositiveSmallIntegerField(
                        default=0, verbose_name="orden en el carrusel"
                    ),
                ),
                (
                    "anuncio_activo",
                    models.BooleanField(default=True, verbose_name="activo"),
                ),
            ],
            options={
                "verbose_name": "anuncio del carrusel",
                "verbose_name_plural": "anuncios del carrusel",
                "db_table": "anuncios_carrusel",
                "ordering": ["orden_en_carrusel", "id_anuncio"],
            },
        ),
        migrations.CreateModel(
            name="Banner",
            fields=[
                ("id_banner", models.AutoField(primary_key=True, serialize=False)),
                (
                    "imagen_banner",
                    models.ImageField(
                        max_length=255, upload_to="banners/", verbose_name="imagen"
                    ),
                ),
                (
                    "titulo_banner",
                    models.CharField(blank=True, max_length=120, verbose_name="título"),
                ),
                (
                    "texto_banner",
                    models.CharField(blank=True, max_length=255, verbose_name="texto"),
                ),
                (
                    "fecha_hora_inicio_banner",
                    models.DateTimeField(blank=True, null=True, verbose_name="desde"),
                ),
                (
                    "fecha_hora_fin_banner",
                    models.DateTimeField(blank=True, null=True, verbose_name="hasta"),
                ),
                (
                    "orden_en_carrusel",
                    models.PositiveSmallIntegerField(
                        default=0, verbose_name="orden en el carrusel"
                    ),
                ),
                (
                    "banner_activo",
                    models.BooleanField(default=True, verbose_name="activo"),
                ),
            ],
            options={
                "verbose_name": "banner de portada",
                "verbose_name_plural": "banners de portada",
                "db_table": "banners_portada",
                "ordering": ["orden_en_carrusel", "id_banner"],
            },
        ),
        migrations.CreateModel(
            name="CampanaDescuento",
            fields=[
                (
                    "id_campana_descuento",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "nombre_campana",
                    models.CharField(max_length=120, verbose_name="campaña"),
                ),
                (
                    "tipo_descuento",
                    models.CharField(
                        choices=[
                            ("porcentaje", "Porcentaje"),
                            ("monto_fijo", "Monto fijo"),
                        ],
                        max_length=20,
                        verbose_name="tipo de descuento",
                    ),
                ),
                (
                    "valor_descuento",
                    models.PositiveIntegerField(
                        help_text="Ej.: 25 si es 25 %.",
                        validators=[django.core.validators.MinValueValidator(1)],
                        verbose_name="valor del descuento",
                    ),
                ),
                (
                    "fecha_hora_inicio_campana",
                    models.DateTimeField(verbose_name="desde"),
                ),
                ("fecha_hora_fin_campana", models.DateTimeField(verbose_name="hasta")),
                (
                    "campana_activa",
                    models.BooleanField(default=True, verbose_name="activa"),
                ),
            ],
            options={
                "verbose_name": "campaña de descuento",
                "verbose_name_plural": "campañas de descuento",
                "db_table": "campanas_descuento",
                "ordering": ["-fecha_hora_inicio_campana"],
            },
        ),
        migrations.CreateModel(
            name="VersionTerminos",
            fields=[
                (
                    "id_version_terminos",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "publico_de_terminos",
                    models.CharField(
                        choices=[
                            ("viajeros", "Viajeros"),
                            ("prestadores", "Prestadores"),
                        ],
                        max_length=20,
                        verbose_name="para",
                    ),
                ),
                (
                    "numero_version",
                    models.CharField(
                        help_text="Ej.: 1.0, 1.1", max_length=10, verbose_name="versión"
                    ),
                ),
                (
                    "archivo_pdf_terminos",
                    models.FileField(
                        max_length=255,
                        upload_to="terminos/",
                        validators=[
                            django.core.validators.FileExtensionValidator(
                                ["pdf"], message="Solo se acepta un PDF."
                            )
                        ],
                        verbose_name="archivo PDF",
                    ),
                ),
                (
                    "fecha_hora_vigencia_terminos",
                    models.DateTimeField(verbose_name="rige desde"),
                ),
                (
                    "pedir_nueva_aceptacion",
                    models.BooleanField(
                        default=True,
                        help_text="Si está marcado, quienes tengan cuenta deben aceptar esta versión.",
                        verbose_name="pedir nueva aceptación",
                    ),
                ),
            ],
            options={
                "verbose_name": "versión de términos",
                "verbose_name_plural": "versiones de términos",
                "db_table": "versiones_terminos",
                "ordering": ["publico_de_terminos", "-fecha_hora_vigencia_terminos"],
            },
        ),
    ]
