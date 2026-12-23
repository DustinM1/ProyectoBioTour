from django.db import migrations

QUITADAS = ["Gastronomía", "Cultura y tradiciones"]


def desactivar(apps, schema_editor):
    Categoria = apps.get_model("catalogos", "Categoria")
    Categoria.objects.filter(nombre_categoria__in=QUITADAS).update(categoria_activa=False)


def activar(apps, schema_editor):
    Categoria = apps.get_model("catalogos", "Categoria")
    Categoria.objects.filter(nombre_categoria__in=QUITADAS).update(categoria_activa=True)


class Migration(migrations.Migration):
    dependencies = [("catalogos", "0002_datos_iniciales")]
    operations = [migrations.RunPython(desactivar, activar)]
