import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

def variable(nombre_a, nombre_b, por_defecto=None):
    valor = os.environ.get(nombre_a) or os.environ.get(nombre_b)
    if valor is None and por_defecto is None:
        raise KeyError(f"Falta {nombre_a} en el archivo .env")
    return valor if valor is not None else por_defecto


SECRET_KEY = variable("DJANGO_SECRET_KEY", "SECRET_KEY")

DEBUG = variable("DJANGO_DEBUG", "DEBUG", "False") == "True"

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
ALLOWED_HOSTS += [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h.strip()]


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "catalogos",
    "cuentas",
    "postulaciones",
    "portal",
    "panel",
    "contenido",
    "pagos",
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
    "config.tareas.TareasProgramadasMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "contenido.context_processors.terminos_por_aceptar",
                "portal.context_processors.datos_generales",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


DATABASES_MYSQL = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": variable("DB_NOMBRE", "DB_NAME", "biotour"),
        "USER": variable("DB_USUARIO", "DB_USER", "biotour_app"),
        "PASSWORD": variable("DB_CONTRASENA", "DB_PASSWORD", "" if os.environ.get("DB_MOTOR") == "sqlite" else None),
        "HOST": variable("DB_SERVIDOR", "DB_HOST", "127.0.0.1"),
        "PORT": variable("DB_PUERTO", "DB_PORT", "3306"),
        "OPTIONS": {
            "charset": "utf8mb4",
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
        "TEST": {
            "NAME": os.environ.get("DB_NOMBRE_PRUEBAS", "test_biotour"),
            "CHARSET": "utf8mb4",
            "COLLATION": "utf8mb4_unicode_ci",
        },
    }
}

if os.environ.get("DB_MOTOR") == "sqlite":
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db_pruebas.sqlite3"}}
else:
    DATABASES = DATABASES_MYSQL


AUTH_USER_MODEL = "cuentas.Usuario"

LOGIN_URL = "cuentas:ingresar"
LOGIN_REDIRECT_URL = "cuentas:despues_de_ingresar"
LOGOUT_REDIRECT_URL = "portal:inicio"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True


STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
USE_THOUSAND_SEPARATOR = True
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14
DATA_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024

BIOTOUR_WHATSAPP_AYUDA = os.environ.get("BIOTOUR_WHATSAPP_AYUDA", "")
BIOTOUR_TELEFONO_AYUDA = os.environ.get("BIOTOUR_TELEFONO_AYUDA", "")

BIOTOUR_DIAS_PARA_EVALUAR = int(os.environ.get("BIOTOUR_DIAS_PARA_EVALUAR", "30"))

BIOTOUR_CALIFICACION_AVISO = os.environ.get("BIOTOUR_CALIFICACION_AVISO", "3.5")

BIOTOUR_MAX_INTENTOS_INGRESO = int(os.environ.get("BIOTOUR_MAX_INTENTOS_INGRESO", "5"))
BIOTOUR_SEGUNDOS_BLOQUEO_INGRESO = int(os.environ.get("BIOTOUR_SEGUNDOS_BLOQUEO_INGRESO", str(15 * 60)))
BIOTOUR_ENCABEZADO_IP = os.environ.get("BIOTOUR_ENCABEZADO_IP", "")
CSRF_COOKIE_HTTPONLY = True
CACHES = {
    "default": {
        "BACKEND": os.environ.get("CACHE_BACKEND") or "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": os.environ.get("CACHE_LOCATION") or "biotour",
    }
}
BIOTOUR_FERIADOS_EXTRA = [f for f in os.environ.get("BIOTOUR_FERIADOS_EXTRA", "").split(",") if f.strip()]
BIOTOUR_DIAS_RECORDATORIO_EVALUACION = int(os.environ.get("BIOTOUR_DIAS_RECORDATORIO_EVALUACION", "3"))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "BioTour <no-responder@ejemplo.cl>")

MP_MODE = os.environ.get("MP_MODE", "demo")
if MP_MODE not in ("demo", "test"):
    raise ValueError("MP_MODE solo puede ser demo o test.")
MP_ACCESS_TOKEN = os.environ.get("MP_ACCESS_TOKEN", "")
MP_TEST_USER_ID = os.environ.get("MP_TEST_USER_ID", "")
MP_WEBHOOK_SECRET = os.environ.get("MP_WEBHOOK_SECRET", "")
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
if PUBLIC_BASE_URL:
    from urllib.parse import urlparse

    if not urlparse(PUBLIC_BASE_URL).hostname:
        raise ValueError("PUBLIC_BASE_URL tiene que empezar con https:// (por ejemplo, https://biotour.cl).")
    ALLOWED_HOSTS.append(urlparse(PUBLIC_BASE_URL).hostname)
    CSRF_TRUSTED_ORIGINS = [PUBLIC_BASE_URL]
PORTAL_BASE_URL = os.environ.get("PORTAL_BASE_URL", PUBLIC_BASE_URL or "http://127.0.0.1:8000").rstrip("/")


if os.environ.get("HTTPS", "False") == "True":
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = os.environ.get("HSTS_PRELOAD", "False") == "True"
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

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
        "config.tareas": dict(_registro_normal),
        "cuentas": dict(_registro_normal),
        "reservas": dict(_registro_normal),
    },
}
if "test" in sys.argv:
    LOGGING["handlers"] = {"nulo": {"class": "logging.NullHandler"}}
    for _registro in LOGGING["loggers"].values():
        _registro["handlers"] = ["nulo"]
