"""
Listas de opciones (Enum del modelo 9.5).

En la base de datos se guardan como texto (varchar). Para agregar una opción
basta con sumarla aquí y crear una migración; no hay que tocar MySQL a mano.
El primer valor de cada línea es lo que se guarda; el segundo es lo que ve la persona.
"""
from django.db import models


class RolUsuario(models.TextChoices):
    VIAJERO = 'viajero', 'Viajero'
    EMPRENDEDOR = 'emprendedor', 'Emprendedor'
    ADMINISTRADORA = 'administradora', 'Administradora'


class EstadoCuenta(models.TextChoices):
    ACTIVA = 'activa', 'Activa'
    SUSPENDIDA = 'suspendida', 'Suspendida'
    CERRADA_POR_USUARIO = 'cerrada_por_usuario', 'Cerrada por la persona'


class SituacionTributaria(models.TextChoices):
    EMPRESA = 'empresa', 'Empresa'
    PERSONA_CON_INICIO_ACTIVIDADES = 'persona_con_inicio_actividades', 'Persona con inicio de actividades'
    NO_FORMALIZADO = 'no_formalizado', 'No formalizado'


class EstadoRevisionTributaria(models.TextChoices):
    PENDIENTE = 'pendiente', 'Pendiente'
    APROBADA = 'aprobada', 'Aprobada'
    RECHAZADA = 'rechazada', 'Rechazada'
    NO_APLICA = 'no_aplica', 'No aplica'


class MedioPagoReserva(models.TextChoices):
    MERCADO_PAGO = 'mercado_pago', 'Mercado Pago'
    TRANSFERENCIA = 'transferencia', 'Transferencia'


class EstadoPagoMercadoPago(models.TextChoices):
    PENDIENTE = 'pendiente', 'Pendiente'
    APROBADO = 'aprobado', 'Aprobado'
    RECHAZADO = 'rechazado', 'Rechazado'
    CANCELADO = 'cancelado', 'Cancelado'
    REEMBOLSADO = 'reembolsado', 'Reembolsado'


class QuienCancelaReserva(models.TextChoices):
    VIAJERO = 'viajero', 'Viajero'
    EMPRENDEDOR = 'emprendedor', 'Emprendedor'


class TipoMedidaCuenta(models.TextChoices):
    SUSPENSION_TEMPORAL = 'suspension_temporal', 'Suspensión temporal'
    SUSPENSION_PREVENTIVA = 'suspension_preventiva', 'Suspensión preventiva'
    DESVINCULACION_DEFINITIVA = 'desvinculacion_definitiva', 'Desvinculación definitiva'


class EstadoPostulacion(models.TextChoices):
    RECIBIDA = 'recibida', 'Recibida'
    VISITA_POR_AGENDAR = 'visita_por_agendar', 'Visita por agendar'
    VISITA_AGENDADA = 'visita_agendada', 'Visita agendada'
    VISITA_REALIZADA = 'visita_realizada', 'Visita realizada'
    APROBADA = 'aprobada', 'Aprobada'
    RECHAZADA = 'rechazada', 'Rechazada'


class RecordatorioVisita(models.TextChoices):
    UN_DIA_ANTES = 'un_dia_antes', 'Un día antes'
    DOS_HORAS_ANTES = 'dos_horas_antes', 'Dos horas antes'
    UNA_HORA_ANTES = 'una_hora_antes', 'Una hora antes'
    SIN_RECORDATORIO = 'sin_recordatorio', 'Sin recordatorio'


class EstadoLugar(models.TextChoices):
    BORRADOR = 'borrador', 'Borrador'
    PUBLICADO = 'publicado', 'Publicado'
    PAUSADO_POR_PYME = 'pausado_por_pyme', 'Pausado por la pyme'
    BAJADO_POR_PENALIZACION = 'bajado_por_penalizacion', 'Bajado por penalización'
    SUSPENDIDO_POR_CALIFICACION = 'suspendido_por_calificacion', 'Suspendido por calificación'
    SUSPENDIDO_POR_FALTA_DE_PAGO = 'suspendido_por_falta_de_pago', 'Suspendido por falta de pago'


class TipoSancionLugar(models.TextChoices):
    PENALIZACION = 'penalizacion', 'Penalización'
    BAJA_CALIFICACION = 'baja_calificacion', 'Baja calificación'
    FALTA_DE_PAGO = 'falta_de_pago', 'Falta de pago'


