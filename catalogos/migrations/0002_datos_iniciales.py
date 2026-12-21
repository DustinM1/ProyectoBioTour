"""Carga las listas iniciales de BioTour con "python manage.py migrate".

Los datos están en catalogos/datos_iniciales.py (unión de los dos equipos, docs/UNION.md).
"""
from django.db import migrations


def cargar(apps, schema_editor):
    from catalogos.datos_iniciales import cargar as cargar_listas

    cargar_listas(lambda nombre: apps.get_model("catalogos", nombre))


class Migration(migrations.Migration):

    dependencies = [
        ("catalogos", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(cargar, migrations.RunPython.noop),
    ]
