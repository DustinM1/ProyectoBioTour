from django.contrib import admin

from .models import (
    Categoria,
    Comodidad,
    Comuna,
    CriterioEvaluacion,
    PlanSuscripcion,
    PoliticaCancelacion,
    TipoServicio,
    TramoPoliticaCancelacion,
)


@admin.register(Comuna)
class ComunaAdmin(admin.ModelAdmin):
    list_display = ["nombre_comuna", "comuna_activa"]


@admin.register(TipoServicio)
class TipoServicioAdmin(admin.ModelAdmin):
    list_display = ["nombre_tipo_servicio", "grupo_tipo_servicio", "tipo_servicio_activo"]
    list_filter = ["grupo_tipo_servicio", "tipo_servicio_activo"]


@admin.register(Comodidad)
class ComodidadAdmin(admin.ModelAdmin):
    list_display = ["nombre_comodidad", "comodidad_activa"]


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre_categoria", "categoria_activa"]


@admin.register(PlanSuscripcion)
class PlanSuscripcionAdmin(admin.ModelAdmin):
    list_display = [
        "nombre_plan",
        "nombre_comercial_plan",
        "codigo_plan",
        "precio_mensual_pesos",
        "videos_mensuales_incluidos",
        "disponible_al_postular",
    ]


class TramoEnLinea(admin.TabularInline):
    model = TramoPoliticaCancelacion
    extra = 0


@admin.register(PoliticaCancelacion)
class PoliticaCancelacionAdmin(admin.ModelAdmin):
    list_display = ["nombre_politica", "politica_activa"]
    inlines = [TramoEnLinea]


@admin.register(CriterioEvaluacion)
class CriterioEvaluacionAdmin(admin.ModelAdmin):
    list_display = ["nombre_criterio", "orden_en_formulario", "criterio_activo"]
