"""Modelos de la app cuentas.

Tablas usuarios, viajeros y emprendedores (base de datos v6).
Como pidió el profesor, usuarios es solo para iniciar sesión, y se conecta
uno a uno con viajeros y con emprendedores.
"""
from datetime import timedelta

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .opciones import (
    CategoriaTributaria,
    EstadoCuenta,
    EstadoPermisos,
    EstadoPostulacion,
    EstadoRevisionTributaria,
    RecordatorioVisita,
    RolUsuario,
    SituacionTributaria,
    TipoMedidaCuenta,
    TratamientoIva,
)
from .validadores import normalizar_rut


class GestorUsuarios(BaseUserManager):
    """Crea usuarios. Django lo usa, por ejemplo, en el comando createsuperuser."""

    use_in_migrations = True

    def _crear_usuario(self, correo_usuario, password, **campos):
        if not correo_usuario:
            raise ValueError("El correo es obligatorio.")
        # El correo siempre se guarda en minúsculas, para que no existan dos cuentas
        # con el mismo correo escrito distinto
        correo_usuario = self.normalize_email(correo_usuario).lower()
        usuario = self.model(correo_usuario=correo_usuario, **campos)
        if password:
            usuario.set_password(password)  # Guarda la contraseña cifrada, nunca el texto
        else:
            usuario.set_unusable_password()  # Cuenta sin contraseña todavía
        usuario.save(using=self._db)
        return usuario

    def create_user(self, correo_usuario, password=None, rol_usuario=RolUsuario.VIAJERO, **campos):
        # El rol también se puede pasar como tercer dato, como lo usa el equipo B:
        # create_user("pilar@nativo.cl", "clave", RolUsuario.EMPRENDEDOR)
        return self._crear_usuario(correo_usuario, password, rol_usuario=rol_usuario, **campos)

    def create_superuser(self, correo_usuario, password=None, **campos):
        # En BioTour el "superusuario" es la administradora
        campos["rol_usuario"] = RolUsuario.ADMINISTRADORA
        campos.setdefault("correo_verificado", True)
        return self._crear_usuario(correo_usuario, password, **campos)

    def get_by_natural_key(self, correo_usuario):
        # Permite iniciar sesión aunque se escriba el correo con mayúsculas
        return self.get(correo_usuario__iexact=correo_usuario)


class Usuario(AbstractBaseUser):
    """Una fila por persona con cuenta: viajero, emprendedor o administradora."""

    id_usuario = models.AutoField(primary_key=True)
    correo_usuario = models.EmailField("correo", max_length=150, unique=True)

    # AbstractBaseUser ya trae "password" y "last_login".
    # Los volvemos a declarar solo para que sus columnas tengan los nombres de la v6.
    password = models.CharField(
        "contraseña cifrada", max_length=255, db_column="contrasena_cifrada", blank=True
    )
    last_login = models.DateTimeField(
        "último ingreso", db_column="fecha_hora_ultimo_ingreso", null=True, blank=True
    )

    rol_usuario = models.CharField("rol", max_length=20, choices=RolUsuario.choices)
    estado_cuenta = models.CharField(
        "estado de la cuenta",
        max_length=20,
        choices=EstadoCuenta.choices,
        default=EstadoCuenta.ACTIVA,
    )
    correo_verificado = models.BooleanField("correo verificado", default=False)
    fecha_hora_verificacion_correo = models.DateTimeField(
        "verificación del correo", null=True, blank=True
    )
    fecha_hora_registro_cuenta = models.DateTimeField("registro de la cuenta", default=timezone.now)

    objects = GestorUsuarios()

    # Con qué campo se inicia sesión
    USERNAME_FIELD = "correo_usuario"
    EMAIL_FIELD = "correo_usuario"
    # Campos que createsuperuser pregunta además del correo y la contraseña
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "usuarios"
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return self.correo_usuario

    # --- Lo que Django necesita saber de cada usuario ---

    @property
    def is_active(self):
        """Solo una cuenta activa puede iniciar sesión."""
        return self.estado_cuenta == EstadoCuenta.ACTIVA

    @property
    def es_administradora(self):
        return self.is_active and self.rol_usuario == RolUsuario.ADMINISTRADORA

    @property
    def es_viajero(self):
        return self.rol_usuario == RolUsuario.VIAJERO

    @property
    def es_emprendedor(self):
        return self.rol_usuario == RolUsuario.EMPRENDEDOR

    @property
    def nombre_para_mostrar(self):
        """Nombre corto para saludar en el menú (del equipo B)."""
        if self.es_viajero and hasattr(self, "viajero"):
            return self.viajero.nombre_viajero
        if self.es_emprendedor and hasattr(self, "emprendedor"):
            return self.emprendedor.nombre_contacto
        return self.correo_usuario.split("@")[0]

    @property
    def is_superuser(self):
        return self.is_staff

    @property
    def is_staff(self):
        """Django lo usa para dejar entrar al administrador de Django (/admin)."""
        return self.es_administradora

    def has_perm(self, perm, obj=None):
        # No usamos los permisos finos de Django: la administradora puede todo
        return self.es_administradora

    def has_perms(self, perm_list, obj=None):
        return self.es_administradora

    def has_module_perms(self, app_label):
        return self.es_administradora


