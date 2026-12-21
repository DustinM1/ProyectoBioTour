from django.contrib import admin

from .models import HistorialDeAccion


@admin.register(HistorialDeAccion)
class HistorialDeAccionAdmin(admin.ModelAdmin):
    """Solo lectura: el historial no se crea, no se cambia y no se borra a mano."""

    list_display = ["fecha_hora_accion", "usuario_que_actuo", "accion_realizada", "tabla_afectada", "id_fila_afectada"]
    list_filter = ["seccion_panel", "tabla_afectada"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
