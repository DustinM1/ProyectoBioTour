import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="HistorialDeAccion",
            fields=[
                ("id_accion", models.AutoField(primary_key=True, serialize=False)),
                (
                    "accion_realizada",
                    models.CharField(max_length=60, verbose_name="acción"),
                ),
                (
                    "seccion_panel",
                    models.CharField(
                        blank=True, max_length=40, verbose_name="sección del panel"
                    ),
                ),
                (
                    "tabla_afectada",
                    models.CharField(max_length=40, verbose_name="tabla"),
                ),
                (
                    "id_fila_afectada",
                    models.PositiveIntegerField(verbose_name="id de la fila"),
                ),
                (
                    "detalle_motivo",
                    models.TextField(blank=True, verbose_name="detalle o motivo"),
                ),
                (
                    "fecha_hora_accion",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="fecha y hora"
                    ),
                ),
                (
                    "usuario_que_actuo",
                    models.ForeignKey(
                        db_column="id_usuario_que_actuo",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="acciones_realizadas",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="quién lo hizo",
                    ),
                ),
            ],
            options={
                "verbose_name": "acción del historial",
                "verbose_name_plural": "historial de acciones",
                "db_table": "historial_de_acciones",
                "ordering": ["-fecha_hora_accion"],
                "indexes": [
                    models.Index(
                        fields=["fecha_hora_accion"], name="historial_fecha_idx"
                    ),
                    models.Index(
                        fields=["tabla_afectada", "id_fila_afectada"],
                        name="historial_tabla_fila_idx",
                    ),
                ],
            },
        ),
    ]
