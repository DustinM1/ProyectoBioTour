from django.core.exceptions import ValidationError


def calcular_digito_verificador(numero):
    suma = 0
    multiplicador = 2
    for digito in reversed(str(numero)):
        suma += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1
    resultado = 11 - (suma % 11)
    if resultado == 11:
        return "0"
    if resultado == 10:
        return "K"
    return str(resultado)


def normalizar_rut(rut):
    limpio = rut.replace(".", "").replace("-", "").replace(" ", "").upper()
    if len(limpio) < 2:
        raise ValidationError("Escribe el RUT completo, con su dígito verificador.")
    numero, digito = limpio[:-1], limpio[-1]
    if not numero.isdigit():
        raise ValidationError("El RUT solo puede tener números antes del guion.")
    if calcular_digito_verificador(numero) != digito:
        raise ValidationError("El RUT no es válido. Revisa el dígito verificador.")
    return f"{int(numero)}-{digito}"


def validar_rut(rut):
    normalizar_rut(rut)
