from django.contrib import admin

from .models import (
    CategoriaDelLugar, FechaBloqueada, FotoDelLugar, LugarFavorito, LugarTuristico, ResenaGoogle,
    ServicioComplementario, ServicioComplementarioCompatible, ServicioRecreativo, UnidadReservable, VideoDelLugar,
)


class UnidadInline(admin.TabularInline):
    model = UnidadReservable
    extra = 0
    fields = ('nombre_unidad', 'tipo_servicio', 'tipo_ocupacion', 'capacidad_personas', 'precio_base_pesos', 'unidad_activa')


class ActividadInline(admin.TabularInline):
    model = ServicioRecreativo
    extra = 0
    fields = ('nombre_servicio_recreativo', 'tipo_servicio', 'capacidad_personas', 'duracion_minutos',
              'hora_inicio_operacion', 'hora_fin_operacion', 'precio_base_pesos', 'servicio_recreativo_activo')


class CategoriaInline(admin.TabularInline):
    model = CategoriaDelLugar
    extra = 0


class FotoInline(admin.TabularInline):
    model = FotoDelLugar
    extra = 0


@admin.register(LugarTuristico)
class LugarTuristicoAdmin(admin.ModelAdmin):
    list_display = ('nombre_lugar', 'emprendedor', 'comuna', 'estado_lugar', 'reservas_habilitadas', 'verificado_en_visita')
    list_filter = ('estado_lugar', 'reservas_habilitadas', 'comuna', 'verificado_en_visita')
    search_fields = ('nombre_lugar', 'emprendedor__nombre_emprendimiento')
    inlines = [CategoriaInline, UnidadInline, ActividadInline, FotoInline]
    # UNIÓN, regla 34 (base v11): la administradora no ve la cuenta bancaria de la pyme.
    exclude = ('banco_cuenta', 'tipo_cuenta_bancaria', 'numero_cuenta_bancaria',
               'titular_cuenta_bancaria', 'rut_titular_cuenta')


class CompatibleInline(admin.TabularInline):
    model = ServicioComplementarioCompatible
    extra = 0


@admin.register(ServicioComplementario)
class ServicioComplementarioAdmin(admin.ModelAdmin):
    list_display = ('nombre_servicio_complementario', 'lugar', 'es_adicional_pagado', 'precio_servicio_pesos',
                    'tipo_cobro_servicio', 'servicio_complementario_activo')
    list_filter = ('es_adicional_pagado', 'tipo_cobro_servicio', 'servicio_complementario_activo')
    inlines = [CompatibleInline]


@admin.register(UnidadReservable)
class UnidadReservableAdmin(admin.ModelAdmin):
    list_display = ('nombre_unidad', 'lugar', 'tipo_ocupacion', 'capacidad_personas', 'precio_base_pesos', 'unidad_activa')
    list_filter = ('tipo_ocupacion', 'unidad_activa')


@admin.register(ServicioRecreativo)
class ServicioRecreativoAdmin(admin.ModelAdmin):
    list_display = ('nombre_servicio_recreativo', 'lugar', 'capacidad_personas', 'duracion_minutos',
                    'hora_inicio_operacion', 'hora_fin_operacion', 'precio_base_pesos', 'servicio_recreativo_activo')


@admin.register(FechaBloqueada)
class FechaBloqueadaAdmin(admin.ModelAdmin):
    list_display = ('id_bloqueo', 'unidad_reservable', 'servicio_recreativo', 'fecha_inicio_bloqueo', 'fecha_fin_bloqueo', 'motivo_bloqueo')


admin.site.register(VideoDelLugar)
admin.site.register(ResenaGoogle)
admin.site.register(LugarFavorito)
admin.site.register(FotoDelLugar)
