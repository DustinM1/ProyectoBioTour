"""Planes y pagos (base de datos v11, grupo planes_y_pagos).

Adaptado del prototipo del profesor (portal.Configuracion, Cuota, Orden y CambioPlan),
con nuestras reglas de nombres.
"""
import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from .opciones import EstadoCambioPlan, ModoPagoMercadoPago, TipoCambioPlan, TipoCuota


def nuevo_uuid():
    """Texto de 36 caracteres, como 3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90."""
    return str(uuid.uuid4())


class ConfiguracionPlanes(models.Model):
    """Reglas comerciales de los planes. Hay una sola fila (id 1)."""

    id_configuracion_planes = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    dias_prueba_gratis = models.PositiveSmallIntegerField(
        "días de prueba gratis", default=7, validators=[MinValueValidator(1), MaxValueValidator(90)]
    )
    dias_gracia_pago = models.PositiveSmallIntegerField(
        "días de gracia", default=5, validators=[MaxValueValidator(15)],
        help_text="Días corridos desde el vencimiento (términos para prestadores, punto 5.5).",
    )
    dias_aviso_renovacion = models.PositiveSmallIntegerField(
        "días de aviso antes de renovar", default=5, validators=[MaxValueValidator(15)]
    )
    cambios_plan_por_ciclo = models.PositiveSmallIntegerField(
        "cambios de plan por ciclo", default=1, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    prorratear_ascenso_plan = models.BooleanField(
        "cobrar proporcional al subir de plan", default=True,
        help_text="Si se desmarca, se cobra la diferencia completa.",
    )

    class Meta:
        db_table = "configuracion_planes"
        verbose_name = "configuración de planes"
        verbose_name_plural = "configuración de planes"

    def __str__(self):
        return "Configuración de planes"

    @classmethod
    def obtener(cls):
        """Devuelve la única fila. Si no existe, la crea con los valores iniciales."""
        configuracion, _ = cls.objects.get_or_create(pk=1)
        return configuracion


class CuotaSuscripcion(models.Model):
    """Lo que la pyme debe pagar por su plan. No se mezcla con las reservas."""

    id_cuota = models.AutoField(primary_key=True)
    emprendedor = models.ForeignKey(
        "cuentas.Emprendedor", on_delete=models.PROTECT, db_column="id_emprendedor", related_name="cuotas"
    )
    # Se envía a Mercado Pago como external_reference. Nunca cambia (regla 37)
    referencia_cuota = models.CharField(max_length=36, unique=True, default=nuevo_uuid, editable=False)
    plan_suscripcion = models.ForeignKey(
        "catalogos.PlanSuscripcion", on_delete=models.PROTECT, db_column="id_plan_suscripcion",
        related_name="+", verbose_name="plan",
    )
    monto_cuota_pesos = models.PositiveIntegerField("monto ($)")
    concepto_cuota = models.CharField("concepto", max_length=150)
    tipo_cuota = models.CharField("tipo", max_length=20, choices=TipoCuota.choices, default=TipoCuota.MENSUALIDAD)
    fecha_hora_vencimiento_cuota = models.DateTimeField("vence")
    fecha_hora_creacion_cuota = models.DateTimeField("creada", auto_now_add=True)
    fecha_hora_pago_cuota = models.DateTimeField("pagada", null=True, blank=True)
    fecha_hora_inicio_periodo = models.DateTimeField("cubre desde", null=True, blank=True)
    fecha_hora_fin_periodo = models.DateTimeField("cubre hasta", null=True, blank=True)
    precio_plan_objetivo_pesos = models.PositiveIntegerField("precio mensual del plan ($)", null=True, blank=True)
    plan_suscripcion_origen = models.ForeignKey(
        "catalogos.PlanSuscripcion", on_delete=models.PROTECT, db_column="id_plan_suscripcion_origen",
        related_name="+", null=True, blank=True, verbose_name="plan desde el que sube",
    )
    fecha_hora_limite_ciclo = models.DateTimeField("fin del ciclo del ascenso", null=True, blank=True)
    dias_restantes_cobro = models.PositiveSmallIntegerField(null=True, blank=True)
    dias_ciclo_cobro = models.PositiveSmallIntegerField(null=True, blank=True)
    diferencia_cobro_pesos = models.PositiveIntegerField(null=True, blank=True)
    es_renovacion = models.BooleanField("renovación", default=False)
    en_revision = models.BooleanField("en revisión", default=False)
    cuota_anulada = models.BooleanField("anulada", default=False)
    monto_devuelto_pesos = models.PositiveIntegerField("monto devuelto ($)", null=True, blank=True)
    fecha_hora_devolucion_cuota = models.DateTimeField("devuelta", null=True, blank=True)

    class Meta:
        db_table = "cuotas_suscripcion"
        verbose_name = "cuota de suscripción"
        verbose_name_plural = "cuotas de suscripción"
        ordering = ["-fecha_hora_creacion_cuota"]
        indexes = [models.Index(fields=["emprendedor", "fecha_hora_pago_cuota"], name="cuota_emprendedor_pago_idx")]

    def __str__(self):
        return f"{self.emprendedor} · {self.concepto_cuota}"

    @property
    def estado_cuota(self):
        """Se calcula, no se guarda (regla 36)."""
        if self.en_revision:
            return "En revisión"
        if self.cuota_anulada:
            return "Anulada"
        if self.fecha_hora_pago_cuota:
            return "Pagada"
        if self.fecha_hora_vencimiento_cuota < timezone.now():
            return "Vencida"
        return "Pendiente"

    @property
    def puede_anular(self):
        """Solo si nunca se abrió un pago que siga vivo en Mercado Pago."""
        return (
            not self.es_renovacion
            and not self.fecha_hora_pago_cuota
            and not self.cuota_anulada
            and not self.ordenes.exclude(estado_orden_mercado_pago__in=("canceled", "expired", "failed")).exists()
        )

    @property
    def puede_iniciar_pago(self):
        ascenso_vencido = (
            self.tipo_cuota == TipoCuota.ASCENSO_PLAN
            and self.fecha_hora_limite_ciclo
            and self.fecha_hora_limite_ciclo <= timezone.now()
        )
        return not (self.fecha_hora_pago_cuota or self.cuota_anulada or self.en_revision or ascenso_vencido)


class OrdenPagoMercadoPago(models.Model):
    """Cada intento de pagar una cuota en Mercado Pago (Orders API)."""

    id_orden_pago = models.AutoField(primary_key=True)
    cuota = models.ForeignKey(
        CuotaSuscripcion, on_delete=models.PROTECT, db_column="id_cuota", related_name="ordenes"
    )
    clave_idempotencia = models.CharField(max_length=36, unique=True, default=nuevo_uuid, editable=False)
    modo_pago_mercado_pago = models.CharField("modo", max_length=8, choices=ModoPagoMercadoPago.choices)
    id_orden_mercado_pago = models.CharField("orden en Mercado Pago", max_length=100, unique=True, null=True, blank=True)
    url_checkout = models.URLField("página de pago", max_length=1000, blank=True)
    estado_orden_mercado_pago = models.CharField("estado en Mercado Pago", max_length=40, default="local")
    datos_solicitud_orden = models.JSONField("lo que se envió", default=dict)
    fecha_hora_creacion_orden = models.DateTimeField(auto_now_add=True)
    fecha_hora_actualizacion_orden = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "ordenes_pago_mercado_pago"
        verbose_name = "orden de pago en Mercado Pago"
        verbose_name_plural = "órdenes de pago en Mercado Pago"
        ordering = ["fecha_hora_creacion_orden"]

    def __str__(self):
        return f"{self.cuota} · {self.estado_orden_mercado_pago}"


class CambioPlan(models.Model):
    """Historial de cambios de plan (regla 38)."""

    id_cambio_plan = models.AutoField(primary_key=True)
    emprendedor = models.ForeignKey(
        "cuentas.Emprendedor", on_delete=models.PROTECT, db_column="id_emprendedor", related_name="cambios_plan"
    )
    plan_suscripcion_origen = models.ForeignKey(
        "catalogos.PlanSuscripcion", on_delete=models.PROTECT, db_column="id_plan_suscripcion_origen",
        related_name="+", verbose_name="desde",
    )
    plan_suscripcion_destino = models.ForeignKey(
        "catalogos.PlanSuscripcion", on_delete=models.PROTECT, db_column="id_plan_suscripcion_destino",
        related_name="+", verbose_name="hacia",
    )
    tipo_cambio_plan = models.CharField("tipo", max_length=12, choices=TipoCambioPlan.choices)
    estado_cambio_plan = models.CharField("estado", max_length=16, choices=EstadoCambioPlan.choices)
    fecha_hora_fin_ciclo_cambio = models.DateTimeField("fin del ciclo en que se pidió")
    cuota = models.OneToOneField(
        CuotaSuscripcion, on_delete=models.PROTECT, db_column="id_cuota",
        related_name="cambio_plan", null=True, blank=True,
    )
    fecha_hora_creacion_cambio = models.DateTimeField(auto_now_add=True)
    fecha_hora_actualizacion_cambio = models.DateTimeField(auto_now=True)
    fecha_hora_aplicacion_cambio = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "cambios_de_plan"
        verbose_name = "cambio de plan"
        verbose_name_plural = "cambios de plan"
        ordering = ["-fecha_hora_creacion_cambio"]

    def __str__(self):
        return f"{self.emprendedor} · {self.plan_suscripcion_destino} · {self.get_estado_cambio_plan_display()}"


class VideoProducido(models.Model):
    """Videos que BioTour produce para Impulso BioTour y BioTour a tu Medida (regla 41)."""

    id_video_producido = models.AutoField(primary_key=True)
    emprendedor = models.ForeignKey(
        "cuentas.Emprendedor", on_delete=models.PROTECT, db_column="id_emprendedor", related_name="videos_producidos"
    )
    fecha_mes_video = models.DateField("mes que cubre", help_text="Primer día del mes. Ej.: 2027-01-01")
    titulo_video_producido = models.CharField("título", max_length=150)
    enlace_video_producido = models.CharField("dónde se publicó", max_length=255, blank=True)
    redes_publicacion_video = models.CharField(
        "redes", max_length=150, blank=True, help_text="Ej.: Instagram, Facebook, YouTube, TikTok"
    )
    fecha_hora_publicacion_video = models.DateTimeField("publicado", null=True, blank=True)
    administradora = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, db_column="id_administradora", related_name="+"
    )
    fecha_hora_registro_video = models.DateTimeField("registrado", default=timezone.now)

    class Meta:
        db_table = "videos_producidos_por_biotour"
        verbose_name = "video producido por BioTour"
        verbose_name_plural = "videos producidos por BioTour"
        ordering = ["-fecha_mes_video"]
        indexes = [models.Index(fields=["emprendedor", "fecha_mes_video"], name="video_emprendedor_mes_idx")]

    def __str__(self):
        return f"{self.emprendedor} · {self.fecha_mes_video:%m-%Y}"

    def save(self, *args, **kwargs):
        # El mes se guarda siempre como su primer día
        if self.fecha_mes_video:
            self.fecha_mes_video = self.fecha_mes_video.replace(day=1)
        super().save(*args, **kwargs)
