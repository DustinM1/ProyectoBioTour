from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("cuentas", "0001_initial"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="emprendedor",
            name="numero_registro_sernatur",
        ),
    ]
