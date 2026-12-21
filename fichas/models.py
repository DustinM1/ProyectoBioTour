"""
FICHAS (modelo 9.5).

Tablas: lugares_turisticos, unidades_reservables, servicios_recreativos,
servicios_complementarios, servicios_complementarios_compatibles,
categorias_del_lugar, fotos_del_lugar, videos_del_lugar, fechas_bloqueadas,
resenas_google, lugares_favoritos.
"""
import datetime
from decimal import Decimal

from django.db import models
from django.db.models import Avg, Count, Q
from django.utils import timezone

from catalogos import opciones


# ---------------------------------------------------------------------------
# lugares_turisticos (la ficha pública)
# ---------------------------------------------------------------------------

class LugarTuristicoQuerySet(models.QuerySet):
    def visibles_en_portal(self):
        """Regla 4: publicado y con la cuenta del emprendedor activa."""
        return self.filter(
            estado_lugar=opciones.EstadoLugar.PUBLICADO,
            emprendedor__usuario__estado_cuenta=opciones.EstadoCuenta.ACTIVA,
        )

    def con_calificacion(self):
        """Agrega promedio_biotour y total_evaluaciones (solo evaluaciones publicadas del viajero al lugar)."""
        filtro = Q(
            reservas__evaluaciones__tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
            reservas__evaluaciones__estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
        )
        return self.annotate(
            promedio_biotour=Avg('reservas__evaluaciones__estrellas_generales', filter=filtro),
            total_evaluaciones=Count('reservas__evaluaciones', filter=filtro),
        )


class LugarTuristico(models.Model):
    id_lugar = models.AutoField(primary_key=True)
    emprendedor = models.ForeignKey('cuentas.Emprendedor', on_delete=models.PROTECT, db_column='id_emprendedor', related_name='lugares')
    nombre_lugar = models.CharField(max_length=150)
    descripcion_lugar = models.TextField(blank=True, null=True)
    sector_lugar = models.CharField(max_length=100, blank=True, null=True)
    comuna = models.ForeignKey('catalogos.Comuna', on_delete=models.PROTECT, db_column='id_comuna', related_name='lugares')
    direccion_lugar = models.CharField(max_length=255, blank=True, null=True, help_text='Visible solo con sesión iniciada')
    telefono_lugar = models.CharField(max_length=20, blank=True, null=True, help_text='Visible solo con sesión iniciada')
    whatsapp_lugar = models.CharField(max_length=20, blank=True, null=True, help_text='Visible solo con sesión iniciada')
    latitud_lugar = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitud_lugar = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    reservas_habilitadas = models.BooleanField(default=False)
    politica_cancelacion = models.ForeignKey(
        'catalogos.PoliticaCancelacion', on_delete=models.PROTECT, db_column='id_politica_cancelacion',
        related_name='lugares', blank=True, null=True,
    )
    banco_cuenta = models.CharField(max_length=80, blank=True, null=True)
    tipo_cuenta_bancaria = models.CharField(max_length=40, blank=True, null=True)
    numero_cuenta_bancaria = models.CharField(max_length=40, blank=True, null=True)
    titular_cuenta_bancaria = models.CharField(max_length=100, blank=True, null=True)
    rut_titular_cuenta = models.CharField(max_length=12, blank=True, null=True)
    estado_lugar = models.CharField(max_length=40, choices=opciones.EstadoLugar.choices, default=opciones.EstadoLugar.BORRADOR)
    verificado_en_visita = models.BooleanField(default=False)
    id_lugar_en_google_maps = models.CharField(max_length=120, blank=True, null=True)
    calificacion_google = models.DecimalField(max_digits=2, decimal_places=1, blank=True, null=True)
    total_resenas_google = models.IntegerField(blank=True, null=True)
    fecha_hora_sincronizacion_google = models.DateTimeField(blank=True, null=True)
    fecha_hora_creacion_ficha = models.DateTimeField(default=timezone.now)
    fecha_hora_primera_publicacion = models.DateTimeField(blank=True, null=True)

    objects = LugarTuristicoQuerySet.as_manager()

    class Meta:
        db_table = 'lugares_turisticos'
        verbose_name = 'lugar turístico'
        verbose_name_plural = 'lugares turísticos'
        indexes = [
            models.Index(fields=['estado_lugar', 'comuna'], name='lugares_estado_comuna_idx'),
            models.Index(fields=['estado_lugar', 'reservas_habilitadas'], name='lugares_estado_reservas_idx'),
        ]
        constraints = [
            # Regla 23 (parte que la base puede revisar): con reservas habilitadas, la política es obligatoria.
            models.CheckConstraint(
                condition=Q(reservas_habilitadas=False) | Q(politica_cancelacion__isnull=False),
                name='lugar_con_reservas_tiene_politica',
            ),
        ]

    def __str__(self):
        return self.nombre_lugar

    @property
    def datos_bancarios_completos(self):
        return all([self.banco_cuenta, self.tipo_cuenta_bancaria, self.numero_cuenta_bancaria,
                    self.titular_cuenta_bancaria, self.rut_titular_cuenta])

    @property
    def foto_principal(self):
        """La foto general (sin unidad ni actividad) con menor orden_en_galeria."""
        return self.fotos.filter(unidad_reservable__isnull=True, servicio_recreativo__isnull=True).order_by('orden_en_galeria').first()

    def servicios_para(self, unidad=None, actividad=None, solo_pagados=None):
        """
        Servicios complementarios activos que sirven para una unidad o una actividad de este lugar
        (regla 11): los que no tienen filas de compatibilidad (valen para todo el lugar)
        más los que tienen una fila con esa unidad o actividad.
        En actividades no se ofrecen servicios "por noche".
        """
        filtro_modalidad = Q(compatibilidades__isnull=True)
        if unidad is not None:
            filtro_modalidad |= Q(compatibilidades__unidad_reservable=unidad)
        if actividad is not None:
            filtro_modalidad |= Q(compatibilidades__servicio_recreativo=actividad)
        servicios = self.servicios_complementarios.filter(servicio_complementario_activo=True).filter(filtro_modalidad)
        if actividad is not None:
            servicios = servicios.exclude(tipo_cobro_servicio=opciones.TipoCobroServicio.POR_NOCHE)
        if solo_pagados is not None:
            servicios = servicios.filter(es_adicional_pagado=solo_pagados)
        return servicios.distinct().order_by('es_adicional_pagado', 'nombre_servicio_complementario')

    def calificacion_biotour(self):
        """
        Promedio REAL (sin redondear) y cantidad de evaluaciones publicadas del viajero al lugar.
        Devuelve (None, 0) si no tiene: se muestra "Nuevo en BioTour".
        """
        from reservas.models import Evaluacion
        datos = Evaluacion.objects.filter(
            reserva__lugar=self,
            tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
            estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
        ).aggregate(promedio=Avg('estrellas_generales'), total=Count('id_evaluacion'))
        promedio = Decimal(str(datos['promedio'])) if datos['promedio'] is not None else None
        return promedio, datos['total']