class Viajero(models.Model):
    """Datos personales del viajero. El correo está en usuarios."""

    id_viajero = models.AutoField(primary_key=True)
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.PROTECT,  # No se puede borrar un usuario que tiene viajero
        db_column="id_usuario",
        related_name="viajero",
    )
    nombre_viajero = models.CharField("nombre", max_length=100)
    apellido_paterno_viajero = models.CharField("apellido paterno", max_length=100)
    apellido_materno_viajero = models.CharField("apellido materno", max_length=100)
    telefono_viajero = models.CharField("teléfono", max_length=20, blank=True, null=True)

    class Meta:
        db_table = "viajeros"
        verbose_name = "viajero"
        verbose_name_plural = "viajeros"

    def __str__(self):
        return f"{self.nombre_viajero} {self.apellido_paterno_viajero}"

    @property
    def nombre_completo(self):
        return f"{self.nombre_viajero} {self.apellido_paterno_viajero} {self.apellido_materno_viajero}".strip()


class Emprendedor(models.Model):
    """Nace con el formulario Postula tu pyme.

    Mientras postula no tiene cuenta (usuario vacío). Al aprobar la postulación
    se crea su fila en usuarios, se conecta aquí y parte su prueba gratis.
    """

    id_emprendedor = models.AutoField(primary_key=True)
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.PROTECT,
        db_column="id_usuario",
        related_name="emprendedor",
        null=True,
        blank=True,
    )

    # --- Datos del emprendimiento ---
    nombre_emprendimiento = models.CharField("nombre del emprendimiento", max_length=150)
    comuna = models.ForeignKey(
        "catalogos.Comuna", on_delete=models.PROTECT, db_column="id_comuna", related_name="emprendedores"
    )
    otro_tipo_servicio = models.CharField("otro tipo de servicio", max_length=100, blank=True)
    descripcion_emprendimiento = models.TextField("descripción", blank=True)

    # --- Persona de contacto ---
    nombre_contacto = models.CharField("nombre", max_length=100)
    apellido_paterno_contacto = models.CharField("apellido paterno", max_length=100)
    apellido_materno_contacto = models.CharField("apellido materno", max_length=100)
    correo_postulacion = models.EmailField("correo de la postulación", max_length=150)
    telefono_contacto = models.CharField("teléfono", max_length=20)

    # --- Formalización (decide si puede tener reservas y pagos por la página) ---
    situacion_tributaria = models.CharField(
        "situación tributaria", max_length=40, choices=SituacionTributaria.choices
    )
    rut_emprendimiento = models.CharField("RUT", max_length=12, blank=True)
    razon_social = models.CharField("razón social o nombre legal", max_length=150, blank=True)
    representante_legal = models.CharField("representante legal", max_length=150, blank=True)
    giro_tributario = models.CharField("giro o actividad económica", max_length=200, blank=True)
    categoria_tributaria = models.CharField(
        "categoría tributaria", max_length=20, choices=CategoriaTributaria.choices,
        default=CategoriaTributaria.PENDIENTE,
    )
    tratamiento_iva = models.CharField(
        "tratamiento de IVA", max_length=20, choices=TratamientoIva.choices, default=TratamientoIva.PENDIENTE
    )
    estado_permisos = models.CharField(
        "permisos sectoriales", max_length=20, choices=EstadoPermisos.choices, default=EstadoPermisos.PENDIENTE
    )
    estado_revision_tributaria = models.CharField(
        "revisión tributaria",
        max_length=20,
        choices=EstadoRevisionTributaria.choices,
        default=EstadoRevisionTributaria.PENDIENTE,
    )
    fecha_hora_revision_sii = models.DateTimeField("revisión en el SII", null=True, blank=True)
    resultado_revision_sii = models.TextField("resultado de la revisión en el SII", blank=True)
    administradora_revision_sii = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        db_column="id_administradora_revision_sii",
        related_name="revisiones_sii_hechas",
        null=True,
        blank=True,
        verbose_name="revisó el SII",
    )
    publicidad_autorizada = models.BooleanField(
        "publicidad autorizada", default=False, help_text="Pyme no formalizada que puede publicarse solo como publicidad."
    )
    pago_tarjeta_autorizado = models.BooleanField("pago con tarjeta autorizado", default=False)
    fecha_hora_aceptacion_aviso_sin_formalizar = models.DateTimeField(
        "aceptó el aviso de pyme no formalizada", null=True, blank=True
    )

    # --- Términos aceptados al postular (regla 30) ---
    # En la base de datos v11 son obligatorios. Aquí quedan opcionales para poder cargar
    # datos de ejemplo; el formulario Postula tu pyme los exige (docs/DECISIONES.md).
    version_terminos_al_postular = models.ForeignKey(
        "contenido.VersionTerminos",
        on_delete=models.PROTECT,
        db_column="id_version_terminos_al_postular",
        related_name="+",
        null=True,
        blank=True,
        verbose_name="términos aceptados al postular",
    )
    fecha_hora_aceptacion_terminos_postulacion = models.DateTimeField(
        "aceptó los términos al postular", null=True, blank=True
    )

    # --- Plan y suscripción (reglas 7, 36 y 38) ---
    plan_suscripcion_postulacion = models.ForeignKey(
        "catalogos.PlanSuscripcion",
        on_delete=models.PROTECT,
        db_column="id_plan_suscripcion_postulacion",
        related_name="+",
        verbose_name="plan elegido al postular",
    )
    solicita_cotizacion_plan = models.BooleanField("pidió cotizar BioTour a tu Medida", default=False)
    precio_plan_acordado_pesos = models.PositiveIntegerField(
        "cotización acordada ($)", null=True, blank=True, help_text="Solo BioTour a tu Medida."
    )
    plan_suscripcion_vigente = models.ForeignKey(
        "catalogos.PlanSuscripcion",
        on_delete=models.PROTECT,
        db_column="id_plan_suscripcion_vigente",
        related_name="+",
        null=True,
        blank=True,
        verbose_name="plan pagado vigente",
    )
    plan_suscripcion_siguiente = models.ForeignKey(
        "catalogos.PlanSuscripcion",
        on_delete=models.PROTECT,
        db_column="id_plan_suscripcion_siguiente",
        related_name="+",
        null=True,
        blank=True,
        verbose_name="descenso programado",
    )
    fecha_hora_inicio_prueba = models.DateTimeField("inicio de la prueba gratis", null=True, blank=True)
    dias_prueba_asignados = models.PositiveSmallIntegerField("días de prueba", default=7)
    fecha_hora_inicio_ciclo_plan = models.DateTimeField("inicio del ciclo", null=True, blank=True)
    fecha_hora_fin_ciclo_plan = models.DateTimeField("plan pagado hasta", null=True, blank=True)
    dia_facturacion = models.PositiveSmallIntegerField("día de facturación", null=True, blank=True)
    precio_ciclo_pesos = models.PositiveIntegerField("precio del ciclo ($)", null=True, blank=True)
    fecha_hora_aviso_renovacion = models.DateTimeField("aviso de renovación enviado", null=True, blank=True)
    renovacion_suscripcion_activa = models.BooleanField("renovación activa", default=True)

    # --- Postulación ---
    estado_postulacion = models.CharField(
        "estado de la postulación",
        max_length=20,
        choices=EstadoPostulacion.choices,
        default=EstadoPostulacion.RECIBIDA,
    )
    fecha_hora_visita = models.DateTimeField("visita agendada", null=True, blank=True)
    recordatorio_visita = models.CharField(
        "recordatorio", max_length=20, choices=RecordatorioVisita.choices, blank=True
    )
    fecha_visita_realizada = models.DateField("visita realizada", null=True, blank=True)
    motivo_rechazo_postulacion = models.TextField("motivo del rechazo", blank=True)
    fecha_hora_postulacion = models.DateTimeField("postulación", default=timezone.now)
    fecha_hora_respuesta_postulacion = models.DateTimeField("respuesta", null=True, blank=True)
    administradora_postulacion = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        db_column="id_administradora_postulacion",
        related_name="postulaciones_revisadas",
        null=True,
        blank=True,
        verbose_name="revisó la postulación",
    )

    class Meta:
        db_table = "emprendedores"
        verbose_name = "emprendedor"
        verbose_name_plural = "emprendedores"
        ordering = ["-fecha_hora_postulacion"]
        indexes = [
            models.Index(fields=["estado_postulacion"], name="emp_estado_postulacion_idx"),
            models.Index(
                fields=["situacion_tributaria", "estado_revision_tributaria"],
                name="emp_situacion_revision_idx",
            ),
            models.Index(fields=["fecha_hora_fin_ciclo_plan"], name="emp_fin_ciclo_idx"),
        ]

    def __str__(self):
        return self.nombre_emprendimiento

    # --- Formalización ---

    @property
    def nombre_contacto_completo(self):
        return f"{self.nombre_contacto} {self.apellido_paterno_contacto} {self.apellido_materno_contacto}".strip()

    @property
    def puede_tener_reservas(self):
        """Nombre que usa el código del equipo B. En la v11 es lo mismo que puede_recibir_reservas (regla 16)."""
        return self.puede_recibir_reservas

    @property
    def esta_formalizado(self):
        return self.situacion_tributaria != SituacionTributaria.NO_FORMALIZADO

    @property
    def cumple_requisitos_reservas(self):
        """Regla 16: requisitos tributarios para recibir reservas (prototipo del profesor)."""
        return (
            self.esta_formalizado
            and self.estado_revision_tributaria == EstadoRevisionTributaria.APROBADA
            and self.categoria_tributaria in (CategoriaTributaria.PRIMERA, CategoriaTributaria.AMBAS)
            and self.tratamiento_iva == TratamientoIva.AFECTO
            and self.estado_permisos in (EstadoPermisos.VALIDADO, EstadoPermisos.NO_REQUERIDO)
        )

    # --- Suscripción (regla 7) ---

    @property
    def fecha_hora_fin_prueba(self):
        if not self.fecha_hora_inicio_prueba:
            return None
        return self.fecha_hora_inicio_prueba + timedelta(days=self.dias_prueba_asignados)

    @property
    def en_prueba(self):
        fin = self.fecha_hora_fin_prueba
        return bool(fin and timezone.now() < fin)

    @property
    def plan_pagado(self):
        return bool(
            self.plan_suscripcion_vigente_id
            and self.fecha_hora_fin_ciclo_plan
            and self.fecha_hora_fin_ciclo_plan > timezone.now()
        )

    @property
    def fecha_hora_fin_gracia(self):
        if not self.plan_suscripcion_vigente_id or not self.fecha_hora_fin_ciclo_plan:
            return None
        from pagos.models import ConfiguracionPlanes

        dias = ConfiguracionPlanes.obtener().dias_gracia_pago
        return timezone.localtime(self.fecha_hora_fin_ciclo_plan) + timedelta(days=dias)

    @property
    def en_gracia(self):
        fin_gracia = self.fecha_hora_fin_gracia
        ahora = timezone.now()
        return bool(fin_gracia and self.fecha_hora_fin_ciclo_plan <= ahora < fin_gracia)

    @property
    def acceso_vigente(self):
        """Puede usar la plataforma: aprobada y en prueba, con plan pagado o en gracia."""
        return self.estado_postulacion == EstadoPostulacion.APROBADA and (
            self.plan_pagado or self.en_prueba or self.en_gracia
        )

    @property
    def tiene_cuota_en_revision(self):
        return self.pk is not None and self.cuotas.filter(en_revision=True).exists()

    @property
    def puede_recibir_reservas(self):
        """Regla 16 completa: requisitos tributarios, acceso vigente y sin cuota en revisión."""
        return self.cumple_requisitos_reservas and self.acceso_vigente and not self.tiene_cuota_en_revision

    @property
    def plan_efectivo(self):
        """El plan que se muestra hoy (durante la prueba gratis, Presencia Digital)."""
        if self.plan_pagado or self.en_gracia:
            return self.plan_suscripcion_vigente.nombre_comercial_plan
        if self.en_prueba:
            return "Presencia Digital (prueba gratis)"
        return "Sin plan vigente"

    # --- Reglas que se revisan antes de guardar ---

    def clean(self):
        errores = {}

        if self.esta_formalizado:
            if not self.rut_emprendimiento:
                errores["rut_emprendimiento"] = "El RUT es obligatorio si está formalizado."
            else:
                try:
                    self.rut_emprendimiento = normalizar_rut(self.rut_emprendimiento)
                except ValidationError as error:
                    errores["rut_emprendimiento"] = error.messages
            if not self.razon_social:
                errores["razon_social"] = "Indica el nombre legal o la razón social."
            if self.situacion_tributaria == SituacionTributaria.EMPRESA and not self.representante_legal:
                errores["representante_legal"] = "Indica el representante legal de la empresa."
            if not self.giro_tributario:
                errores["giro_tributario"] = "Indica la actividad económica o giro."
            if self.categoria_tributaria == CategoriaTributaria.PENDIENTE:
                errores["categoria_tributaria"] = "Selecciona la categoría declarada ante el SII."
            elif self.situacion_tributaria == SituacionTributaria.EMPRESA and self.categoria_tributaria in (
                CategoriaTributaria.SEGUNDA,
                CategoriaTributaria.AMBAS,
            ):
                errores["categoria_tributaria"] = "Una empresa declara primera categoría."
            if (
                self.categoria_tributaria == CategoriaTributaria.SEGUNDA
                and self.tratamiento_iva == TratamientoIva.AFECTO
            ):
                errores["tratamiento_iva"] = "Segunda categoría no puede ser afecta a IVA. Revisa lo declarado."
            if self.estado_revision_tributaria == EstadoRevisionTributaria.NO_APLICA:
                errores["estado_revision_tributaria"] = (
                    "Una pyme formalizada debe tener su RUT revisado en el SII."
                )
        else:
            if self.estado_revision_tributaria != EstadoRevisionTributaria.NO_APLICA:
                errores["estado_revision_tributaria"] = (
                    "Una pyme no formalizada no tiene nada que revisar en el SII: debe quedar en No aplica."
                )
            if not self.fecha_hora_aceptacion_aviso_sin_formalizar:
                errores["fecha_hora_aceptacion_aviso_sin_formalizar"] = (
                    "Una pyme no formalizada debe aceptar el aviso de lo que no podrá usar."
                )

        if self.situacion_tributaria == SituacionTributaria.PERSONA_CON_INICIO_ACTIVIDADES:
            self.representante_legal = ""

        if (
            self.estado_postulacion == EstadoPostulacion.RECHAZADA
            and not self.motivo_rechazo_postulacion
        ):
            errores["motivo_rechazo_postulacion"] = "Escribe el motivo del rechazo."

        if errores:
            raise ValidationError(errores)


