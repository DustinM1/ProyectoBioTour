"""Modelos de la app panel (base de datos v6)."""
from django.conf import settings
from django.db import models
from django.utils import timezone


class HistorialDeAccion(models.Model):
    """Registro de lo que hace la administradora (regla general 2 de la v6).

    Solo se agregan filas. Nunca se modifican ni se borran.
    """

    id_accion = models.AutoField(primary_key=True)
    # settings.AUTH_USER_MODEL es "cuentas.Usuario". Así se recomienda apuntar al usuario
    usuario_que_actuo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        db_column="id_usuario_que_actuo",
        related_name="acciones_realizadas",
        verbose_name="quién lo hizo",
    )
    accion_realizada = models.CharField("acción", max_length=60)
    seccion_panel = models.CharField("sección del panel", max_length=40, blank=True)
    tabla_afectada = models.CharField("tabla", max_length=40)
    id_fila_afectada = models.PositiveIntegerField("id de la fila")
    detalle_motivo = models.TextField("detalle o motivo", blank=True)
    fecha_hora_accion = models.DateTimeField("fecha y hora", default=timezone.now)

    class Meta:
        db_table = "historial_de_acciones"
        verbose_name = "acción del historial"
        verbose_name_plural = "historial de acciones"
        ordering = ["-fecha_hora_accion"]
        indexes = [
            models.Index(fields=["fecha_hora_accion"], name="historial_fecha_idx"),
            models.Index(fields=["tabla_afectada", "id_fila_afectada"], name="historial_tabla_fila_idx"),
        ]

    def __str__(self):
        return f"{self.fecha_hora_accion:%d-%m-%Y %H:%M} · {self.usuario_que_actuo} · {self.accion_realizada}"

    @classmethod
    def registrar(cls, usuario, accion, fila, motivo=None, seccion=None):
        """Atajo que usa el código del equipo B (regla 2). Hace lo mismo que panel.historial.registrar_accion."""
        return cls.objects.create(
            usuario_que_actuo=usuario, accion_realizada=accion[:60], seccion_panel=seccion or "",
            tabla_afectada=fila._meta.db_table, id_fila_afectada=fila.pk, detalle_motivo=motivo or "",
        )