# ---------------------------------------------------------------------------
# Modalidades: unidades reservables (alojamientos y espacios) y servicios recreativos (actividades)
# ---------------------------------------------------------------------------

class UnidadReservable(models.Model):
    id_unidad_reservable = models.AutoField(primary_key=True)
    lugar = models.ForeignKey(LugarTuristico, on_delete=models.PROTECT, db_column='id_lugar', related_name='unidades')
    tipo_servicio = models.ForeignKey('catalogos.TipoServicio', on_delete=models.PROTECT, db_column='id_tipo_servicio', related_name='+')
    nombre_unidad = models.CharField(max_length=100)
    descripcion_unidad = models.TextField(blank=True, null=True)
    tipo_ocupacion = models.CharField(max_length=20, choices=opciones.TipoOcupacion.choices, default=opciones.TipoOcupacion.OCUPACION_COMPLETA)
    capacidad_personas = models.IntegerField()
    precio_base_pesos = models.IntegerField(help_text='Por noche, o por jornada en espacios')
    hora_ingreso = models.TimeField(default=datetime.time(15, 0))
    hora_salida = models.TimeField(default=datetime.time(11, 0))
    id_calendario_google = models.CharField(max_length=255, blank=True, null=True)
    unidad_activa = models.BooleanField(default=True)

    class Meta:
        db_table = 'unidades_reservables'
        verbose_name = 'unidad reservable'
        verbose_name_plural = 'unidades reservables'
        constraints = [
            models.CheckConstraint(condition=Q(capacidad_personas__gte=1), name='unidad_capacidad_minima_1'),
            models.CheckConstraint(condition=Q(precio_base_pesos__gt=0), name='unidad_precio_mayor_que_cero'),
        ]

    def __str__(self):
        return f'{self.lugar} — {self.nombre_unidad}'


