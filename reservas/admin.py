from django.conf import settings
from django.contrib import admin

from .models import CalificacionPorCriterio, Evaluacion, Reserva, ServicioComplementarioDeLaReserva


class AdicionalInline(admin.TabularInline):
    model = ServicioComplementarioDeLaReserva
    extra = 0


class ReservaAdmin(admin.ModelAdmin):
    list_display = ('codigo_reserva', 'lugar', 'modalidad', 'viajero', 'fecha_llegada', 'fecha_actividad',
                    'precio_total_pesos', 'medio_pago_reserva', 'estado_reserva')
    list_filter = ('estado_reserva', 'medio_pago_reserva', 'lugar')
    search_fields = ('codigo_reserva', 'viajero__nombre_viajero', 'viajero__usuario__correo_usuario')
    readonly_fields = ('codigo_reserva',)
    inlines = [AdicionalInline]


class CalificacionInline(admin.TabularInline):
    model = CalificacionPorCriterio
    extra = 0


@admin.register(Evaluacion)
class EvaluacionAdmin(admin.ModelAdmin):
    list_display = ('reserva', 'tipo_evaluacion', 'estrellas_generales', 'estado_evaluacion', 'fecha_hora_evaluacion')
    list_filter = ('estado_evaluacion', 'tipo_evaluacion', 'estado_respuesta_emprendedor')
    inlines = [CalificacionInline]


if settings.DEBUG:
    admin.site.register(Reserva, ReservaAdmin)
