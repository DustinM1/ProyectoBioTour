import datetime
import secrets
import uuid
from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from catalogos import opciones
from config.archivos_privados import almacen_privado

_LETRAS_CODIGO = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'


def _nuevo_uuid():
    return str(uuid.uuid4())


TASA_IVA = 19


class ConfiguracionReservas(models.Model):
    id_configuracion_reservas = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    tasa_iva_porcentaje = models.DecimalField(
        'IVA (%)', max_digits=5, decimal_places=2, default=TASA_IVA,
        validators=[MinValueValidator(0), MaxValueValidator(50)],
        help_text='Tasa del IVA en Chile. Hoy es 19 %. Si la ley la cambia, se cambia aquí y vale para las reservas nuevas.')
    cargo_tarjeta_porcentaje = models.DecimalField(
        max_digits=5, decimal_places=2, default=2, validators=[MinValueValidator(0), MaxValueValidator(100)])
    plazo_pago_minutos = models.PositiveIntegerField(
        default=24 * 60, validators=[MinValueValidator(5), MaxValueValidator(1440)],
        help_text='Tiempo que tiene el viajero para transferir y subir el comprobante.')
    hora_inicio_revision_pagos = models.TimeField(default=datetime.time(8, 30))
    hora_fin_revision_pagos = models.TimeField(default=datetime.time(22, 0))
    publicaciones_informativas_habilitadas = models.BooleanField(default=True)

    class Meta:
        db_table = 'configuracion_reservas'
        verbose_name = 'configuración de reservas'
        verbose_name_plural = 'configuración de reservas'

    def __str__(self):
        return 'Configuración de reservas'

    @classmethod
    def obtener(cls):
        configuracion, _ = cls.objects.get_or_create(pk=1)
        return configuracion

    @property
    def texto_plazo_pago(self):
        horas, minutos = divmod(self.plazo_pago_minutos, 60)
        partes = []
        if horas:
            partes.append(f'{horas} hora{"s" if horas != 1 else ""}')
        if minutos:
            partes.append(f'{minutos} minuto{"s" if minutos != 1 else ""}')
        return ' y '.join(partes)


def tasa_iva_vigente():
    return ConfiguracionReservas.obtener().tasa_iva_porcentaje


