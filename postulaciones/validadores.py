"""Revisión de los archivos que sube la pyme."""
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

EXTENSIONES_PERMITIDAS = ["pdf", "jpg", "jpeg", "png"]
# PROVISORIO: tamaño máximo por confirmar con el grupo
TAMANO_MAXIMO_MB = 5

validar_extension_documento = FileExtensionValidator(
    allowed_extensions=EXTENSIONES_PERMITIDAS,
    message="Solo se aceptan archivos PDF, JPG o PNG.",
)


def validar_tamano_documento(archivo):
    if archivo.size > TAMANO_MAXIMO_MB * 1024 * 1024:
        raise ValidationError(f"El archivo no puede pesar más de {TAMANO_MAXIMO_MB} MB.")
