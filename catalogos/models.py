"""Listas fijas que define BioTour (grupo listas_de_biotour de la base de datos v6).

La administradora las mantiene. En vez de borrar una fila, se desactiva,
así no se rompe nada de lo que ya la usaba.
"""
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Comuna(models.Model):
    id_comuna = models.AutoField(primary_key=True)
    nombre_comuna = models.CharField("comuna", max_length=80, unique=True)
    comuna_activa = models.BooleanField("activa", default=True)

    class Meta:
        db_table = "comunas"
        ordering = ["nombre_comuna"]

    def __str__(self):
        return self.nombre_comuna


class GrupoTipoServicio(models.TextChoices):
    ALOJAMIENTO = "Alojamiento", "Alojamiento"
    ACTIVIDADES_AIRE_LIBRE = "Actividades al aire libre", "Actividades al aire libre"
    EXPERIENCIAS = "Experiencias", "Experiencias"
    ESPACIOS_Y_OTROS = "Espacios y otros servicios", "Espacios y otros servicios"


class TipoServicio(models.Model):
    id_tipo_servicio = models.AutoField(primary_key=True)
    nombre_tipo_servicio = models.CharField("tipo de servicio", max_length=60, unique=True)
    grupo_tipo_servicio = models.CharField(
        "grupo", max_length=40, choices=GrupoTipoServicio.choices
    )
    tipo_servicio_activo = models.BooleanField("activo", default=True)

    class Meta:
        db_table = "tipos_servicio"
        verbose_name = "tipo de servicio"
        verbose_name_plural = "tipos de servicio"
        ordering = ["grupo_tipo_servicio", "nombre_tipo_servicio"]

    def __str__(self):
        return self.nombre_tipo_servicio


class Comodidad(models.Model):
    id_comodidad = models.AutoField(primary_key=True)
    nombre_comodidad = models.CharField("comodidad", max_length=80, unique=True)
    comodidad_activa = models.BooleanField("activa", default=True)

    class Meta:
        db_table = "comodidades"
        verbose_name = "comodidad"
        verbose_name_plural = "comodidades"
        ordering = ["nombre_comodidad"]

    def __str__(self):
        return self.nombre_comodidad


class Categoria(models.Model):
    id_categoria = models.AutoField(primary_key=True)
    nombre_categoria = models.CharField("categoría", max_length=60, unique=True)
    categoria_activa = models.BooleanField("activa", default=True)

    class Meta:
        db_table = "categorias"
        verbose_name = "categoría"
        verbose_name_plural = "categorías"
        ordering = ["nombre_categoria"]

    def __str__(self):
        return self.nombre_categoria


class CodigoPlan(models.TextChoices):
    """Código fijo de cada plan. El código del programa usa estos valores, no los nombres."""

    DIGITAL = "digital", "Presencia Digital"
    IMPULSO = "impulso", "Impulso BioTour"
    MEDIDA = "medida", "BioTour a tu Medida"


class PlanSuscripcion(models.Model):
    """Los tres planes de BioTour (imagen de planes del profesor)."""

    id_plan_suscripcion = models.AutoField(primary_key=True)
    codigo_plan = models.CharField("código", max_length=12, unique=True, choices=CodigoPlan.choices)
    nombre_plan = models.CharField("plan", max_length=50, unique=True, help_text="Plan 1, Plan 2, Plan 3")
    nombre_comercial_plan = models.CharField("nombre comercial", max_length=80)
    descripcion_plan = models.CharField("descripción", max_length=255, blank=True)
    # Vacío significa precio a medida: se cotiza con cada pyme
    precio_mensual_pesos = models.PositiveIntegerField("precio mensual ($)", null=True, blank=True)
    beneficios_plan = models.TextField("beneficios", blank=True, help_text="Uno por línea.")
    videos_mensuales_incluidos = models.PositiveSmallIntegerField(
        "videos mensuales incluidos", null=True, blank=True, help_text="Vacío = se acuerda con la pyme."
    )
    orden_en_formulario = models.PositiveSmallIntegerField("orden en el formulario", default=0)
    disponible_al_postular = models.BooleanField("disponible al postular", default=True)

    class Meta:
        db_table = "planes_suscripcion"
        verbose_name = "plan de suscripción"
        verbose_name_plural = "planes de suscripción"
        ordering = ["orden_en_formulario", "nombre_plan"]

    def __str__(self):
        return f"{self.nombre_plan} · {self.nombre_comercial_plan}"

    @property
    def es_precio_a_medida(self):
        return self.precio_mensual_pesos is None

    @property
    def lista_beneficios(self):
        return [linea.strip() for linea in self.beneficios_plan.splitlines() if linea.strip()]


