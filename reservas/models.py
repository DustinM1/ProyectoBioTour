"""
RESERVAS Y EVALUACIONES (modelo 9.5).

Tablas: reservas, servicios_complementarios_de_la_reserva, evaluaciones, calificaciones_por_criterio.

Recordatorio de reglas (versión 7 en adelante):
- Una reserva es de UNA unidad o de UNA actividad, nunca de las dos.
- Reserva de unidad: fecha_llegada, fecha_salida, hora_ingreso_reserva y hora_salida_reserva.
- Reserva de actividad: fecha_actividad, hora_inicio_actividad y hora_fin_actividad.
"""
import secrets

from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from catalogos import opciones

# Sin 0, O, 1 ni I, para que nadie los confunda al dictar el código (regla 28).
_LETRAS_CODIGO = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'


def generar_codigo_reserva():
    return 'BT-' + ''.join(secrets.choice(_LETRAS_CODIGO) for _ in range(6))


class Reserva(models.Model):
    id_reserva = models.AutoField(primary_key=True)
    codigo_reserva = models.CharField(max_length=12, unique=True, editable=False)

    unidad_reservable = models.ForeignKey(
        'fichas.UnidadReservable', on_delete=models.PROTECT, db_column='id_unidad_reservable',
        related_name='reservas', blank=True, null=True,
    )
    servicio_recreativo = models.ForeignKey(
        'fichas.ServicioRecreativo', on_delete=models.PROTECT, db_column='id_servicio_recreativo',
        related_name='reservas', blank=True, null=True,
    )
    viajero = models.ForeignKey('cuentas.Viajero', on_delete=models.PROTECT, db_column='id_viajero', related_name='reservas')
    lugar = models.ForeignKey('fichas.LugarTuristico', on_delete=models.PROTECT, db_column='id_lugar', related_name='reservas')

    # Pago
    medio_pago_reserva = models.CharField(max_length=20, choices=opciones.MedioPagoReserva.choices)
    id_pago_mercado_pago = models.CharField(max_length=120, unique=True, blank=True, null=True)
    estado_pago_mercado_pago = models.CharField(max_length=20, choices=opciones.EstadoPagoMercadoPago.choices, blank=True, null=True)
    fecha_hora_pago_mercado_pago = models.DateTimeField(blank=True, null=True)

    politica_cancelacion_al_reservar = models.ForeignKey(
        'catalogos.PoliticaCancelacion', on_delete=models.PROTECT, db_column='id_politica_cancelacion_al_reservar', related_name='+',
    )

    # Reserva de unidad
    fecha_llegada = models.DateField(blank=True, null=True)
    fecha_salida = models.DateField(blank=True, null=True)
    hora_ingreso_reserva = models.TimeField(blank=True, null=True)
    hora_salida_reserva = models.TimeField(blank=True, null=True)

    # Reserva de actividad
    fecha_actividad = models.DateField(blank=True, null=True)
    hora_inicio_actividad = models.TimeField(blank=True, null=True)
    hora_fin_actividad = models.TimeField(blank=True, null=True)

    cantidad_adultos = models.IntegerField()
    cantidad_ninos = models.IntegerField(default=0)
    precio_total_pesos = models.IntegerField()
    cupon = models.ForeignKey('gestion.Cupon', on_delete=models.PROTECT, db_column='id_cupon', related_name='reservas', blank=True, null=True)
    campana_descuento = models.ForeignKey(
        'contenido.CampanaDescuento', on_delete=models.PROTECT, db_column='id_campana_descuento', related_name='reservas', blank=True, null=True,
    )
    descuento_aplicado_pesos = models.IntegerField(default=0)
    estado_reserva = models.CharField(max_length=30, choices=opciones.EstadoReserva.choices, default=opciones.EstadoReserva.ESPERANDO_PAGO)

    # Transferencia
    archivo_comprobante_transferencia = models.FileField(upload_to='comprobantes/%Y/%m/', max_length=255, blank=True, null=True)
    plazo_subir_comprobante = models.DateTimeField(blank=True, null=True)

    # Cancelación y devolución
    cancelada_por = models.CharField(max_length=20, choices=opciones.QuienCancelaReserva.choices, blank=True, null=True)
    motivo_cancelacion = models.TextField(blank=True, null=True)
    fecha_hora_solicitud_cancelacion = models.DateTimeField(blank=True, null=True)
    fecha_hora_respuesta_cancelacion = models.DateTimeField(blank=True, null=True)
    porcentaje_devolucion_aplicado = models.IntegerField(blank=True, null=True)
    monto_devolucion_pesos = models.IntegerField(blank=True, null=True)
    fecha_hora_devolucion = models.DateTimeField(blank=True, null=True)
    archivo_comprobante_devolucion = models.FileField(upload_to='devoluciones/%Y/%m/', max_length=255, blank=True, null=True)

    id_evento_google_calendar = models.CharField(max_length=255, blank=True, null=True)

    # Aviso para evaluar
    estado_aviso_evaluacion = models.CharField(
        max_length=20, choices=opciones.EstadoAvisoEvaluacion.choices, default=opciones.EstadoAvisoEvaluacion.PENDIENTE,
    )
    fecha_limite_evaluacion = models.DateField(blank=True, null=True)
    fecha_hora_interaccion_aviso = models.DateTimeField(blank=True, null=True)

    fecha_hora_solicitud_reserva = models.DateTimeField(default=timezone.now)
    fecha_hora_subida_comprobante = models.DateTimeField(blank=True, null=True)
    fecha_hora_respuesta_pyme = models.DateTimeField(blank=True, null=True)
    usuario_que_respondio = models.ForeignKey(
        'cuentas.Usuario', on_delete=models.PROTECT, db_column='id_usuario_que_respondio', related_name='+', blank=True, null=True,
    )

    class Meta:
        db_table = 'reservas'
        ordering = ['-fecha_hora_solicitud_reserva']
        verbose_name = 'reserva'
        verbose_name_plural = 'reservas'
        indexes = [
            models.Index(fields=['unidad_reservable', 'fecha_llegada', 'fecha_salida', 'estado_reserva'], name='reservas_unidad_fechas_idx'),
            models.Index(fields=['servicio_recreativo', 'fecha_actividad', 'hora_inicio_actividad', 'estado_reserva'], name='reservas_actividad_fecha_idx'),
            models.Index(fields=['viajero', 'estado_aviso_evaluacion', 'fecha_limite_evaluacion'], name='reservas_aviso_eval_idx'),
        ]
        constraints = [
            # Reglas 8 y 12: o es de unidad (con sus fechas y horas) o es de actividad (con su día y horario).
            models.CheckConstraint(
                condition=(
                    Q(
                        unidad_reservable__isnull=False, servicio_recreativo__isnull=True,
                        fecha_llegada__isnull=False, fecha_salida__isnull=False,
                        hora_ingreso_reserva__isnull=False, hora_salida_reserva__isnull=False,
                        fecha_actividad__isnull=True, hora_inicio_actividad__isnull=True, hora_fin_actividad__isnull=True,
                        fecha_salida__gte=F('fecha_llegada'),
                    )
                    | Q(
                        unidad_reservable__isnull=True, servicio_recreativo__isnull=False,
                        fecha_actividad__isnull=False, hora_inicio_actividad__isnull=False, hora_fin_actividad__isnull=False,
                        fecha_llegada__isnull=True, fecha_salida__isnull=True,
                        hora_ingreso_reserva__isnull=True, hora_salida_reserva__isnull=True,
                    )
                ),
                name='reserva_de_unidad_o_de_actividad',
            ),
            models.CheckConstraint(condition=Q(cantidad_adultos__gte=1), name='reserva_al_menos_un_adulto'),
            models.CheckConstraint(condition=Q(cantidad_ninos__gte=0), name='reserva_ninos_no_negativos'),
            models.CheckConstraint(condition=Q(precio_total_pesos__gte=0), name='reserva_total_no_negativo'),
            models.CheckConstraint(condition=Q(descuento_aplicado_pesos__gte=0), name='reserva_descuento_no_negativo'),
            models.CheckConstraint(
                condition=Q(porcentaje_devolucion_aplicado__isnull=True)
                | (Q(porcentaje_devolucion_aplicado__gte=0) & Q(porcentaje_devolucion_aplicado__lte=100)),
                name='reserva_porcentaje_devolucion_valido',
            ),
        ]

    def __str__(self):
        return f'{self.codigo_reserva} · {self.modalidad}'

    def save(self, *args, **kwargs):
        if not self.codigo_reserva:
            codigo = generar_codigo_reserva()
            while Reserva.objects.filter(codigo_reserva=codigo).exists():
                codigo = generar_codigo_reserva()
            self.codigo_reserva = codigo
        super().save(*args, **kwargs)

    @property
    def es_de_unidad(self):
        return self.unidad_reservable_id is not None

    @property
    def es_de_actividad(self):
        return self.servicio_recreativo_id is not None

    @property
    def modalidad(self):
        return self.unidad_reservable or self.servicio_recreativo

    @property
    def total_personas(self):
        return self.cantidad_adultos + self.cantidad_ninos