class ServicioRecreativo(models.Model):
    id_servicio_recreativo = models.AutoField(primary_key=True)
    lugar = models.ForeignKey(LugarTuristico, on_delete=models.PROTECT, db_column='id_lugar', related_name='actividades')
    tipo_servicio = models.ForeignKey('catalogos.TipoServicio', on_delete=models.PROTECT, db_column='id_tipo_servicio', related_name='+')
    nombre_servicio_recreativo = models.CharField(max_length=100)
    descripcion_servicio_recreativo = models.TextField(blank=True, null=True)
    requisitos_participacion = models.TextField(blank=True, null=True)
    condiciones_seguridad = models.TextField(blank=True, null=True)
    tipo_ocupacion = models.CharField(max_length=20, choices=opciones.TipoOcupacion.choices, default=opciones.TipoOcupacion.POR_CUPOS)
    capacidad_personas = models.IntegerField()
    duracion_minutos = models.IntegerField()
    hora_inicio_operacion = models.TimeField(default=datetime.time(9, 0))
    hora_fin_operacion = models.TimeField(default=datetime.time(18, 0))
    precio_base_pesos = models.IntegerField(help_text='Por persona si es por cupos; por grupo si es completa')
    id_calendario_google = models.CharField(max_length=255, blank=True, null=True)
    servicio_recreativo_activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'servicios_recreativos'
        verbose_name = 'actividad (servicio recreativo)'
        verbose_name_plural = 'actividades (servicios recreativos)'
        indexes = [
            models.Index(fields=['lugar', 'servicio_recreativo_activo'], name='actividades_lugar_activa_idx'),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(capacidad_personas__gte=1), name='actividad_capacidad_minima_1'),
            models.CheckConstraint(condition=Q(precio_base_pesos__gt=0), name='actividad_precio_mayor_que_cero'),
            models.CheckConstraint(condition=Q(duracion_minutos__gt=0), name='actividad_duracion_mayor_que_cero'),
            models.CheckConstraint(
                condition=Q(hora_fin_operacion__gt=models.F('hora_inicio_operacion')),
                name='actividad_horario_valido',
            ),
        ]

    def __str__(self):
        return f'{self.lugar} — {self.nombre_servicio_recreativo}'

    def hora_termino(self, hora_inicio):
        """Regla 10: hora_fin_actividad = hora_inicio_actividad + duracion_minutos."""
        inicio = datetime.datetime.combine(datetime.date(2000, 1, 1), hora_inicio)
        return (inicio + datetime.timedelta(minutes=self.duracion_minutos)).time()


# ---------------------------------------------------------------------------
# Servicios complementarios (comodidades incluidas, adicionales pagados y fechas especiales)
# ---------------------------------------------------------------------------

class ServicioComplementario(models.Model):
    id_servicio_complementario = models.AutoField(primary_key=True)
    lugar = models.ForeignKey(LugarTuristico, on_delete=models.PROTECT, db_column='id_lugar', related_name='servicios_complementarios')
    comodidad = models.ForeignKey(
        'catalogos.Comodidad', on_delete=models.PROTECT, db_column='id_comodidad', related_name='+', blank=True, null=True,
    )
    nombre_servicio_complementario = models.CharField(max_length=100)
    descripcion_servicio_complementario = models.TextField(blank=True, null=True)
    es_adicional_pagado = models.BooleanField(default=False)
    precio_servicio_pesos = models.IntegerField(default=0)
    tipo_cobro_servicio = models.CharField(max_length=20, choices=opciones.TipoCobroServicio.choices, default=opciones.TipoCobroServicio.INCLUIDO)
    fecha_inicio_disponibilidad = models.DateField(blank=True, null=True, help_text='Vacío = permanente')
    fecha_fin_disponibilidad = models.DateField(blank=True, null=True, help_text='Vacío = permanente')
    servicio_complementario_activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'servicios_complementarios'
        verbose_name = 'servicio complementario'
        verbose_name_plural = 'servicios complementarios'
        indexes = [
            models.Index(fields=['lugar', 'servicio_complementario_activo'], name='servcomp_lugar_activo_idx'),
            models.Index(fields=['lugar', 'fecha_inicio_disponibilidad', 'fecha_fin_disponibilidad'], name='servcomp_lugar_fechas_idx'),
        ]
        constraints = [
            # Regla 9
            models.CheckConstraint(
                condition=(
                    Q(es_adicional_pagado=False, tipo_cobro_servicio='incluido', precio_servicio_pesos=0)
                    | (Q(es_adicional_pagado=True, precio_servicio_pesos__gt=0) & ~Q(tipo_cobro_servicio='incluido'))
                ),
                name='servcomp_incluido_o_pagado',
            ),
            models.CheckConstraint(
                condition=(
                    Q(fecha_inicio_disponibilidad__isnull=True) | Q(fecha_fin_disponibilidad__isnull=True)
                    | Q(fecha_fin_disponibilidad__gte=models.F('fecha_inicio_disponibilidad'))
                ),
                name='servcomp_fechas_validas',
            ),
        ]

    def __str__(self):
        return self.nombre_servicio_complementario