def separar_iva(total_con_iva, tasa=TASA_IVA):
    neto = int(round(Decimal(total_con_iva) * 100 / (100 + Decimal(tasa))))
    return neto, total_con_iva - neto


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

    medio_pago_reserva = models.CharField(max_length=20, choices=opciones.MedioPagoReserva.choices)
    id_pago_mercado_pago = models.CharField(max_length=120, unique=True, blank=True, null=True)
    estado_pago_mercado_pago = models.CharField(max_length=20, choices=opciones.EstadoPagoMercadoPago.choices, blank=True, null=True)
    fecha_hora_pago_mercado_pago = models.DateTimeField(blank=True, null=True)

    politica_cancelacion_al_reservar = models.ForeignKey(
        'catalogos.PoliticaCancelacion', on_delete=models.PROTECT, db_column='id_politica_cancelacion_al_reservar', related_name='+',
    )

    fecha_llegada = models.DateField(blank=True, null=True)
    fecha_salida = models.DateField(blank=True, null=True)
    hora_ingreso_reserva = models.TimeField(blank=True, null=True)
    hora_salida_reserva = models.TimeField(blank=True, null=True)

    fecha_actividad = models.DateField(blank=True, null=True)
    hora_inicio_actividad = models.TimeField(blank=True, null=True)
    hora_fin_actividad = models.TimeField(blank=True, null=True)

    cantidad_adultos = models.IntegerField()
    cantidad_ninos = models.IntegerField(default=0)
    precio_neto_pesos = models.IntegerField(default=0)
    iva_pesos = models.IntegerField(default=0)
    tasa_iva_aplicada = models.DecimalField(max_digits=5, decimal_places=2, default=TASA_IVA,
                                            help_text='La tasa de IVA vigente al reservar. No cambia si después cambia la tasa.')
    cargo_procesamiento_pesos = models.IntegerField(default=0, help_text='Solo con Mercado Pago: configuracion_reservas.cargo_tarjeta_porcentaje')
    precio_total_pesos = models.IntegerField()
    cupon = models.ForeignKey('gestion.Cupon', on_delete=models.PROTECT, db_column='id_cupon', related_name='reservas', blank=True, null=True)
    campana_descuento = models.ForeignKey(
        'contenido.CampanaDescuento', on_delete=models.PROTECT, db_column='id_campana_descuento', related_name='reservas', blank=True, null=True,
    )
    descuento_aplicado_pesos = models.IntegerField(default=0)
    estado_reserva = models.CharField(max_length=30, choices=opciones.EstadoReserva.choices, default=opciones.EstadoReserva.ESPERANDO_PAGO)

    archivo_comprobante_transferencia = models.FileField(upload_to='comprobantes/%Y/%m/', storage=almacen_privado, max_length=255, blank=True, null=True)
    plazo_subir_comprobante = models.DateTimeField(blank=True, null=True, db_column='fecha_hora_limite_pago')
    datos_cuenta_bancaria_al_reservar = models.JSONField(blank=True, null=True)

    cancelada_por = models.CharField(max_length=20, choices=opciones.QuienCancelaReserva.choices, blank=True, null=True)
    motivo_cancelacion = models.TextField(blank=True, null=True)
    fecha_hora_solicitud_cancelacion = models.DateTimeField(blank=True, null=True)
    fecha_hora_respuesta_cancelacion = models.DateTimeField(blank=True, null=True)
    porcentaje_devolucion_aplicado = models.IntegerField(blank=True, null=True)
    monto_devolucion_pesos = models.IntegerField(blank=True, null=True)
    fecha_hora_devolucion = models.DateTimeField(blank=True, null=True)
    archivo_comprobante_devolucion = models.FileField(upload_to='devoluciones/%Y/%m/', storage=almacen_privado, max_length=255, blank=True, null=True)

    id_evento_google_calendar = models.CharField(max_length=255, blank=True, null=True)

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
            models.Index(fields=['estado_reserva', 'plazo_subir_comprobante'], name='reservas_estado_plazo_idx'),
            models.Index(fields=['lugar', 'estado_reserva'], name='reservas_lugar_estado_idx'),
        ]
        constraints = [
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
            models.CheckConstraint(condition=Q(cupon__isnull=True) | Q(campana_descuento__isnull=True), name='reserva_un_solo_descuento'),
            models.CheckConstraint(
                condition=Q(hora_inicio_actividad__isnull=True) | Q(hora_fin_actividad__gt=F('hora_inicio_actividad')),
                name='reserva_actividad_termina_despues',
            ),
        ]

    def __str__(self):
        return f'{self.codigo_reserva} · {self.modalidad}'

    def save(self, *args, **kwargs):
        if not self.codigo_reserva and self.pk is None:
            from django.db import IntegrityError, transaction
            for intento in range(5):
                self.codigo_reserva = generar_codigo_reserva()
                if Reserva.objects.filter(codigo_reserva=self.codigo_reserva).exists():
                    continue
                try:
                    with transaction.atomic():
                        return self._guardar(*args, **kwargs)
                except IntegrityError as error:
                    if 'codigo_reserva' not in str(error) or intento == 4:
                        raise
            self.codigo_reserva = None
        return self._guardar(*args, **kwargs)

    def _guardar(self, *args, **kwargs):
        if not self.codigo_reserva:
            codigo = generar_codigo_reserva()
            while Reserva.objects.filter(codigo_reserva=codigo).exists():
                codigo = generar_codigo_reserva()
            self.codigo_reserva = codigo
        if self.estado_reserva in (opciones.EstadoReserva.ESPERANDO_PAGO, opciones.EstadoReserva.PAGO_OBSERVADO) \
                and not self.plazo_subir_comprobante:
            desde = self.fecha_hora_solicitud_reserva or timezone.now()
            self.plazo_subir_comprobante = desde + datetime.timedelta(minutes=ConfiguracionReservas.obtener().plazo_pago_minutos)
        if self.precio_total_pesos and not self.precio_neto_pesos:
            if self._state.adding:
                self.tasa_iva_aplicada = tasa_iva_vigente()
            self.precio_neto_pesos, self.iva_pesos = separar_iva(
                self.precio_total_pesos - self.cargo_procesamiento_pesos, self.tasa_iva_aplicada)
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

    @property
    def es_mercado_pago(self):
        return self.medio_pago_reserva == opciones.MedioPagoReserva.MERCADO_PAGO

    @property
    def espera_comprobante(self):
        return not self.es_mercado_pago and self.estado_reserva in (
            opciones.EstadoReserva.ESPERANDO_PAGO, opciones.EstadoReserva.PAGO_OBSERVADO)

    @property
    def espera_pago_mercado_pago(self):
        return self.es_mercado_pago and self.estado_reserva == opciones.EstadoReserva.ESPERANDO_PAGO

    @property
    def comprobante_actual(self):
        cache = getattr(self, '_prefetched_objects_cache', {}).get('comprobantes')
        if cache is not None:
            return max(cache, key=lambda c: c.fecha_hora_subida_comprobante, default=None)
        return self.comprobantes.order_by('-fecha_hora_subida_comprobante').first()

    @property
    def devolucion_por_confirmar(self):
        if self.estado_reserva != opciones.EstadoReserva.CANCELADA or self.es_mercado_pago \
                or not self.monto_devolucion_pesos or self.fecha_hora_devolucion:
            return False
        comprobante = self.comprobante_actual
        return comprobante is not None and comprobante.estado_comprobante in (
            opciones.EstadoComprobante.PENDIENTE, opciones.EstadoComprobante.OBSERVADO)

    @property
    def devolucion_pendiente(self):
        return (self.estado_reserva == opciones.EstadoReserva.CANCELADA and bool(self.monto_devolucion_pesos)
                and not self.fecha_hora_devolucion and not self.es_mercado_pago and not self.devolucion_por_confirmar)

    @property
    def reprogramacion_pendiente(self):
        return self.reprogramaciones.filter(estado_reprogramacion=opciones.EstadoReprogramacion.PENDIENTE).first()