class SuspensionCuenta(models.Model):
    """Suspensiones y desvinculaciones (términos para prestadores, punto 19).

    Mientras está vigente, usuarios.estado_cuenta = suspendida.
    """

    id_suspension = models.AutoField(primary_key=True)
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        db_column="id_usuario",
        related_name="suspensiones",
        verbose_name="cuenta suspendida",
    )
    tipo_medida_cuenta = models.CharField("medida", max_length=30, choices=TipoMedidaCuenta.choices)
    motivo_suspension = models.TextField("motivo", help_text="Se le informa a la persona.")
    fecha_hora_inicio_suspension = models.DateTimeField("desde", default=timezone.now)
    # Vacío = hasta que la administradora la reactive
    fecha_hora_fin_suspension = models.DateTimeField("hasta", null=True, blank=True)
    administradora = models.ForeignKey(
        Usuario, on_delete=models.PROTECT, db_column="id_administradora", related_name="+"
    )
    fecha_hora_registro_suspension = models.DateTimeField("registrada", default=timezone.now)

    class Meta:
        db_table = "suspensiones_de_cuenta"
        verbose_name = "suspensión de cuenta"
        verbose_name_plural = "suspensiones de cuenta"
        ordering = ["-fecha_hora_inicio_suspension"]

    def __str__(self):
        return f"{self.usuario} · {self.get_tipo_medida_cuenta_display()}"

    def clean(self):
        if (
            self.fecha_hora_fin_suspension
            and self.fecha_hora_inicio_suspension
            and self.fecha_hora_fin_suspension < self.fecha_hora_inicio_suspension
        ):
            raise ValidationError({"fecha_hora_fin_suspension": "El fin no puede ser anterior al inicio."})
        if self.tipo_medida_cuenta == TipoMedidaCuenta.DESVINCULACION_DEFINITIVA and self.fecha_hora_fin_suspension:
            raise ValidationError({"fecha_hora_fin_suspension": "Una desvinculación definitiva no tiene fecha de fin."})

    @property
    def esta_vigente(self):
        ahora = timezone.now()
        return self.fecha_hora_inicio_suspension <= ahora and (
            self.fecha_hora_fin_suspension is None or self.fecha_hora_fin_suspension > ahora
        )


