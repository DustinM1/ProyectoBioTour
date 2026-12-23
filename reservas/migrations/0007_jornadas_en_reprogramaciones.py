from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("reservas", "0006_auditoria_archivos_privados_y_reglas"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="reprogramacionreserva",
            name="reprogramacion_salida_despues_de_llegada",
        ),
        migrations.AddConstraint(
            model_name="reprogramacionreserva",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("nueva_fecha_llegada__isnull", True),
                    ("nueva_fecha_salida__gte", models.F("nueva_fecha_llegada")),
                    _connector="OR",
                ),
                name="reprogramacion_salida_no_antes_de_llegada",
            ),
        ),
    ]
