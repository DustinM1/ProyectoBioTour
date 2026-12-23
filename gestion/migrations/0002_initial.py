import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("contenido", "0002_initial"),
        ("cuentas", "0001_initial"),
        ("fichas", "0001_initial"),
        ("gestion", "0001_initial"),
        ("reservas", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="aviso",
            name="reserva",
            field=models.ForeignKey(
                blank=True,
                db_column="id_reserva",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="avisos",
                to="reservas.reserva",
            ),
        ),
        migrations.AddField(
            model_name="aviso",
            name="usuario_destinatario",
            field=models.ForeignKey(
                db_column="id_usuario_destinatario",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="avisos",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="cupon",
            name="administradora",
            field=models.ForeignKey(
                db_column="id_administradora",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="cupon",
            name="emprendedor",
            field=models.ForeignKey(
                blank=True,
                db_column="id_emprendedor",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="cupones",
                to="cuentas.emprendedor",
            ),
        ),
        migrations.AddField(
            model_name="cupon",
            name="unidad_reservable",
            field=models.ForeignKey(
                blank=True,
                db_column="id_unidad_reservable",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="cupones",
                to="fichas.unidadreservable",
            ),
        ),
        migrations.AddField(
            model_name="lugarencampana",
            name="campana_descuento",
            field=models.ForeignKey(
                db_column="id_campana_descuento",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="lugares_en_campana",
                to="contenido.campanadescuento",
            ),
        ),
        migrations.AddField(
            model_name="lugarencampana",
            name="lugar",
            field=models.ForeignKey(
                db_column="id_lugar",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="campanas",
                to="fichas.lugarturistico",
            ),
        ),
        migrations.AddField(
            model_name="sanciondelugar",
            name="administradora",
            field=models.ForeignKey(
                db_column="id_administradora",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="sanciondelugar",
            name="lugar",
            field=models.ForeignKey(
                db_column="id_lugar",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="sanciones",
                to="fichas.lugarturistico",
            ),
        ),
        migrations.AddField(
            model_name="solicitudreincorporacion",
            name="administradora",
            field=models.ForeignKey(
                blank=True,
                db_column="id_administradora",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="solicitudreincorporacion",
            name="sancion",
            field=models.ForeignKey(
                db_column="id_sancion",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="solicitudes_reincorporacion",
                to="gestion.sanciondelugar",
            ),
        ),
        migrations.AddField(
            model_name="archivosolicitudreincorporacion",
            name="solicitud_reincorporacion",
            field=models.ForeignKey(
                db_column="id_solicitud_reincorporacion",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="archivos",
                to="gestion.solicitudreincorporacion",
            ),
        ),
        migrations.AddIndex(
            model_name="aviso",
            index=models.Index(
                fields=["usuario_destinatario", "aviso_leido"],
                name="avisos_destinatario_leido_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="cupon",
            constraint=models.CheckConstraint(
                condition=models.Q(("valor_descuento__gt", 0)),
                name="cupon_valor_mayor_que_cero",
            ),
        ),
        migrations.AddConstraint(
            model_name="lugarencampana",
            constraint=models.UniqueConstraint(
                fields=("campana_descuento", "lugar"), name="lugar_unico_por_campana"
            ),
        ),
        migrations.AddConstraint(
            model_name="sanciondelugar",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("fecha_hora_fin_sancion__isnull", True),
                    (
                        "fecha_hora_fin_sancion__gte",
                        models.F("fecha_hora_inicio_sancion"),
                    ),
                    _connector="OR",
                ),
                name="sancion_fechas_validas",
            ),
        ),
    ]
