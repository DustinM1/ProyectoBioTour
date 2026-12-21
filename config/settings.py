"""
Configuración de BioTour.

Este archivo lo crea Django con "startproject" y nosotros lo ajustamos.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Carpeta raíz del proyecto (donde está manage.py)
BASE_DIR = Path(__file__).resolve().parent.parent

# Lee el archivo .env y deja sus valores disponibles en os.environ.
# El .env no se sube a GitHub, porque tiene contraseñas.
load_dotenv(BASE_DIR / ".env")

# Clave secreta. Viene del .env
# Se aceptan los nombres del .env de los dos equipos (DJANGO_SECRET_KEY o SECRET_KEY, etc.)
def variable(nombre_a, nombre_b, por_defecto=None):
    valor = os.environ.get(nombre_a) or os.environ.get(nombre_b)
    if valor is None and por_defecto is None:
        raise KeyError(f"Falta {nombre_a} en el archivo .env")
    return valor if valor is not None else por_defecto


SECRET_KEY = variable("DJANGO_SECRET_KEY", "SECRET_KEY")

# Modo desarrollo. En el .env se escribe "True" o "False"
DEBUG = variable("DJANGO_DEBUG", "DEBUG", "False") == "True"

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]


# Aplicaciones instaladas. Primero las de Django, después las nuestras
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # Nuestras apps
    "catalogos",
    "cuentas",
    "postulaciones",
    "portal",
    "panel",
    "contenido",
    "pagos",
    # Apps del equipo B (docs/UNION.md)
    "fichas",
    "reservas",
    "gestion",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Nuestro: reservas sin comprobante, suspensiones y sanciones que terminan solas
    "config.tareas.TareasProgramadasMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Carpeta de plantillas compartidas (base.html, inicio de sesión)
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # Nuestro: avisa si falta aceptar una versión nueva de los términos
                "contenido.context_processors.terminos_por_aceptar",
                # Del equipo B: datos del botón de ayuda
                "portal.context_processors.datos_generales",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# Base de datos MySQL. Los datos de conexión vienen del .env
DATABASES_MYSQL = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": variable("DB_NOMBRE", "DB_NAME", "biotour"),
        "USER": variable("DB_USUARIO", "DB_USER", "biotour_app"),
        # Con DB_MOTOR=sqlite no se usa MySQL, así que la contraseña puede faltar
        "PASSWORD": variable("DB_CONTRASENA", "DB_PASSWORD", "" if os.environ.get("DB_MOTOR") == "sqlite" else None),
        "HOST": variable("DB_SERVIDOR", "DB_HOST", "127.0.0.1"),
        "PORT": variable("DB_PUERTO", "DB_PORT", "3306"),
        "OPTIONS": {
            # utf8mb4 guarda tildes, ñ y emojis sin problemas
            "charset": "utf8mb4",
            # Modo estricto: MySQL rechaza datos inválidos en vez de cortarlos
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
        # Base de datos que se crea y se borra sola al correr las pruebas
        "TEST": {
            "NAME": os.environ.get("DB_NOMBRE_PRUEBAS", "test_biotour"),
            "CHARSET": "utf8mb4",
            "COLLATION": "utf8mb4_unicode_ci",
        },
    }
}

# Opción para probar rápido sin MySQL: en el .env, DB_MOTOR=sqlite
# La base oficial del proyecto es MySQL; SQLite es solo para pruebas locales.
if os.environ.get("DB_MOTOR") == "sqlite":
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db_pruebas.sqlite3"}}
else:
    DATABASES = DATABASES_MYSQL


# Nuestro propio modelo de usuario (tabla usuarios).
# Se define ANTES de la primera migración. Cambiarlo después es muy difícil.
AUTH_USER_MODEL = "cuentas.Usuario"

# Adónde ir para iniciar sesión, y adónde volver después de entrar o salir
LOGIN_URL = "cuentas:ingresar"
# Después de ingresar, cada rol va a su pantalla (vista del equipo B)
LOGIN_REDIRECT_URL = "cuentas:despues_de_ingresar"
LOGOUT_REDIRECT_URL = "portal:inicio"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# Idioma y hora de Chile
LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True


STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]  # CSS y JS accesibles del equipo B
STATIC_ROOT = BASE_DIR / "staticfiles"
USE_THOUSAND_SEPARATOR = True
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14
DATA_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024

# Botón "¿Necesitas ayuda?" (del equipo B)
BIOTOUR_WHATSAPP_AYUDA = os.environ.get("BIOTOUR_WHATSAPP_AYUDA", "56900000000")
BIOTOUR_TELEFONO_AYUDA = os.environ.get("BIOTOUR_TELEFONO_AYUDA", "+56 9 0000 0000")

# Plazos de las reservas. El plazo para subir el comprobante (24 horas) y la tasa de IVA (19 %) están en la tabla
# configuracion_reservas (v11) y los cambia la administradora en Panel > Pymes > Reservas y publicidad.
BIOTOUR_DIAS_PARA_EVALUAR = int(os.environ.get("BIOTOUR_DIAS_PARA_EVALUAR", "30"))

# Bloqueo después de intentos fallidos al ingresar (equipo B): 5 intentos malos con el mismo correo = 15 minutos.
# Los intentos se cuentan en la caché. En producción, con varios procesos de Gunicorn, usar una caché compartida
# (por ejemplo CACHE_BACKEND=django.core.cache.backends.db.DatabaseCache, CACHE_LOCATION=cache_biotour
# y luego python manage.py createcachetable). Sin variables, se usa la memoria (sirve para desarrollo).
BIOTOUR_MAX_INTENTOS_INGRESO = int(os.environ.get("BIOTOUR_MAX_INTENTOS_INGRESO", "5"))
BIOTOUR_SEGUNDOS_BLOQUEO_INGRESO = int(os.environ.get("BIOTOUR_SEGUNDOS_BLOQUEO_INGRESO", str(15 * 60)))
CACHES = {
    "default": {
        "BACKEND": os.environ.get("CACHE_BACKEND") or "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": os.environ.get("CACHE_LOCATION") or "biotour",
    }
}
# Feriados que se deciden cada año, como elecciones (equipo B, plazos en días hábiles): AAAA-MM-DD separados por coma.
# Los móviles por ley y el solsticio (Pueblos Indígenas) ya se calculan solos en reservas/plazos.py.
# Feriados que cambian de fecha (equipo B, plazos de devolución en días hábiles): AAAA-MM-DD separados por coma
BIOTOUR_FERIADOS_EXTRA = [f for f in os.environ.get("BIOTOUR_FERIADOS_EXTRA", "").split(",") if f.strip()]
# Suspensión automática por baja calificación (términos para prestadores, punto 16): por prestador,
# promedio real menor a 3,0 con al menos 5 evaluaciones verificadas. Seguimiento de 90 días al reincorporarse (17.1)
BIOTOUR_CALIFICACION_MINIMA = float(os.environ.get("BIOTOUR_CALIFICACION_MINIMA", "3.0"))
BIOTOUR_EVALUACIONES_MINIMAS = int(os.environ.get("BIOTOUR_EVALUACIONES_MINIMAS", "5"))
# Días después de la salida en que se manda el recordatorio para evaluar (equipo B)
BIOTOUR_DIAS_RECORDATORIO_EVALUACION = int(os.environ.get("BIOTOUR_DIAS_RECORDATORIO_EVALUACION", "3"))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Archivos que suben las personas (documentos, comprobantes, fotos)
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Correo. PROVISORIO: en modo "consola" los correos se muestran en la terminal y no se envían
EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = "BioTour <no-responder@ejemplo.cl>"

# --- Mercado Pago (cobro de los planes) ---
# Como en el prototipo del profesor: "demo" simula el pago sin conectarse;
# "test" usa el ambiente de prueba de Mercado Pago. Nunca se cobra de verdad.
MP_MODE = os.environ.get("MP_MODE", "demo")
if MP_MODE not in ("demo", "test"):
    raise ValueError("MP_MODE solo puede ser demo o test.")
MP_ACCESS_TOKEN = os.environ.get("MP_ACCESS_TOKEN", "")  # Nunca se sube a GitHub
MP_TEST_USER_ID = os.environ.get("MP_TEST_USER_ID", "")
MP_WEBHOOK_SECRET = os.environ.get("MP_WEBHOOK_SECRET", "")
# Dirección pública (https) solo si se usa el aviso automático de Mercado Pago. Vacía en local
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
if PUBLIC_BASE_URL:
    from urllib.parse import urlparse

    ALLOWED_HOSTS.append(urlparse(PUBLIC_BASE_URL).hostname)
    CSRF_TRUSTED_ORIGINS = [PUBLIC_BASE_URL]
# Dirección que va en los correos (enlaces para crear contraseña o renovar)
PORTAL_BASE_URL = os.environ.get("PORTAL_BASE_URL", PUBLIC_BASE_URL or "http://127.0.0.1:8000").rstrip("/")


# ---------------------------------------------------------------------------
# Producción con HTTPS (equipo B): en el .env del servidor se pone HTTPS=True.
# En el computador de desarrollo queda en False, porque runserver no usa HTTPS.
# ---------------------------------------------------------------------------
if os.environ.get("HTTPS", "False") == "True":
    SECURE_SSL_REDIRECT = True                          # todo http:// pasa a https://
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True   # las cookies solo viajan cifradas
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30             # el navegador recuerda usar HTTPS por 30 días
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")   # detrás de Nginx u otro proxy

# ---------------------------------------------------------------------------
# Registro de errores (equipo B): logs/biotour.log, máximo 5 archivos de 1 MB.
# Guarda los errores de las páginas, los avisos de seguridad y los correos o tareas que fallan.
# ---------------------------------------------------------------------------
CARPETA_LOGS = BASE_DIR / "logs"
CARPETA_LOGS.mkdir(exist_ok=True)
_registro_normal = {"handlers": ["consola", "archivo"], "level": "WARNING", "propagate": False}
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {
        "consola": {"class": "logging.StreamHandler", "formatter": "simple"},
        "archivo": {
            "class": "logging.handlers.RotatingFileHandler", "filename": CARPETA_LOGS / "biotour.log",
            "maxBytes": 1024 * 1024, "backupCount": 5, "encoding": "utf-8", "formatter": "simple", "level": "WARNING",
        },
    },
    "loggers": {
        "django.request": dict(_registro_normal),
        "django.security": dict(_registro_normal),
        "config.tareas": dict(_registro_normal),   # tareas programadas que fallan
        "cuentas": dict(_registro_normal),         # correos de avisos y de verificación que no salen
        "reservas": dict(_registro_normal),        # vouchers y recordatorios que no salen
    },
}
if "test" in sys.argv:  # en las pruebas no se registran los 403 y 404 que se provocan a propósito
    LOGGING["handlers"] = {"nulo": {"class": "logging.NullHandler"}}
    for _registro in LOGGING["loggers"].values():
        _registro["handlers"] = ["nulo"]
