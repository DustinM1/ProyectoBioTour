"""
GESTIÓN DE BIOTOUR. Modelos hechos por el equipo B, que el equipo A todavía no tenía.

Tablas: sanciones_de_lugar, solicitudes_reincorporacion, archivos_solicitud_reincorporacion,
lugares_en_campana, cupones, avisos.

UNIÓN DE LOS PROYECTOS (docs/UNION.md): las demás tablas que estaban aquí ya existían
en el proyecto del equipo A y quedaron en sus apps:
- suspensiones_de_cuenta -> cuentas
- banners_portada, anuncios_carrusel, campanas_descuento, versiones_terminos, aceptaciones_terminos -> contenido
- historial_de_acciones -> panel (con el mismo atajo HistorialDeAccion.registrar)
- pagos_suscripcion salió en la base v11: la reemplazan cuotas_suscripcion y ordenes_pago_mercado_pago (app pagos).
"""
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from catalogos import opciones


# ---------------------------------------------------------------------------
# Calidad: sanciones, reincorporación y suspensiones
# ---------------------------------------------------------------------------

class SancionDeLugar(models.Model):
    id_sancion = models.AutoField(primary_key=True)
    lugar = models.ForeignKey('fichas.LugarTuristico', on_delete=models.PROTECT, db_column='id_lugar', related_name='sanciones')
    tipo_sancion = models.CharField(max_length=30, choices=opciones.TipoSancionLugar.choices)
    motivo_sancion = models.TextField()
    fecha_hora_inicio_sancion = models.DateTimeField()
    fecha_hora_fin_sancion = models.DateTimeField(blank=True, null=True)
    administradora = models.ForeignKey('cuentas.Usuario', on_delete=models.PROTECT, db_column='id_administradora', related_name='+')
    fecha_hora_registro_sancion = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'sanciones_de_lugar'
        verbose_name = 'sanción de lugar'
        verbose_name_plural = 'sanciones de lugar'
        constraints = [
            models.CheckConstraint(
                condition=Q(fecha_hora_fin_sancion__isnull=True) | Q(fecha_hora_fin_sancion__gte=F('fecha_hora_inicio_sancion')),
                name='sancion_fechas_validas',
            ),
        ]

    def __str__(self):
        return f'{self.lugar} · {self.get_tipo_sancion_display()}'


class SolicitudReincorporacion(models.Model):
    id_solicitud_reincorporacion = models.AutoField(primary_key=True)
    sancion = models.ForeignKey(SancionDeLugar, on_delete=models.PROTECT, db_column='id_sancion', related_name='solicitudes_reincorporacion')
    antecedentes_mejora = models.TextField()
    es_revision_por_error = models.BooleanField(default=False)
    fecha_hora_solicitud_reincorporacion = models.DateTimeField(default=timezone.now)
    fecha_limite_respuesta = models.DateField()
    estado_solicitud = models.CharField(
        max_length=20, choices=opciones.EstadoSolicitudReincorporacion.choices, default=opciones.EstadoSolicitudReincorporacion.PENDIENTE,
    )
    motivo_respuesta_solicitud = models.TextField(blank=True, null=True)
    fecha_fin_seguimiento = models.DateField(blank=True, null=True)
    administradora = models.ForeignKey('cuentas.Usuario', on_delete=models.PROTECT, db_column='id_administradora', related_name='+', blank=True, null=True)
    fecha_hora_respuesta_solicitud = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'solicitudes_reincorporacion'
        verbose_name = 'solicitud de reincorporación'
        verbose_name_plural = 'solicitudes de reincorporación'


class ArchivoSolicitudReincorporacion(models.Model):
    id_archivo_solicitud = models.AutoField(primary_key=True)
    solicitud_reincorporacion = models.ForeignKey(
        SolicitudReincorporacion, on_delete=models.CASCADE, db_column='id_solicitud_reincorporacion', related_name='archivos',
    )
    archivo_adjunto = models.FileField(upload_to='reincorporaciones/%Y/%m/', max_length=255)

    class Meta:
        db_table = 'archivos_solicitud_reincorporacion'
        verbose_name = 'archivo de solicitud'
        verbose_name_plural = 'archivos de solicitud'


# ---------------------------------------------------------------------------
# Contenido del portal
# ---------------------------------------------------------------------------