class ServicioComplementarioDeLaReserva(models.Model):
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


class ComprobanteTransferencia(models.Model):
    id_comprobante = models.AutoField(primary_key=True)
    reserva = models.ForeignKey(Reserva, on_delete=models.PROTECT, db_column='id_reserva', related_name='comprobantes')
    archivo_comprobante = models.FileField(upload_to='comprobantes/%Y/%m/', storage=almacen_privado, max_length=255)
    huella_archivo = models.CharField(max_length=64, unique=True, help_text='SHA-256 del archivo. Detecta un comprobante repetido (regla 40)')
    numero_operacion = models.CharField(max_length=80)
    titular_transferencia = models.CharField(max_length=150)
    estado_comprobante = models.CharField(max_length=20, choices=opciones.EstadoComprobante.choices, default=opciones.EstadoComprobante.PENDIENTE)
    nota_revision_comprobante = models.TextField(blank=True, null=True, help_text='Qué debe corregir, si se observa o rechaza')
    usuario_revisor = models.ForeignKey('cuentas.Usuario', on_delete=models.PROTECT, db_column='id_usuario_revisor', related_name='+', blank=True, null=True)
    fecha_hora_revision_comprobante = models.DateTimeField(blank=True, null=True)
    fecha_hora_subida_comprobante = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'comprobantes_transferencia'
        ordering = ['-fecha_hora_subida_comprobante']
        verbose_name = 'comprobante de transferencia'
        verbose_name_plural = 'comprobantes de transferencia'

    def __str__(self):
        return f'Comprobante {self.numero_operacion} · {self.reserva.codigo_reserva}'


