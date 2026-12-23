import config.archivos_privados
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("postulaciones", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="documentodelemprendedor",
            name="archivo_documento",
            field=models.FileField(
                max_length=255,
                storage=config.archivos_privados.almacen_privado,
                upload_to="documentos_emprendedores/%Y/%m/",
                verbose_name="archivo",
            ),
        ),
        migrations.RunPython(config.archivos_privados.mover_a_privado('postulaciones', 'DocumentoDelEmprendedor', 'archivo_documento'), migrations.RunPython.noop),
    ]