class ServicioComplementarioDeLaReserva(models.Model):
    """Adicionales pagados que el viajero sumó a su reserva (precio congelado al reservar)."""
    id_servicio_de_la_reserva = models.AutoField(primary_key=True)
    reserva = models.ForeignKey(Reserva, on_delete=models.CASCADE, db_column='id_reserva', related_name='adicionales')
    servicio_complementario = models.ForeignKey(
        'fichas.ServicioComplementario', on_delete=models.PROTECT, db_column='id_servicio_complementario', related_name='+',
    )
    cantidad_contratada = models.IntegerField(default=1)
    precio_unitario_pesos = models.IntegerField()
    subtotal_pesos = models.IntegerField()

    class Meta:
        db_table = 'servicios_complementarios_de_la_reserva'
        verbose_name = 'adicional de la reserva'
        verbose_name_plural = 'adicionales de la reserva'
        constraints = [
            models.UniqueConstraint(fields=['reserva', 'servicio_complementario'], name='adicional_unico_por_reserva'),
            models.CheckConstraint(condition=Q(cantidad_contratada__gte=1), name='adicional_cantidad_minima_1'),
        ]


class Evaluacion(models.Model):
    id_evaluacion = models.AutoField(primary_key=True)
    reserva = models.ForeignKey(Reserva, on_delete=models.PROTECT, db_column='id_reserva', related_name='evaluaciones')
    usuario_autor = models.ForeignKey('cuentas.Usuario', on_delete=models.PROTECT, db_column='id_usuario_autor', related_name='evaluaciones_escritas')
    tipo_evaluacion = models.CharField(max_length=30, choices=opciones.TipoEvaluacion.choices, default=opciones.TipoEvaluacion.VIAJERO_A_LUGAR)
    estrellas_generales = models.IntegerField()
    texto_evaluacion = models.TextField(blank=True, null=True)
    fecha_hora_evaluacion = models.DateTimeField(default=timezone.now)
    estado_evaluacion = models.CharField(max_length=30, choices=opciones.EstadoEvaluacion.choices, default=opciones.EstadoEvaluacion.POR_REVISAR)
    motivo_no_publicacion = models.TextField(blank=True, null=True)
    motivo_reporte_evaluacion = models.TextField(blank=True, null=True)
    fecha_hora_reporte_evaluacion = models.DateTimeField(blank=True, null=True)
    administradora_revision_evaluacion = models.ForeignKey(
        'cuentas.Usuario', on_delete=models.PROTECT, db_column='id_administradora_revision_evaluacion', related_name='+', blank=True, null=True,
    )
    fecha_hora_revision_evaluacion = models.DateTimeField(blank=True, null=True)

    # Respuesta pública de la pyme (versión 8)
    respuesta_emprendedor = models.TextField(blank=True, null=True)
    estado_respuesta_emprendedor = models.CharField(max_length=20, choices=opciones.EstadoRespuestaEmprendedor.choices, blank=True, null=True)
    motivo_no_publicacion_respuesta = models.TextField(blank=True, null=True)
    fecha_hora_respuesta_emprendedor = models.DateTimeField(blank=True, null=True)
    administradora_revision_respuesta = models.ForeignKey(
        'cuentas.Usuario', on_delete=models.PROTECT, db_column='id_administradora_revision_respuesta', related_name='+', blank=True, null=True,
    )
    fecha_hora_revision_respuesta = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'evaluaciones'
        ordering = ['-fecha_hora_evaluacion']
        verbose_name = 'evaluación'
        verbose_name_plural = 'evaluaciones'
        indexes = [
            models.Index(fields=['estado_evaluacion'], name='evaluaciones_estado_idx'),
            models.Index(fields=['estado_respuesta_emprendedor'], name='evaluaciones_estado_resp_idx'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['reserva', 'tipo_evaluacion'], name='una_evaluacion_por_tipo_y_reserva'),
            models.CheckConstraint(condition=Q(estrellas_generales__gte=1) & Q(estrellas_generales__lte=5), name='evaluacion_estrellas_1_a_5'),
        ]

    def __str__(self):
        return f'{self.get_tipo_evaluacion_display()} · {self.estrellas_generales} ★ · {self.reserva.codigo_reserva}'


class CalificacionPorCriterio(models.Model):
    """Solo en evaluaciones viajero_a_lugar. Si el viajero deja un criterio en blanco, no hay fila."""
    id_calificacion_por_criterio = models.AutoField(primary_key=True)
    evaluacion = models.ForeignKey(Evaluacion, on_delete=models.CASCADE, db_column='id_evaluacion', related_name='calificaciones')
    criterio_evaluacion = models.ForeignKey(
        'catalogos.CriterioEvaluacion', on_delete=models.PROTECT, db_column='id_criterio_evaluacion', related_name='+',
    )
    estrellas_criterio = models.IntegerField()

    class Meta:
        db_table = 'calificaciones_por_criterio'
        verbose_name = 'calificación por criterio'
        verbose_name_plural = 'calificaciones por criterio'
        constraints = [
            models.UniqueConstraint(fields=['evaluacion', 'criterio_evaluacion'], name='criterio_unico_por_evaluacion'),
            models.CheckConstraint(condition=Q(estrellas_criterio__gte=1) & Q(estrellas_criterio__lte=5), name='criterio_estrellas_1_a_5'),
        ]
