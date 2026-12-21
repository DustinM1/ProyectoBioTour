"""Contenido que publica BioTour (base de datos v6).

banners_portada, campanas_descuento, anuncios_carrusel,
versiones_terminos y aceptaciones_terminos.

lugares_en_campana y cupones quedan para después, porque apuntan a tablas
del equipo aliado (lugares_turisticos y unidades_reservables).
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from .opciones import PublicoDeTerminos, TipoDescuento


def revisar_inicio_y_fin(inicio, fin, campo_fin):
    """Regla general 3 de la v6: el fin no puede ser anterior al inicio."""
    if inicio and fin and fin < inicio:
        raise ValidationError({campo_fin: "El fin no puede ser anterior al inicio."})


class Banner(models.Model):
    id_banner = models.AutoField(primary_key=True)
    imagen_banner = models.ImageField("imagen", upload_to="banners/", max_length=255)
    titulo_banner = models.CharField("título", max_length=120, blank=True)
    texto_banner = models.CharField("texto", max_length=255, blank=True)
    # Vacío = desde ya / sin fin
    fecha_hora_inicio_banner = models.DateTimeField("desde", null=True, blank=True)
    fecha_hora_fin_banner = models.DateTimeField("hasta", null=True, blank=True)
    orden_en_carrusel = models.PositiveSmallIntegerField("orden en el carrusel", default=0)
    banner_activo = models.BooleanField("activo", default=True)
    administradora = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        db_column="id_administradora",
        related_name="+",  # "+" = sin relación de vuelta desde el usuario
    )

    class Meta:
        db_table = "banners_portada"
        verbose_name = "banner de portada"
        verbose_name_plural = "banners de portada"
        ordering = ["orden_en_carrusel", "id_banner"]
        indexes = [
            models.Index(
                fields=["banner_activo", "fecha_hora_inicio_banner", "fecha_hora_fin_banner"],
                name="banner_vigencia_idx",
            ),
        ]

    def __str__(self):
        return self.titulo_banner or f"Banner {self.pk}"

    def clean(self):
        revisar_inicio_y_fin(self.fecha_hora_inicio_banner, self.fecha_hora_fin_banner, "fecha_hora_fin_banner")

    @classmethod
    def vigentes(cls):
        """Los que se ven ahora en el portal (regla general 5)."""
        ahora = timezone.now()
        return cls.objects.filter(
            Q(fecha_hora_inicio_banner__isnull=True) | Q(fecha_hora_inicio_banner__lte=ahora),
            Q(fecha_hora_fin_banner__isnull=True) | Q(fecha_hora_fin_banner__gt=ahora),
            banner_activo=True,
        )


class CampanaDescuento(models.Model):
    id_campana_descuento = models.AutoField(primary_key=True)
    nombre_campana = models.CharField("campaña", max_length=120)
    tipo_descuento = models.CharField("tipo de descuento", max_length=20, choices=TipoDescuento.choices)
    valor_descuento = models.PositiveIntegerField(
        "valor del descuento", validators=[MinValueValidator(1)], help_text="Ej.: 25 si es 25 %."
    )
    fecha_hora_inicio_campana = models.DateTimeField("desde")
    fecha_hora_fin_campana = models.DateTimeField("hasta")
    campana_activa = models.BooleanField("activa", default=True)
    administradora = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, db_column="id_administradora", related_name="+"
    )

    class Meta:
        db_table = "campanas_descuento"
        verbose_name = "campaña de descuento"
        verbose_name_plural = "campañas de descuento"
        ordering = ["-fecha_hora_inicio_campana"]

    def __str__(self):
        return self.nombre_campana

    def clean(self):
        revisar_inicio_y_fin(self.fecha_hora_inicio_campana, self.fecha_hora_fin_campana, "fecha_hora_fin_campana")
        if self.tipo_descuento == TipoDescuento.PORCENTAJE and self.valor_descuento and self.valor_descuento > 100:
            raise ValidationError({"valor_descuento": "Un porcentaje no puede ser mayor que 100."})

    @classmethod
    def vigente_para(cls, lugar):
        """La campaña vigente de un lugar (la de mayor descuento si hay varias), o None."""
        ahora = timezone.now()
        campanas = list(cls.objects.filter(
            campana_activa=True, fecha_hora_inicio_campana__lte=ahora, fecha_hora_fin_campana__gte=ahora,
            lugares_en_campana__lugar=lugar,
            lugares_en_campana__estado_participacion="aceptada",  # equipo B: solo si la pyme aceptó
        ))
        if not campanas:
            return None
        return max(campanas, key=lambda c: (c.tipo_descuento == TipoDescuento.PORCENTAJE, c.valor_descuento))

    def descuento_sobre(self, monto):
        if self.tipo_descuento == TipoDescuento.PORCENTAJE:
            return min(monto, monto * self.valor_descuento // 100)
        return min(monto, self.valor_descuento)

    @property
    def etiqueta(self):
        return f"−{self.valor_descuento} %" if self.tipo_descuento == TipoDescuento.PORCENTAJE else f"−${self.valor_descuento:,}".replace(",", ".")

    @property
    def esta_vigente(self):
        ahora = timezone.now()
        return self.campana_activa and self.fecha_hora_inicio_campana <= ahora < self.fecha_hora_fin_campana


class Anuncio(models.Model):
    id_anuncio = models.AutoField(primary_key=True)
    titulo_anuncio = models.CharField("título", max_length=120)
    texto_anuncio = models.CharField("texto", max_length=255, blank=True)
    imagen_anuncio = models.ImageField("imagen", upload_to="anuncios/", max_length=255)
    enlace_boton_anuncio = models.CharField("enlace del botón", max_length=255, blank=True)
    campana_descuento = models.ForeignKey(
        CampanaDescuento,
        on_delete=models.PROTECT,
        db_column="id_campana_descuento",
        null=True,
        blank=True,
        verbose_name="campaña",
        help_text="Si es de una campaña, el botón lleva a sus lugares.",
    )
    fecha_hora_inicio_anuncio = models.DateTimeField("desde", default=timezone.now)
    fecha_hora_fin_anuncio = models.DateTimeField("hasta", null=True, blank=True)
    orden_en_carrusel = models.PositiveSmallIntegerField("orden en el carrusel", default=0)
    anuncio_activo = models.BooleanField("activo", default=True)
    administradora = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, db_column="id_administradora", related_name="+"
    )

    class Meta:
        db_table = "anuncios_carrusel"
        verbose_name = "anuncio del carrusel"
        verbose_name_plural = "anuncios del carrusel"
        ordering = ["orden_en_carrusel", "id_anuncio"]

    def __str__(self):
        return self.titulo_anuncio

    def clean(self):
        revisar_inicio_y_fin(self.fecha_hora_inicio_anuncio, self.fecha_hora_fin_anuncio, "fecha_hora_fin_anuncio")

    @classmethod
    def vigentes(cls):
        ahora = timezone.now()
        return cls.objects.filter(
            Q(fecha_hora_fin_anuncio__isnull=True) | Q(fecha_hora_fin_anuncio__gt=ahora),
            anuncio_activo=True,
            fecha_hora_inicio_anuncio__lte=ahora,
        )


class VersionTerminos(models.Model):
    id_version_terminos = models.AutoField(primary_key=True)
    publico_de_terminos = models.CharField("para", max_length=20, choices=PublicoDeTerminos.choices)
    numero_version = models.CharField("versión", max_length=10, help_text="Ej.: 1.0, 1.1")
    archivo_pdf_terminos = models.FileField(
        "archivo PDF",
        upload_to="terminos/",
        max_length=255,
        validators=[FileExtensionValidator(["pdf"], message="Solo se acepta un PDF.")],
    )
    fecha_hora_vigencia_terminos = models.DateTimeField("rige desde")
    pedir_nueva_aceptacion = models.BooleanField(
        "pedir nueva aceptación",
        default=True,
        help_text="Si está marcado, quienes tengan cuenta deben aceptar esta versión.",
    )
    administradora = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, db_column="id_administradora", related_name="+"
    )

    class Meta:
        db_table = "versiones_terminos"
        verbose_name = "versión de términos"
        verbose_name_plural = "versiones de términos"
        ordering = ["publico_de_terminos", "-fecha_hora_vigencia_terminos"]
        constraints = [
            models.UniqueConstraint(
                fields=["publico_de_terminos", "numero_version"], name="version_unica_por_publico"
            ),
        ]

    def __str__(self):
        return f"Términos para {self.get_publico_de_terminos_display().lower()} v{self.numero_version}"

    @classmethod
    def vigente(cls, publico):
        """La versión que rige hoy para ese público (la última que ya empezó)."""
        return (
            cls.objects.filter(publico_de_terminos=publico, fecha_hora_vigencia_terminos__lte=timezone.now())
            .order_by("-fecha_hora_vigencia_terminos")
            .first()
        )


class AceptacionTerminos(models.Model):
    """Quién aceptó qué versión y cuándo.

    Igual que las otras tablas de pareja, lleva una columna id propia (docs/DECISIONES.md, punto 1).
    """

    id_aceptacion_terminos = models.AutoField(primary_key=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, db_column="id_usuario", related_name="aceptaciones_terminos"
    )
    version_terminos = models.ForeignKey(
        VersionTerminos, on_delete=models.PROTECT, db_column="id_version_terminos", related_name="aceptaciones"
    )
    fecha_hora_aceptacion = models.DateTimeField("aceptó", default=timezone.now)

    class Meta:
        db_table = "aceptaciones_terminos"
        verbose_name = "aceptación de términos"
        verbose_name_plural = "aceptaciones de términos"
        constraints = [
            models.UniqueConstraint(fields=["usuario", "version_terminos"], name="aceptacion_unica_por_version"),
        ]

    def __str__(self):
        return f"{self.usuario} · {self.version_terminos}"
