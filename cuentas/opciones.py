"""Opciones fijas (los "Enum" de la base de datos v6) de la app cuentas.

Cada opción tiene dos partes:
  - el valor que se guarda en la base de datos (ej. "administradora")
  - el texto que se muestra en pantalla (ej. "Administradora")
"""
from django.db import models


class RolUsuario(models.TextChoices):
    VIAJERO = "viajero", "Viajero"
    EMPRENDEDOR = "emprendedor", "Emprendedor"
    ADMINISTRADORA = "administradora", "Administradora"


class EstadoCuenta(models.TextChoices):
    ACTIVA = "activa", "Activa"
    SUSPENDIDA = "suspendida", "Suspendida"
    CERRADA_POR_USUARIO = "cerrada_por_usuario", "Cerrada por el usuario"


class SituacionTributaria(models.TextChoices):
    EMPRESA = "empresa", "Empresa"
    PERSONA_CON_INICIO_ACTIVIDADES = (
        "persona_con_inicio_actividades",
        "Persona con inicio de actividades",
    )
    NO_FORMALIZADO = "no_formalizado", "No formalizado"


class EstadoRevisionTributaria(models.TextChoices):
    PENDIENTE = "pendiente", "Pendiente"
    APROBADA = "aprobada", "Aprobada"
    RECHAZADA = "rechazada", "Rechazada"
    NO_APLICA = "no_aplica", "No aplica"


class EstadoPostulacion(models.TextChoices):
    RECIBIDA = "recibida", "Recibida"
    VISITA_POR_AGENDAR = "visita_por_agendar", "Visita por agendar"
    VISITA_AGENDADA = "visita_agendada", "Visita agendada"
    VISITA_REALIZADA = "visita_realizada", "Visita realizada"
    APROBADA = "aprobada", "Aprobada"
    RECHAZADA = "rechazada", "Rechazada"


class RecordatorioVisita(models.TextChoices):
    UN_DIA_ANTES = "un_dia_antes", "Un día antes"
    DOS_HORAS_ANTES = "dos_horas_antes", "Dos horas antes"
    UNA_HORA_ANTES = "una_hora_antes", "Una hora antes"
    SIN_RECORDATORIO = "sin_recordatorio", "Sin recordatorio"


class TipoMedidaCuenta(models.TextChoices):
    SUSPENSION_TEMPORAL = "suspension_temporal", "Suspensión temporal"
    SUSPENSION_PREVENTIVA = "suspension_preventiva", "Suspensión preventiva"
    DESVINCULACION_DEFINITIVA = "desvinculacion_definitiva", "Desvinculación definitiva"


class CategoriaTributaria(models.TextChoices):
    PENDIENTE = "pendiente", "Por determinar"
    PRIMERA = "primera", "Primera categoría"
    SEGUNDA = "segunda", "Segunda categoría"
    AMBAS = "ambas", "Primera y segunda categoría"


class TratamientoIva(models.TextChoices):
    PENDIENTE = "pendiente", "Por determinar"
    AFECTO = "afecto", "Afecto a IVA"
    EXENTO = "exento", "Exento"
    NO_AFECTO = "no_afecto", "No afecto"


class EstadoPermisos(models.TextChoices):
    PENDIENTE = "pendiente", "Pendiente"
    VALIDADO = "validado", "Validado"
    NO_REQUERIDO = "no_requerido", "No requerido"
