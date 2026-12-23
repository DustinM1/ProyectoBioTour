from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from .opciones import PublicoDeTerminos, TipoDescuento


def revisar_inicio_y_fin(inicio, fin, campo_fin):
    if inicio and fin and fin < inicio:
        raise ValidationError({campo_fin: "El fin no puede ser anterior al inicio."})


class Banner(models.Model):
    id_banner = models.AutoField(primary_key=True)
    imagen_banner = models.ImageField("imagen", upload_to="banners/", max_length=255)
    titulo_banner = models.CharField("título", max_length=120, blank=True)
    texto_banner = models.CharField("texto", max_length=255, blank=True)
    fecha_hora_inicio_banner = models.DateTimeField("desde", null=True, blank=True)
    fecha_hora_fin_banner = models.DateTimeField("hasta", null=True, blank=True)
    orden_en_carrusel = models.PositiveSmallIntegerField("orden en el carrusel", default=0)
    banner_activo = models.BooleanField("activo", default=True)
    administradora = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        db_column="id_administradora",
        related_name="+",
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
    def vigente_para(cls, lugar, monto=None):
        ahora = timezone.now()
        campanas = list(cls.objects.filter(
            campana_activa=True, fecha_hora_inicio_campana__lte=ahora, fecha_hora_fin_campana__gt=ahora,
            lugares_en_campana__lugar=lugar,
            lugares_en_campana__estado_participacion="aceptada",
        ))
        if not campanas:
            return None
        if monto is not None:
            return max(campanas, key=lambda c: c.descuento_sobre(monto))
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
        return (
            cls.objects.filter(publico_de_terminos=publico, fecha_hora_vigencia_terminos__lte=timezone.now())
            .order_by("-fecha_hora_vigencia_terminos")
            .first()
        )


class AceptacionTerminos(models.Model):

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


class DatosBioTour(models.Model):

    id_datos_biotour = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    telefono_biotour = models.CharField("teléfono", max_length=30, blank=True, help_text="Como se debe ver. Ej.: +56 9 1234 5678")
    whatsapp_biotour = models.CharField(
        "WhatsApp", max_length=20, blank=True,
        help_text="Solo números, con el 56 adelante y sin el +. Ej.: 56912345678",
        validators=[RegexValidator(r"^\d{8,15}$", "Escribe solo números, con el 56 adelante. Ej.: 56912345678")],
    )
    correo_biotour = models.EmailField("correo", blank=True)
    sitio_web_biotour = models.URLField("página web", blank=True, help_text="La dirección completa. Ej.: https://www.biotour.cl")
    instagram_biotour = models.URLField("Instagram", blank=True, help_text="El enlace al perfil. Ej.: https://www.instagram.com/biotour")
    facebook_biotour = models.URLField("Facebook", blank=True)
    tiktok_biotour = models.URLField("TikTok", blank=True)
    youtube_biotour = models.URLField("YouTube", blank=True)
    fecha_hora_actualizacion_datos = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "datos_biotour"
        verbose_name = "datos de BioTour"
        verbose_name_plural = "datos de BioTour"

    def __str__(self):
        return "Datos de BioTour"

    @classmethod
    def obtener(cls):
        datos, _ = cls.objects.get_or_create(pk=1)
        return datos

    @property
    def redes(self):
        return [(nombre, url) for nombre, url in (
            ("Página web", self.sitio_web_biotour), ("Instagram", self.instagram_biotour), ("Facebook", self.facebook_biotour),
            ("TikTok", self.tiktok_biotour), ("YouTube", self.youtube_biotour),
        ) if url]
