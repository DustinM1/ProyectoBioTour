import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("contenido", "0002_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="DatosBioTour",
            fields=[
                (
                    "id_datos_biotour",
                    models.PositiveSmallIntegerField(
                        default=1, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "telefono_biotour",
                    models.CharField(
                        blank=True,
                        help_text="Como se debe ver. Ej.: +56 9 1234 5678",
                        max_length=30,
                        verbose_name="teléfono",
                    ),
                ),
                (
                    "whatsapp_biotour",
                    models.CharField(
                        blank=True,
                        help_text="Solo números, con el 56 adelante y sin el +. Ej.: 56912345678",
                        max_length=20,
                        validators=[
                            django.core.validators.RegexValidator(
                                "^\\d{8,15}$",
                                "Escribe solo números, con el 56 adelante. Ej.: 56912345678",
                            )
                        ],
                        verbose_name="WhatsApp",
                    ),
                ),
                (
                    "correo_biotour",
                    models.EmailField(
                        blank=True, max_length=254, verbose_name="correo"
                    ),
                ),
                (
                    "sitio_web_biotour",
                    models.URLField(
                        blank=True,
                        help_text="La dirección completa. Ej.: https://www.biotour.cl",
                        verbose_name="página web",
                    ),
                ),
                (
                    "instagram_biotour",
                    models.URLField(
                        blank=True,
                        help_text="El enlace al perfil. Ej.: https://www.instagram.com/biotour",
                        verbose_name="Instagram",
                    ),
                ),
                (
                    "facebook_biotour",
                    models.URLField(blank=True, verbose_name="Facebook"),
                ),
                ("tiktok_biotour", models.URLField(blank=True, verbose_name="TikTok")),
                (
                    "youtube_biotour",
                    models.URLField(blank=True, verbose_name="YouTube"),
                ),
                ("fecha_hora_actualizacion_datos", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "datos de BioTour",
                "verbose_name_plural": "datos de BioTour",
                "db_table": "datos_biotour",
            },
        ),
    ]
