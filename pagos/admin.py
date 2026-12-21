from django.contrib import admin

from .models import CambioPlan, ConfiguracionPlanes, CuotaSuscripcion, OrdenPagoMercadoPago, VideoProducido


@admin.register(ConfiguracionPlanes)
class ConfiguracionPlanesAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not ConfiguracionPlanes.objects.exists()  # Una sola fila

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CuotaSuscripcion)
class CuotaSuscripcionAdmin(admin.ModelAdmin):
    list_display = ["emprendedor", "concepto_cuota", "monto_cuota_pesos", "fecha_hora_vencimiento_cuota", "estado_cuota"]
    search_fields = ["emprendedor__nombre_emprendimiento", "referencia_cuota"]
    readonly_fields = ["referencia_cuota"]


@admin.register(OrdenPagoMercadoPago)
class OrdenPagoMercadoPagoAdmin(admin.ModelAdmin):
    list_display = ["cuota", "modo_pago_mercado_pago", "id_orden_mercado_pago", "estado_orden_mercado_pago"]
    readonly_fields = ["clave_idempotencia", "datos_solicitud_orden"]


@admin.register(CambioPlan)
class CambioPlanAdmin(admin.ModelAdmin):
    list_display = ["emprendedor", "tipo_cambio_plan", "plan_suscripcion_origen", "plan_suscripcion_destino", "estado_cambio_plan"]


@admin.register(VideoProducido)
class VideoProducidoAdmin(admin.ModelAdmin):
    list_display = ["emprendedor", "fecha_mes_video", "titulo_video_producido"]
