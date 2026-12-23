from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("fichas", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="fechabloqueada",
            name="hora_fin_bloqueo",
            field=models.TimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="fechabloqueada",
            name="hora_inicio_bloqueo",
            field=models.TimeField(blank=True, null=True),
        ),
        migrations.AddConstraint(
            model_name="fechabloqueada",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("hora_fin_bloqueo__isnull", True),
                        ("hora_inicio_bloqueo__isnull", True),
                    ),
                    models.Q(
                        ("hora_fin_bloqueo__gt", models.F("hora_inicio_bloqueo")),
                        ("hora_fin_bloqueo__isnull", False),
                        ("hora_inicio_bloqueo__isnull", False),
                        ("servicio_recreativo__isnull", False),
                    ),
                    _connector="OR",
                ),
                name="bloqueo_horas_validas",
            ),
        ),
    ]