class EventoReserva(models.Model):
    id_evento_reserva = models.AutoField(primary_key=True)
    reserva = models.ForeignKey(Reserva, on_delete=models.CASCADE, db_column='id_reserva', related_name='eventos')
    usuario_que_actuo = models.ForeignKey('cuentas.Usuario', on_delete=models.PROTECT, db_column='id_usuario_que_actuo', related_name='+', blank=True, null=True)
    accion_reserva = models.CharField(max_length=80)
    detalle_evento_reserva = models.TextField(blank=True, null=True)
    fecha_hora_evento_reserva = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'eventos_reserva'
        ordering = ['fecha_hora_evento_reserva', 'id_evento_reserva']
        verbose_name = 'evento de la reserva'
        verbose_name_plural = 'eventos de la reserva'

    def __str__(self):
        return f'{self.reserva.codigo_reserva}: {self.accion_reserva}'


class ReprogramacionReserva(models.Model):
    id_reprogramacion = models.AutoField(primary_key=True)
    reserva = models.ForeignKey(Reserva, on_delete=models.CASCADE, db_column='id_reserva', related_name='reprogramaciones')
    propuesta_por = models.ForeignKey('cuentas.Usuario', on_delete=models.PROTECT, db_column='id_usuario_propone', related_name='+')
    motivo_reprogramacion = models.TextField()
    nueva_fecha_llegada = models.DateField(blank=True, null=True)
    nueva_fecha_salida = models.DateField(blank=True, null=True)
    nueva_fecha_actividad = models.DateField(blank=True, null=True)
    nueva_hora_inicio_actividad = models.TimeField(blank=True, null=True)
    estado_reprogramacion = models.CharField(max_length=20, choices=opciones.EstadoReprogramacion.choices,
                                             default=opciones.EstadoReprogramacion.PENDIENTE)
    fecha_hora_propuesta = models.DateTimeField(default=timezone.now)
    fecha_hora_respuesta = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'reprogramaciones_reserva'
        ordering = ['-fecha_hora_propuesta']
        verbose_name = 'reprogramación de reserva'
        verbose_name_plural = 'reprogramaciones de reserva'
        constraints = [
            models.CheckConstraint(
                condition=(Q(nueva_fecha_llegada__isnull=False, nueva_fecha_salida__isnull=False, nueva_fecha_actividad__isnull=True)
                           | Q(nueva_fecha_llegada__isnull=True, nueva_fecha_salida__isnull=True,
                               nueva_fecha_actividad__isnull=False, nueva_hora_inicio_actividad__isnull=False)),
                name='reprogramacion_de_unidad_o_de_actividad',
            ),
            models.CheckConstraint(
                condition=Q(nueva_fecha_llegada__isnull=True) | Q(nueva_fecha_salida__gte=F('nueva_fecha_llegada')),
                name='reprogramacion_salida_no_antes_de_llegada',
            ),
        ]

    def __str__(self):
        return f'Reprogramación de {self.reserva.codigo_reserva}'


class OrdenPagoReserva(models.Model):
    id_orden_pago_reserva = models.AutoField(primary_key=True)
    reserva = models.ForeignKey(Reserva, on_delete=models.PROTECT, db_column='id_reserva', related_name='ordenes_pago')
    clave_idempotencia = models.CharField(max_length=36, unique=True, default=_nuevo_uuid, editable=False)
    modo_pago_mercado_pago = models.CharField(max_length=8, choices=[('demo', 'Demo (simulado)'), ('test', 'Prueba de Mercado Pago')])
    id_orden_mercado_pago = models.CharField(max_length=100, unique=True, blank=True, null=True)
    url_checkout = models.URLField(max_length=1000, blank=True)
    estado_orden_mercado_pago = models.CharField(max_length=40, default='local')
    monto_orden_pesos = models.IntegerField()
    datos_solicitud_orden = models.JSONField(default=dict)
    fecha_hora_creacion_orden = models.DateTimeField(auto_now_add=True)
    fecha_hora_actualizacion_orden = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ordenes_pago_reserva'
        ordering = ['fecha_hora_creacion_orden']
        constraints = [models.CheckConstraint(condition=models.Q(monto_orden_pesos__gt=0), name='orden_reserva_monto_mayor_que_cero')]

    def __str__(self):
        return f'{self.reserva.codigo_reserva} · {self.estado_orden_mercado_pago}'