class ServicioComplementarioCompatible(models.Model):
    """
    Con qué unidades y actividades es compatible cada servicio complementario (punto 9 de Catalina).
    Exactamente una unidad o una actividad por fila. Sin filas = compatible con todo el lugar.
    """
    id_compatibilidad = models.AutoField(primary_key=True)
    servicio_complementario = models.ForeignKey(
        ServicioComplementario, on_delete=models.CASCADE, db_column='id_servicio_complementario', related_name='compatibilidades',
    )
    unidad_reservable = models.ForeignKey(
        UnidadReservable, on_delete=models.CASCADE, db_column='id_unidad_reservable', related_name='servicios_compatibles',
        blank=True, null=True,
    )
    servicio_recreativo = models.ForeignKey(
        ServicioRecreativo, on_delete=models.CASCADE, db_column='id_servicio_recreativo', related_name='servicios_compatibles',
        blank=True, null=True,
    )

    class Meta:
        db_table = 'servicios_complementarios_compatibles'
        verbose_name = 'compatibilidad de servicio'
        verbose_name_plural = 'compatibilidades de servicios'
        constraints = [
            models.UniqueConstraint(fields=['servicio_complementario', 'unidad_reservable'], name='compatible_unico_con_unidad'),
            models.UniqueConstraint(fields=['servicio_complementario', 'servicio_recreativo'], name='compatible_unico_con_actividad'),
            models.CheckConstraint(
                condition=(
                    Q(unidad_reservable__isnull=False, servicio_recreativo__isnull=True)
                    | Q(unidad_reservable__isnull=True, servicio_recreativo__isnull=False)
                ),
                name='compatible_exactamente_una_modalidad',
            ),
        ]


class CategoriaDelLugar(models.Model):
    id_categoria_del_lugar = models.AutoField(primary_key=True)
    lugar = models.ForeignKey(LugarTuristico, on_delete=models.CASCADE, db_column='id_lugar', related_name='categorias_del_lugar')
    categoria = models.ForeignKey('catalogos.Categoria', on_delete=models.PROTECT, db_column='id_categoria', related_name='lugares_en_categoria')

    class Meta:
        db_table = 'categorias_del_lugar'
        verbose_name = 'categoría del lugar'
        verbose_name_plural = 'categorías del lugar'
        constraints = [
            models.UniqueConstraint(fields=['lugar', 'categoria'], name='categoria_unica_por_lugar'),
        ]


# ---------------------------------------------------------------------------
# Fotos y videos
# ---------------------------------------------------------------------------

class FotoDelLugar(models.Model):
    id_foto = models.AutoField(primary_key=True)
    lugar = models.ForeignKey(LugarTuristico, on_delete=models.CASCADE, db_column='id_lugar', related_name='fotos')
    unidad_reservable = models.ForeignKey(
        UnidadReservable, on_delete=models.CASCADE, db_column='id_unidad_reservable', related_name='fotos', blank=True, null=True,
    )
    servicio_recreativo = models.ForeignKey(
        ServicioRecreativo, on_delete=models.CASCADE, db_column='id_servicio_recreativo', related_name='fotos', blank=True, null=True,
    )
    archivo_foto = models.ImageField(upload_to='fotos/%Y/%m/', max_length=255)
    orden_en_galeria = models.IntegerField(default=0, help_text='0 = foto principal')

    class Meta:
        db_table = 'fotos_del_lugar'
        ordering = ['orden_en_galeria', 'id_foto']
        verbose_name = 'foto'
        verbose_name_plural = 'fotos'
        indexes = [
            models.Index(fields=['lugar', 'unidad_reservable', 'orden_en_galeria'], name='fotos_lugar_unidad_idx'),
            models.Index(fields=['lugar', 'servicio_recreativo', 'orden_en_galeria'], name='fotos_lugar_actividad_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(unidad_reservable__isnull=True) | Q(servicio_recreativo__isnull=True),
                name='foto_como_maximo_una_modalidad',
            ),
        ]


