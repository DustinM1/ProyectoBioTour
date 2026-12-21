"""Conexión con Mercado Pago (Orders API, Checkout Pro).

Copiado de portal/mp.py del prototipo del profesor, con comentarios.
Solo funciona con cuentas y órdenes de PRUEBA (las órdenes empiezan con ORDTST).
El token nunca se guarda en la base de datos ni se muestra.
"""
import hashlib
import hmac
from decimal import Decimal, InvalidOperation
from urllib.parse import quote, urlparse

import requests

API = "https://api.mercadopago.com/v1/orders"


class ErrorMercadoPago(Exception):
    pass


def datos_orden(monto, referencia, concepto, retorno=""):
    """Lo que se envía para crear una orden. El monto va como texto, en pesos chilenos."""
    if not isinstance(monto, int) or monto <= 0:
        raise ErrorMercadoPago("Monto inválido.")
    datos = {
        "type": "online",
        "processing_mode": "manual",
        "total_amount": str(monto),
        "external_reference": str(referencia),
        "items": [{"title": concepto, "quantity": 1, "unit_price": str(monto)}],
    }
    if retorno:
        datos["config"] = {
            "online": {"success_url": retorno, "failure_url": retorno, "pending_url": retorno, "auto_return": "all"}
        }
    return datos


def _pedir(token, metodo, url, **opciones):
    if not token:
        raise ErrorMercadoPago("Configura MP_ACCESS_TOKEN de prueba en el archivo .env.")
    encabezados = {"Authorization": "Bearer " + token, "Accept": "application/json", **opciones.pop("headers", {})}
    try:
        respuesta = requests.request(metodo, url, headers=encabezados, timeout=20, allow_redirects=False, **opciones)
        if respuesta.status_code not in (200, 201):
            raise ErrorMercadoPago(f"Mercado Pago respondió HTTP {respuesta.status_code}.")
        datos = respuesta.json()
        if not isinstance(datos, dict):
            raise ErrorMercadoPago("Respuesta inesperada de Mercado Pago.")
        return datos
    except requests.RequestException as error:
        raise ErrorMercadoPago("No se pudo conectar con Mercado Pago. Reintenta sin cambiar la orden.") from error
    except ValueError as error:
        raise ErrorMercadoPago("Respuesta de Mercado Pago no válida.") from error


def _revisar_orden_de_prueba(datos, vendedor):
    if (
        not vendedor
        or str(datos.get("user_id")) != str(vendedor)
        or not str(datos.get("id", "")).startswith("ORDTST")
        or datos.get("currency") != "CLP"
    ):
        raise ErrorMercadoPago("La respuesta no corresponde a la cuenta de prueba chilena configurada.")


def crear_orden(token, vendedor, datos, clave_idempotencia):
    if not vendedor:
        raise ErrorMercadoPago("Configura MP_TEST_USER_ID con el User ID de la cuenta de prueba.")
    resultado = _pedir(token, "POST", API, json=datos, headers={"X-Idempotency-Key": str(clave_idempotencia)})
    _revisar_orden_de_prueba(resultado, vendedor)
    url = urlparse(resultado.get("checkout_url", ""))
    if url.scheme != "https" or url.hostname != "www.mercadopago.cl" or url.username or url.password:
        raise ErrorMercadoPago("Dirección de pago inesperada.")
    return resultado


def consultar_orden(token, vendedor, id_orden):
    if not id_orden.startswith("ORDTST"):
        raise ErrorMercadoPago("Solo se admiten órdenes de prueba.")
    resultado = _pedir(token, "GET", API + "/" + quote(id_orden, safe=""))
    _revisar_orden_de_prueba(resultado, vendedor)
    if resultado["id"] != id_orden:
        raise ErrorMercadoPago("Identificador de orden incorrecto.")
    return resultado


def esta_pagada(datos, id_orden, referencia, monto):
    """Regla 37: se acredita solo si TODO coincide. Volver de la página de pago no basta."""
    try:
        return (
            datos.get("id") == id_orden
            and datos.get("external_reference") == str(referencia)
            and datos.get("currency") == "CLP"
            and datos.get("status") == "processed"
            and datos.get("status_detail") == "accredited"
            and Decimal(str(datos.get("total_amount"))) == Decimal(monto)
            and Decimal(str(datos.get("total_paid_amount"))) == Decimal(monto)
        )
    except (InvalidOperation, ValueError, TypeError):
        return False


def firma_valida(secreto, firma, id_solicitud, id_dato):
    """Revisa que un aviso (webhook) venga de verdad de Mercado Pago."""
    if not all((secreto, firma, id_solicitud, id_dato)):
        return False
    partes = dict(parte.strip().split("=", 1) for parte in firma.split(",") if "=" in parte)
    if not partes.get("ts", "").isdigit() or not partes.get("v1"):
        return False
    mensaje = f"id:{id_dato.lower()};request-id:{id_solicitud};ts:{partes['ts']};"
    esperada = hmac.new(secreto.encode(), mensaje.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperada, partes["v1"])