# ---------------------------------------------------------------------------
# Integraciones externas (hechas por el equipo B). Los tokens SIEMPRE se guardan cifrados.
# ---------------------------------------------------------------------------


class IntegracionMercadoPago(models.Model):
    emprendedor = models.OneToOneField(
        Emprendedor, on_delete=models.PROTECT, primary_key=True, db_column="id_emprendedor",
        related_name="integracion_mercado_pago",
    )
    id_cuenta_mercado_pago = models.CharField(max_length=120)
    token_acceso_cifrado = models.TextField()
    token_renovacion_cifrado = models.TextField()
    fecha_hora_expiracion_token = models.DateTimeField()
    conexion_activa = models.BooleanField(default=True)
    fecha_hora_vinculacion = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "integraciones_mercado_pago"
        verbose_name = "integración con Mercado Pago"
        verbose_name_plural = "integraciones con Mercado Pago"


class IntegracionGoogleCalendar(models.Model):
    emprendedor = models.OneToOneField(
        Emprendedor, on_delete=models.PROTECT, primary_key=True, db_column="id_emprendedor",
        related_name="integracion_google_calendar",
    )
    correo_cuenta_google = models.EmailField(max_length=150)
    token_acceso_cifrado = models.TextField()
    token_renovacion_cifrado = models.TextField()
    fecha_hora_expiracion_token = models.DateTimeField()
    sincronizacion_activa = models.BooleanField(default=True)
    fecha_hora_vinculacion = models.DateTimeField(default=timezone.now)
    fecha_hora_ultima_sincronizacion = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "integraciones_google_calendar"
        verbose_name = "integración con Google Calendar"
        verbose_name_plural = "integraciones con Google Calendar"
