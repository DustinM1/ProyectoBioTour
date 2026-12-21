from django.contrib import admin

from .models import AceptacionTerminos, Anuncio, Banner, CampanaDescuento, VersionTerminos


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ["__str__", "fecha_hora_inicio_banner", "fecha_hora_fin_banner", "orden_en_carrusel", "banner_activo"]


@admin.register(CampanaDescuento)
class CampanaDescuentoAdmin(admin.ModelAdmin):
    list_display = ["nombre_campana", "tipo_descuento", "valor_descuento", "fecha_hora_inicio_campana", "fecha_hora_fin_campana", "campana_activa"]


@admin.register(Anuncio)
class AnuncioAdmin(admin.ModelAdmin):
    list_display = ["titulo_anuncio", "campana_descuento", "fecha_hora_inicio_anuncio", "fecha_hora_fin_anuncio", "anuncio_activo"]


@admin.register(VersionTerminos)
class VersionTerminosAdmin(admin.ModelAdmin):
    list_display = ["publico_de_terminos", "numero_version", "fecha_hora_vigencia_terminos", "pedir_nueva_aceptacion"]


@admin.register(AceptacionTerminos)
class AceptacionTerminosAdmin(admin.ModelAdmin):
    list_display = ["usuario", "version_terminos", "fecha_hora_aceptacion"]

    def has_change_permission(self, request, obj=None):
        return False  # Una aceptación no se modifica
