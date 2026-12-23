import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


def copiar_cuentas(apps, schema_editor):
    Lugar = apps.get_model('fichas', 'LugarTuristico')
    Cuenta = apps.get_model('fichas', 'CuentaBancaria')
    campos = ['banco_cuenta', 'tipo_cuenta_bancaria', 'numero_cuenta_bancaria', 'titular_cuenta_bancaria', 'rut_titular_cuenta']
    for lugar in Lugar.objects.order_by('id_lugar'):
        datos = {c: getattr(lugar, c) for c in campos}
        if all(datos.values()) and not Cuenta.objects.filter(emprendedor_id=lugar.emprendedor_id).exists():
            Cuenta.objects.create(emprendedor_id=lugar.emprendedor_id, **datos)


class Migration(migrations.Migration):

    dependencies = [
        ("cuentas", "0002_quitar_registro_sernatur"),
        ("fichas", "0002_fechabloqueada_horas"),
    ]

    operations = [
        migrations.CreateModel(
            name="CuentaBancaria",
            fields=[
                (
                    "id_cuenta_bancaria",
                    models.AutoField(primary_key=True, serialize=False),
                ),
                ("titular_cuenta_bancaria", models.CharField(max_length=150)),
                ("rut_titular_cuenta", models.CharField(max_length=16)),
                ("banco_cuenta", models.CharField(max_length=80)),
                ("tipo_cuenta_bancaria", models.CharField(max_length=40)),
                ("numero_cuenta_bancaria", models.CharField(max_length=35)),
                (
                    "cuenta_validada",
                    models.BooleanField(
                        default=False,
                        help_text="Una cuenta nueva o modificada queda sin validar. Quién la valida está por definir (v11).",
                    ),
                ),
                (
                    "fecha_hora_actualizacion_cuenta",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                (
                    "emprendedor",
                    models.OneToOneField(
                        db_column="id_emprendedor",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="cuenta_bancaria",
                        to="cuentas.emprendedor",
                    ),
                ),
            ],
            options={
                "verbose_name": "cuenta bancaria",
                "verbose_name_plural": "cuentas bancarias",
                "db_table": "cuentas_bancarias",
            },
        ),

        migrations.RunPython(copiar_cuentas, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="lugarturistico",
            name="banco_cuenta",
        ),
        migrations.RemoveField(
            model_name="lugarturistico",
            name="numero_cuenta_bancaria",
        ),
        migrations.RemoveField(
            model_name="lugarturistico",
            name="rut_titular_cuenta",
        ),
        migrations.RemoveField(
            model_name="lugarturistico",
            name="tipo_cuenta_bancaria",
        ),
        migrations.RemoveField(
            model_name="lugarturistico",
            name="titular_cuenta_bancaria",
        ),
    ]
