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
            name="DocumentoDelEmprendedor",
            fields=[
                ("id_documento", models.AutoField(primary_key=True, serialize=False)),
                (
                    "tipo_documento",
                    models.CharField(max_length=80, verbose_name="tipo de documento"),
                ),
                (
                    "archivo_documento",
                    models.FileField(
                        max_length=255,
                        upload_to="documentos_emprendedores/%Y/%m/",
                        verbose_name="archivo",
                    ),
                ),
                (
                    "fecha_hora_subida_documento",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="subido"
                    ),
                ),
                (
                    "emprendedor",
                    models.ForeignKey(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="documentos",
                        to="cuentas.emprendedor",
                    ),
                ),
            ],
            options={
                "verbose_name": "documento del emprendedor",
                "verbose_name_plural": "documentos del emprendedor",
                "db_table": "documentos_del_emprendedor",
                "ordering": ["-fecha_hora_subida_documento"],
            },
        ),
        migrations.CreateModel(
            name="ComodidadDelEmprendedor",
            fields=[
                (
                    "id_comodidad_del_emprendedor",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "comodidad",
                    models.ForeignKey(
                        db_column="id_comodidad",
                        on_delete=django.db.models.deletion.PROTECT,
                        to="catalogos.comodidad",
                    ),
                ),
                (
                    "emprendedor",
                    models.ForeignKey(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="comodidades_declaradas",
                        to="cuentas.emprendedor",
                    ),
                ),
            ],
            options={
                "verbose_name": "comodidad del emprendedor",
                "verbose_name_plural": "comodidades del emprendedor",
                "db_table": "comodidades_del_emprendedor",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("emprendedor", "comodidad"),
                        name="comodidad_unica_por_emprendedor",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="TipoServicioDelEmprendedor",
            fields=[
                (
                    "id_tipo_servicio_del_emprendedor",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "emprendedor",
                    models.ForeignKey(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="tipos_servicio_marcados",
                        to="cuentas.emprendedor",
                    ),
                ),
                (
                    "tipo_servicio",
                    models.ForeignKey(
                        db_column="id_tipo_servicio",
                        on_delete=django.db.models.deletion.PROTECT,
                        to="catalogos.tiposervicio",
                        verbose_name="tipo de servicio",
                    ),
                ),
            ],
            options={
                "verbose_name": "tipo de servicio del emprendedor",
                "verbose_name_plural": "tipos de servicio del emprendedor",
                "db_table": "tipos_servicio_del_emprendedor",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("emprendedor", "tipo_servicio"),
                        name="tipo_servicio_unico_por_emprendedor",
                    )
                ],
            },
        ),
    ]
