from django.db import migrations, models
from django.utils import timezone


def cupones_existentes(apps, schema_editor):
    Cupon = apps.get_model('gestion', 'Cupon')
    Cupon.objects.exclude(alcance_cupon='todas_las_cabanas_de_biotour').update(fecha_hora_aceptacion_pyme=timezone.now())
    Cupon.objects.filter(alcance_cupon='todas_las_cabanas_de_biotour').update(cupon_activo=False)


class Migration(migrations.Migration):

    dependencies = [
        ("gestion", "0002_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="cupon",
            name="fecha_hora_aceptacion_pyme",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="lugarencampana",
            name="estado_participacion",
            field=models.CharField(
                choices=[
                    ("invitada", "Invitada (falta que la pyme acepte)"),
                    ("aceptada", "Aceptada por la pyme"),
                ],
                default="aceptada",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="lugarencampana",
            name="fecha_hora_respuesta_pyme",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(cupones_existentes, migrations.RunPython.noop),
    ]
