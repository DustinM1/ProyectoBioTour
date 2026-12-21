from django.contrib import admin

from .models import CategoriaDelViajero


@admin.register(CategoriaDelViajero)
class CategoriaDelViajeroAdmin(admin.ModelAdmin):
    list_display = ["viajero", "categoria"]
