import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("catalogos", "0001_initial"),
        ("cuentas", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="CategoriaDelViajero",
            fields=[
                (
                    "id_categoria_del_viajero",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                (
                    "categoria",
                    models.ForeignKey(
                        db_column="id_categoria",
                        on_delete=django.db.models.deletion.PROTECT,
                        to="catalogos.categoria",
                    ),
                ),
                (
                    "viajero",
                    models.ForeignKey(
                        db_column="id_viajero",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="categorias_preferidas",
                        to="cuentas.viajero",
                    ),
                ),
            ],
            options={
                "verbose_name": "categoría del viajero",
                "verbose_name_plural": "categorías del viajero",
                "db_table": "categorias_del_viajero",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("viajero", "categoria"),
                        name="categoria_unica_por_viajero",
                    )
                ],
            },
        ),
    ]
