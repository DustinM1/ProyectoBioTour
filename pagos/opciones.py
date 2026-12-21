from django.db import models


class TipoCuota(models.TextChoices):
    MENSUALIDAD = "mensualidad", "Mensualidad"
    ASCENSO_PLAN = "ascenso_plan", "Cambio de plan (ascenso)"


class ModoPagoMercadoPago(models.TextChoices):
    DEMO = "demo", "Simulación local"
    TEST = "test", "Ambiente de prueba de Mercado Pago"


class TipoCambioPlan(models.TextChoices):
    ASCENSO = "ascenso", "Ascenso"
    DESCENSO = "descenso", "Descenso"


class EstadoCambioPlan(models.TextChoices):
    PENDIENTE_PAGO = "pendiente_pago", "Pendiente de pago"
    PROGRAMADO = "programado", "Programado"
    APLICADO = "aplicado", "Aplicado"
    CANCELADO = "cancelado", "Cancelado"
