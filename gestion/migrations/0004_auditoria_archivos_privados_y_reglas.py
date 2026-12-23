import config.archivos_privados
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("cuentas", "0002_quitar_registro_sernatur"),
        ("fichas", "0003_cuentas_bancarias"),
        ("gestion", "0003_participacion_de_la_pyme"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="archivosolicitudreincorporacion",
            name="archivo_adjunto",
            field=models.FileField(
                max_length=255,
                storage=config.archivos_privados.almacen_privado,
                upload_to="reincorporaciones/%Y/%m/",
            ),
        ),
        migrations.AddIndex(
            model_name="sanciondelugar",
            index=models.Index(
                fields=["lugar", "fecha_hora_inicio_sancion", "fecha_hora_fin_sancion"],
                name="sanciones_lugar_fechas_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="solicitudreincorporacion",
            index=models.Index(
                fields=["estado_solicitud", "fecha_fin_seguimiento"],
                name="solicitudes_estado_seguim_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="cupon",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("tipo_descuento", "porcentaje"), _negated=True),
                    ("valor_descuento__lte", 100),
                    _connector="OR",
                ),
                name="cupon_porcentaje_hasta_100",
                violation_error_message="Un porcentaje no puede ser mayor que 100.",
            ),
        ),
        migrations.AddConstraint(
            model_name="cupon",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("usos_maximos_cupon__isnull", True),
                    ("usos_maximos_cupon__gte", 1),
                    _connector="OR",
                ),
                name="cupon_usos_al_menos_1",
                violation_error_message="Los usos máximos tienen que ser 1 o más (vacío = sin límite).",
            ),
        ),
        migrations.AddConstraint(
            model_name="cupon",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("fecha_hora_fin_cupon__isnull", True),
                    ("fecha_hora_fin_cupon__gte", models.F("fecha_hora_inicio_cupon")),
                    _connector="OR",
                ),
                name="cupon_fechas_validas",
                violation_error_message="El cupón no puede terminar antes de empezar.",
            ),
        ),
        migrations.RunPython(config.archivos_privados.mover_a_privado('gestion', 'ArchivoSolicitudReincorporacion', 'archivo_adjunto'), migrations.RunPython.noop),
    ]