class VideoDelLugar(models.Model):
    id_video = models.AutoField(primary_key=True)
    lugar = models.ForeignKey(LugarTuristico, on_delete=models.CASCADE, db_column='id_lugar', related_name='videos')
    unidad_reservable = models.ForeignKey(
        UnidadReservable, on_delete=models.CASCADE, db_column='id_unidad_reservable', related_name='videos', blank=True, null=True,
    )
    servicio_recreativo = models.ForeignKey(
        ServicioRecreativo, on_delete=models.CASCADE, db_column='id_servicio_recreativo', related_name='videos', blank=True, null=True,
    )
    enlace_video = models.URLField(max_length=255)
    plataforma_video = models.CharField(max_length=40, blank=True, null=True, help_text='TikTok o Instagram')

    class Meta:
        db_table = 'videos_del_lugar'
        verbose_name = 'video'
        verbose_name_plural = 'videos'
        constraints = [
            models.CheckConstraint(
                condition=Q(unidad_reservable__isnull=True) | Q(servicio_recreativo__isnull=True),
                name='video_como_maximo_una_modalidad',
            ),
        ]


# ---------------------------------------------------------------------------
# fechas_bloqueadas
# ---------------------------------------------------------------------------

class FechaBloqueada(models.Model):
    id_bloqueo = models.AutoField(primary_key=True)
    unidad_reservable = models.ForeignKey(
        UnidadReservable, on_delete=models.CASCADE, db_column='id_unidad_reservable', related_name='bloqueos', blank=True, null=True,
    )
    servicio_recreativo = models.ForeignKey(
        ServicioRecreativo, on_delete=models.CASCADE, db_column='id_servicio_recreativo', related_name='bloqueos', blank=True, null=True,
    )
    fecha_inicio_bloqueo = models.DateField()
    fecha_fin_bloqueo = models.DateField()
    motivo_bloqueo = models.CharField(max_length=150, blank=True, null=True)
    id_evento_google_calendar = models.CharField(max_length=255, blank=True, null=True)
    fecha_hora_registro_bloqueo = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'fechas_bloqueadas'
        verbose_name = 'fecha bloqueada'
        verbose_name_plural = 'fechas bloqueadas'
        indexes = [
            models.Index(fields=['unidad_reservable', 'fecha_inicio_bloqueo', 'fecha_fin_bloqueo'], name='bloqueos_unidad_fechas_idx'),
            models.Index(fields=['servicio_recreativo', 'fecha_inicio_bloqueo', 'fecha_fin_bloqueo'], name='bloqueos_actividad_fechas_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(unidad_reservable__isnull=False, servicio_recreativo__isnull=True)
                    | Q(unidad_reservable__isnull=True, servicio_recreativo__isnull=False)
                ),
                name='bloqueo_exactamente_una_modalidad',
            ),
            models.CheckConstraint(
                condition=Q(fecha_fin_bloqueo__gte=models.F('fecha_inicio_bloqueo')),
                name='bloqueo_fechas_validas',
            ),
        ]


# ---------------------------------------------------------------------------
# resenas_google
# ---------------------------------------------------------------------------

class ResenaGoogle(models.Model):
    id_resena_google = models.AutoField(primary_key=True)
    lugar = models.ForeignKey(LugarTuristico, on_delete=models.CASCADE, db_column='id_lugar', related_name='resenas_google')
    id_resena_en_google = models.CharField(max_length=120)
    autor_resena_google = models.CharField(max_length=120)
    estrellas_google = models.IntegerField()
    texto_resena_google = models.TextField(blank=True, null=True)
    fecha_hora_publicacion_google = models.DateTimeField(blank=True, null=True)
    fecha_hora_sincronizacion_resena = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'resenas_google'
        verbose_name = 'reseña de Google'
        verbose_name_plural = 'reseñas de Google'
        constraints = [
            models.UniqueConstraint(fields=['lugar', 'id_resena_en_google'], name='resena_google_unica'),
            models.CheckConstraint(condition=Q(estrellas_google__gte=1) & Q(estrellas_google__lte=5), name='resena_google_estrellas_1_a_5'),
        ]


# ---------------------------------------------------------------------------
# lugares_favoritos (portal público)
# ---------------------------------------------------------------------------

class LugarFavorito(models.Model):
    id_lugar_favorito = models.AutoField(primary_key=True)
    viajero = models.ForeignKey('cuentas.Viajero', on_delete=models.CASCADE, db_column='id_viajero', related_name='favoritos')
    lugar = models.ForeignKey(LugarTuristico, on_delete=models.CASCADE, db_column='id_lugar', related_name='favoritos')
    fecha_hora_guardado = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'lugares_favoritos'
        verbose_name = 'lugar favorito'
        verbose_name_plural = 'lugares favoritos'
        constraints = [
            models.UniqueConstraint(fields=['viajero', 'lugar'], name='favorito_unico'),
        ]
