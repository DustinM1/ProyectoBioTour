import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("contenido", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="aceptacionterminos",
            name="usuario",
            field=models.ForeignKey(
                db_column="id_usuario",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="aceptaciones_terminos",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="anuncio",
            name="administradora",
            field=models.ForeignKey(
                db_column="id_administradora",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="banner",
            name="administradora",
            field=models.ForeignKey(
                db_column="id_administradora",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="campanadescuento",
            name="administradora",
            field=models.ForeignKey(
                db_column="id_administradora",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="anuncio",
            name="campana_descuento",
            field=models.ForeignKey(
                blank=True,
                db_column="id_campana_descuento",
                help_text="Si es de una campaña, el botón lleva a sus lugares.",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                to="contenido.campanadescuento",
                verbose_name="campaña",
            ),
        ),
        migrations.AddField(
            model_name="versionterminos",
            name="administradora",
            field=models.ForeignKey(
                db_column="id_administradora",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="aceptacionterminos",
            name="version_terminos",
            field=models.ForeignKey(
                db_column="id_version_terminos",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="aceptaciones",
                to="contenido.versionterminos",
            ),
        ),
        migrations.AddIndex(
            model_name="banner",
            index=models.Index(
                fields=[
                    "banner_activo",
                    "fecha_hora_inicio_banner",
                    "fecha_hora_fin_banner",
                ],
                name="banner_vigencia_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="versionterminos",
            constraint=models.UniqueConstraint(
                fields=("publico_de_terminos", "numero_version"),
                name="version_unica_por_publico",
            ),
        ),
        migrations.AddConstraint(
            model_name="aceptacionterminos",
            constraint=models.UniqueConstraint(
                fields=("usuario", "version_terminos"),
                name="aceptacion_unica_por_version",
            ),
        ),
    ]
