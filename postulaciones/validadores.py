from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

EXTENSIONES_PERMITIDAS = ["pdf", "jpg", "jpeg", "png"]
TAMANO_MAXIMO_MB = 5

validar_extension_documento = FileExtensionValidator(
    allowed_extensions=EXTENSIONES_PERMITIDAS,
    message="Solo se aceptan archivos PDF, JPG o PNG.",
)


def validar_tamano_documento(archivo):
    if archivo.size > TAMANO_MAXIMO_MB * 1024 * 1024:
        raise ValidationError(f"El archivo no puede pesar más de {TAMANO_MAXIMO_MB} MB.")


def validar_contenido_documento(archivo):
    from config.archivos_privados import tipo_real
    inicio = archivo.read(16)
    archivo.seek(0)
    if tipo_real(inicio) not in ("pdf", "jpg", "png"):
        raise ValidationError("Ese archivo no parece un PDF, JPG o PNG de verdad. Sube el documento original.")
