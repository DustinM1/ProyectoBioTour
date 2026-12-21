"""
Administración de las tablas de gestion (hechas por el equipo B).
Las demás tablas de gestión están en las apps del equipo A (contenido, cuentas, panel, pagos).
"""
from django.contrib import admin

from .models import ArchivoSolicitudReincorporacion, Aviso, Cupon, LugarEnCampana, SancionDeLugar, SolicitudReincorporacion


@admin.register(SancionDeLugar)
class SancionDeLugarAdmin(admin.ModelAdmin):
    list_display = ('lugar', 'tipo_sancion', 'fecha_hora_inicio_sancion', 'fecha_hora_fin_sancion')
    list_filter = ('tipo_sancion',)


class ArchivoSolicitudInline(admin.TabularInline):
    model = ArchivoSolicitudReincorporacion
    extra = 0


@admin.register(SolicitudReincorporacion)
class SolicitudReincorporacionAdmin(admin.ModelAdmin):
    list_display = ('sancion', 'estado_solicitud', 'fecha_hora_solicitud_reincorporacion', 'fecha_limite_respuesta')
    inlines = [ArchivoSolicitudInline]


@admin.register(LugarEnCampana)
class LugarEnCampanaAdmin(admin.ModelAdmin):
    list_display = ('campana_descuento', 'lugar')


@admin.register(Cupon)
class CuponAdmin(admin.ModelAdmin):
    list_display = ('codigo_cupon', 'tipo_descuento', 'valor_descuento', 'alcance_cupon', 'cupon_activo')


admin.site.register(Aviso)
