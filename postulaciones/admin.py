from django.contrib import admin

from .models import DocumentoDelEmprendedor


@admin.register(DocumentoDelEmprendedor)
class DocumentoDelEmprendedorAdmin(admin.ModelAdmin):
    list_display = ["emprendedor", "tipo_documento", "fecha_hora_subida_documento"]
