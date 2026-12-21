from django.contrib import admin

from .models import DocumentoDelEmprendedor


# Los tipos de servicio y las comodidades se editan dentro de cada emprendedor.
# Los documentos también tienen su propia lista para revisarlos todos juntos.
@admin.register(DocumentoDelEmprendedor)
class DocumentoDelEmprendedorAdmin(admin.ModelAdmin):
    list_display = ["emprendedor", "tipo_documento", "fecha_hora_subida_documento"]