class LugarEnCampana(models.Model):
    id_lugar_en_campana = models.AutoField(primary_key=True)
    campana_descuento = models.ForeignKey('contenido.CampanaDescuento', on_delete=models.CASCADE, db_column='id_campana_descuento', related_name='lugares_en_campana')
    lugar = models.ForeignKey('fichas.LugarTuristico', on_delete=models.CASCADE, db_column='id_lugar', related_name='campanas')
    # Equipo B: el descuento lo asume la pyme, así que el lugar entra solo cuando ella acepta.
    # Si la administradora lo marca en el panel queda "invitada"; si la pyme se suma sola, queda "aceptada".
    estado_participacion = models.CharField(
        max_length=20, choices=opciones.ParticipacionCampana.choices, default=opciones.ParticipacionCampana.ACEPTADA)
    fecha_hora_respuesta_pyme = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'lugares_en_campana'
        verbose_name = 'lugar en campaña'
        verbose_name_plural = 'lugares en campaña'
        constraints = [
            models.UniqueConstraint(fields=['campana_descuento', 'lugar'], name='lugar_unico_por_campana'),
        ]


class Cupon(models.Model):
    id_cupon = models.AutoField(primary_key=True)
    codigo_cupon = models.CharField(max_length=30, unique=True)
    descripcion_cupon = models.CharField(max_length=150, blank=True, null=True)
    tipo_descuento = models.CharField(max_length=20, choices=opciones.TipoDescuento.choices)
    valor_descuento = models.IntegerField()
    alcance_cupon = models.CharField(
        max_length=40, choices=opciones.AlcanceCupon.choices, default=opciones.AlcanceCupon.TODAS_LAS_CABANAS_DE_BIOTOUR,
    )
    emprendedor = models.ForeignKey('cuentas.Emprendedor', on_delete=models.PROTECT, db_column='id_emprendedor', related_name='cupones', blank=True, null=True)
    unidad_reservable = models.ForeignKey(
        'fichas.UnidadReservable', on_delete=models.PROTECT, db_column='id_unidad_reservable', related_name='cupones', blank=True, null=True,
    )
    nota_acuerdo_pyme = models.TextField(blank=True, null=True)
    # Equipo B: el cupón funciona solo cuando la pyme lo acepta en su panel (el descuento sale de lo que ella recibe).
    # Si la administradora cambia el descuento, las fechas o a quién sirve, se vuelve a pedir la aceptación.
    fecha_hora_aceptacion_pyme = models.DateTimeField(blank=True, null=True)
    fecha_hora_inicio_cupon = models.DateTimeField()
    fecha_hora_fin_cupon = models.DateTimeField(blank=True, null=True)
    usos_maximos_cupon = models.IntegerField(blank=True, null=True, help_text='Vacío = sin límite')
    cupon_activo = models.BooleanField(default=True)
    administradora = models.ForeignKey('cuentas.Usuario', on_delete=models.PROTECT, db_column='id_administradora', related_name='+')

    class Meta:
        db_table = 'cupones'
        verbose_name = 'cupón'
        verbose_name_plural = 'cupones'
        constraints = [
            models.CheckConstraint(condition=Q(valor_descuento__gt=0), name='cupon_valor_mayor_que_cero'),
        ]

    def __str__(self):
        return self.codigo_cupon

    @property
    def emprendedor_del_cupon(self):
        """La pyme que asume el descuento (la que tiene que aceptarlo)."""
        if self.alcance_cupon == opciones.AlcanceCupon.UNA_SOLA_UNIDAD and self.unidad_reservable_id:
            return self.unidad_reservable.lugar.emprendedor
        return self.emprendedor

    @property
    def aceptado_por_la_pyme(self):
        return self.fecha_hora_aceptacion_pyme is not None

    @property
    def etiqueta(self):
        if self.tipo_descuento == opciones.TipoDescuento.PORCENTAJE:
            return f'−{self.valor_descuento} %'
        return f'−${self.valor_descuento:,}'.replace(',', '.')


# ---------------------------------------------------------------------------
# Avisos e historial (compartidos por los dos equipos)
# ---------------------------------------------------------------------------

class Aviso(models.Model):
    id_aviso = models.AutoField(primary_key=True)
    usuario_destinatario = models.ForeignKey('cuentas.Usuario', on_delete=models.CASCADE, db_column='id_usuario_destinatario', related_name='avisos')
    reserva = models.ForeignKey('reservas.Reserva', on_delete=models.PROTECT, db_column='id_reserva', related_name='avisos', blank=True, null=True)
    lugar = models.ForeignKey('fichas.LugarTuristico', on_delete=models.PROTECT, db_column='id_lugar', related_name='avisos', blank=True, null=True)
    tipo_aviso = models.CharField(max_length=40, help_text='Ej.: reserva_aceptada, postulacion_rechazada, alerta_baja_calificacion')
    mensaje_aviso = models.TextField(blank=True, null=True)
    fecha_hora_aviso = models.DateTimeField(default=timezone.now)
    aviso_leido = models.BooleanField(default=False)

    class Meta:
        db_table = 'avisos'
        ordering = ['-fecha_hora_aviso']
        verbose_name = 'aviso'
        verbose_name_plural = 'avisos'
        indexes = [
            models.Index(fields=['usuario_destinatario', 'aviso_leido'], name='avisos_destinatario_leido_idx'),
        ]