class PoliticaCancelacion(models.Model):
    id_politica_cancelacion = models.AutoField(primary_key=True)
    nombre_politica = models.CharField("política", max_length=30, unique=True)
    detalle_reembolso = models.TextField("detalle del reembolso")
    politica_activa = models.BooleanField("activa", default=True)

    class Meta:
        db_table = "politicas_cancelacion"
        verbose_name = "política de cancelación"
        verbose_name_plural = "políticas de cancelación"
        ordering = ["id_politica_cancelacion"]

    def __str__(self):
        return self.nombre_politica

    def porcentaje_para(self, horas_de_anticipacion):
        """Nombre que usa el código del equipo B (reservas/reglas.py)."""
        return self.porcentaje_devolucion_para(horas_de_anticipacion)

    def porcentaje_devolucion_para(self, horas_de_anticipacion):
        """Cuánto se devuelve si se cancela con esas horas de anticipación.

        Se usa el tramo con más horas que la cancelación alcance a cumplir.
        Ejemplo (Moderada): 120 h = 100 %, 24 h = 50 %, 0 h = 0 %.
        Si se cancela 30 horas antes, cumple el tramo de 24 h, devuelve 50.
        """
        tramo = (
            self.tramos.filter(horas_minimas_anticipacion__lte=horas_de_anticipacion)
            .order_by("-horas_minimas_anticipacion")
            .first()
        )
        return tramo.porcentaje_devolucion if tramo else 0


class TramoPoliticaCancelacion(models.Model):
    id_tramo = models.AutoField(primary_key=True)
    # El campo se llama "politica_cancelacion" en Python, y su columna "id_politica_cancelacion"
    politica_cancelacion = models.ForeignKey(
        PoliticaCancelacion,
        on_delete=models.CASCADE,
        db_column="id_politica_cancelacion",
        related_name="tramos",
        verbose_name="política",
    )
    horas_minimas_anticipacion = models.PositiveIntegerField("desde cuántas horas antes")
    porcentaje_devolucion = models.PositiveSmallIntegerField(
        "porcentaje de devolución",
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    class Meta:
        db_table = "tramos_politica_cancelacion"
        verbose_name = "tramo de política de cancelación"
        verbose_name_plural = "tramos de política de cancelación"
        ordering = ["politica_cancelacion", "-horas_minimas_anticipacion"]
        constraints = [
            models.UniqueConstraint(
                fields=["politica_cancelacion", "horas_minimas_anticipacion"],
                name="tramo_unico_por_politica",
            ),
        ]

    def __str__(self):
        return (
            f"{self.politica_cancelacion}: desde {self.horas_minimas_anticipacion} h, "
            f"{self.porcentaje_devolucion} %"
        )


class CriterioEvaluacion(models.Model):
    id_criterio_evaluacion = models.AutoField(primary_key=True)
    nombre_criterio = models.CharField("criterio", max_length=80, unique=True)
    descripcion_criterio = models.CharField("descripción", max_length=200, blank=True)
    orden_en_formulario = models.PositiveSmallIntegerField("orden en el formulario", default=0)
    criterio_activo = models.BooleanField("activo", default=True)

    class Meta:
        db_table = "criterios_evaluacion"
        verbose_name = "criterio de evaluación"
        verbose_name_plural = "criterios de evaluación"
        ordering = ["orden_en_formulario", "nombre_criterio"]

    def __str__(self):
        return self.nombre_criterio