class EstadoSolicitudReincorporacion(models.TextChoices):
    PENDIENTE = 'pendiente', 'Pendiente'
    APROBADA = 'aprobada', 'Aprobada'
    RECHAZADA = 'rechazada', 'Rechazada'


class TipoOcupacion(models.TextChoices):
    OCUPACION_COMPLETA = 'ocupacion_completa', 'Espacio completo'
    POR_CUPOS = 'por_cupos', 'Por cupos'


class TipoEvaluacion(models.TextChoices):
    VIAJERO_A_LUGAR = 'viajero_a_lugar', 'Viajero al lugar'
    EMPRENDEDOR_A_VIAJERO = 'emprendedor_a_viajero', 'Emprendedor al viajero'


class TipoCobroServicio(models.TextChoices):
    INCLUIDO = 'incluido', 'Incluido'
    POR_RESERVA = 'por_reserva', 'Por reserva'
    POR_PERSONA = 'por_persona', 'Por persona'
    POR_NOCHE = 'por_noche', 'Por noche'


class EstadoReserva(models.TextChoices):
    ESPERANDO_PAGO = 'esperando_pago', 'Esperando pago'
    PENDIENTE_CONFIRMACION = 'pendiente_confirmacion', 'Pendiente de confirmación'
    PAGO_OBSERVADO = 'pago_observado', 'Pago observado'      # v11: la pyme pidió otro comprobante
    PAGO_RECHAZADO = 'pago_rechazado', 'Pago rechazado'      # v11: la pyme no recibió el pago; las fechas se liberan
    ACEPTADA = 'aceptada', 'Aceptada'
    EXPIRADA = 'expirada', 'Expirada'                        # v11: no pagó dentro del plazo; las fechas se liberan
    CANCELADA = 'cancelada', 'Cancelada'
    NO_SE_PRESENTO = 'no_se_presento', 'No se presentó'


class EstadoComprobante(models.TextChoices):
    PENDIENTE = 'pendiente', 'Pendiente de revisión'
    OBSERVADO = 'observado', 'Observado'
    RECHAZADO = 'rechazado', 'Rechazado'
    APROBADO = 'aprobado', 'Aprobado'


class EstadoReprogramacion(models.TextChoices):
    PENDIENTE = 'pendiente', 'Esperando respuesta del viajero'
    ACEPTADA = 'aceptada', 'Aceptada'
    RECHAZADA = 'rechazada', 'Rechazada'
    ANULADA = 'anulada', 'Anulada'


class EstadoEvaluacion(models.TextChoices):
    POR_REVISAR = 'por_revisar', 'Por revisar'
    PUBLICADA = 'publicada', 'Publicada'
    NO_PUBLICADA = 'no_publicada', 'No publicada'
    RETIRADA_TRAS_REPORTE = 'retirada_tras_reporte', 'Retirada tras reporte'


class EstadoRespuestaEmprendedor(models.TextChoices):
    POR_REVISAR = 'por_revisar', 'Por revisar'
    PUBLICADA = 'publicada', 'Publicada'
    NO_PUBLICADA = 'no_publicada', 'No publicada'


class EstadoAvisoEvaluacion(models.TextChoices):
    PENDIENTE = 'pendiente', 'Pendiente'
    RECORDAR_LUEGO = 'recordar_luego', 'Recordar luego'
    DESCARTADO = 'descartado', 'Descartado'
    RESPONDIDO = 'respondido', 'Respondido'


class TipoDescuento(models.TextChoices):
    PORCENTAJE = 'porcentaje', 'Porcentaje'
    MONTO_FIJO = 'monto_fijo', 'Monto fijo'


class ParticipacionCampana(models.TextChoices):
    """Equipo B: un lugar entra a una campaña solo si la pyme acepta, porque el descuento sale de lo que ella recibe."""
    INVITADA = 'invitada', 'Invitada (falta que la pyme acepte)'
    ACEPTADA = 'aceptada', 'Aceptada por la pyme'


class AlcanceCupon(models.TextChoices):
    TODAS_LAS_CABANAS_DE_BIOTOUR = 'todas_las_cabanas_de_biotour', 'Todas las cabañas de BioTour'
    TODAS_LAS_CABANAS_DE_UN_EMPRENDEDOR = 'todas_las_cabanas_de_un_emprendedor', 'Todas las cabañas de un emprendedor'
    UNA_SOLA_UNIDAD = 'una_sola_unidad', 'Una sola unidad'


class PublicoDeTerminos(models.TextChoices):
    VIAJEROS = 'viajeros', 'Viajeros'
    PRESTADORES = 'prestadores', 'Prestadores'
