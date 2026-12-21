"""Lo que la pyme marca y adjunta al postular (base de datos v6).

En la v6 estas tablas no tienen una columna id propia: la pareja
(emprendedor, tipo de servicio) es la clave. Django trabaja mejor con una
columna id simple, así que la agregamos y dejamos la pareja como única.
Está anotado en docs/DECISIONES.md.
"""
from django.db import models
from django.utils import timezone


class TipoServicioDelEmprendedor(models.Model):
    """Qué marcó la pyme en "Qué ofreces". Puede marcar varios."""

    id_tipo_servicio_del_emprendedor = models.AutoField(primary_key=True)
    emprendedor = models.ForeignKey(
        "cuentas.Emprendedor",
        on_delete=models.CASCADE,
        db_column="id_emprendedor",
        related_name="tipos_servicio_marcados",
    )
    tipo_servicio = models.ForeignKey(
        "catalogos.TipoServicio",
        on_delete=models.PROTECT,
        db_column="id_tipo_servicio",
        verbose_name="tipo de servicio",
    )

    class Meta:
        db_table = "tipos_servicio_del_emprendedor"
        verbose_name = "tipo de servicio del emprendedor"
        verbose_name_plural = "tipos de servicio del emprendedor"
        constraints = [
            models.UniqueConstraint(
                fields=["emprendedor", "tipo_servicio"], name="tipo_servicio_unico_por_emprendedor"
            ),
        ]

    def __str__(self):
        return f"{self.emprendedor} · {self.tipo_servicio}"


class ComodidadDelEmprendedor(models.Model):
    """Comodidades que declaró al postular."""

    id_comodidad_del_emprendedor = models.AutoField(primary_key=True)
    emprendedor = models.ForeignKey(
        "cuentas.Emprendedor",
        on_delete=models.CASCADE,
        db_column="id_emprendedor",
        related_name="comodidades_declaradas",
    )
    comodidad = models.ForeignKey(
        "catalogos.Comodidad", on_delete=models.PROTECT, db_column="id_comodidad"
    )

    class Meta:
        db_table = "comodidades_del_emprendedor"
        verbose_name = "comodidad del emprendedor"
        verbose_name_plural = "comodidades del emprendedor"
        constraints = [
            models.UniqueConstraint(
                fields=["emprendedor", "comodidad"], name="comodidad_unica_por_emprendedor"
            ),
        ]

    def __str__(self):
        return f"{self.emprendedor} · {self.comodidad}"


class DocumentoDelEmprendedor(models.Model):
    """Documentos que la pyme adjunta para que la administradora los revise."""

    id_documento = models.AutoField(primary_key=True)
    emprendedor = models.ForeignKey(
        "cuentas.Emprendedor",
        on_delete=models.CASCADE,
        db_column="id_emprendedor",
        related_name="documentos",
    )
    tipo_documento = models.CharField("tipo de documento", max_length=80)
    # El archivo se guarda en la carpeta media/, y en la tabla queda su ruta
    archivo_documento = models.FileField(
        "archivo", upload_to="documentos_emprendedores/%Y/%m/", max_length=255
    )
    fecha_hora_subida_documento = models.DateTimeField("subido", default=timezone.now)

    class Meta:
        db_table = "documentos_del_emprendedor"
        verbose_name = "documento del emprendedor"
        verbose_name_plural = "documentos del emprendedor"
        ordering = ["-fecha_hora_subida_documento"]

    def __str__(self):
        return f"{self.emprendedor} · {self.tipo_documento}"
