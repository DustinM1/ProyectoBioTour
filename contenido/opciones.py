from django.db import models


class TipoDescuento(models.TextChoices):
    PORCENTAJE = "porcentaje", "Porcentaje"
    MONTO_FIJO = "monto_fijo", "Monto fijo"


class PublicoDeTerminos(models.TextChoices):
    VIAJEROS = "viajeros", "Viajeros"
    PRESTADORES = "prestadores", "Prestadores"
