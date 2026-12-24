from django import forms

from cuentas.models import Emprendedor
from pagos.models import ConfiguracionPlanes, VideoProducido
from cuentas.opciones import EstadoRevisionTributaria, RecordatorioVisita, TipoMedidaCuenta


class FormularioAgendarVisita(forms.Form):
    fecha_hora_visita = forms.DateTimeField(
        label="Día y hora de la visita",
        widget=forms.DateTimeInput(attrs={"type": "datetime-local", "data-no-pasado": ""}),
    )
    recordatorio_visita = forms.ChoiceField(label="Recordatorio", choices=RecordatorioVisita.choices)


class FormularioVisitaRealizada(forms.Form):
    fecha_visita_realizada = forms.DateField(
        label="Día de la visita", widget=forms.DateInput(attrs={"type": "date", "data-no-futuro": ""})
    )


class FormularioRevisionSii(forms.Form):
    resultado = forms.ChoiceField(
        label="Resultado",
        choices=[
            (EstadoRevisionTributaria.APROBADA, "Aprobada: los datos calzan con el SII"),
            (EstadoRevisionTributaria.RECHAZADA, "Rechazada: los datos no calzan"),
        ],
        widget=forms.RadioSelect,
    )
    detalle = forms.CharField(
        label="Qué encontraste en el SII",
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Ej.: inicio de actividades vigente, giro de alojamiento turístico.",
    )


class FormularioRechazo(forms.Form):
    motivo = forms.CharField(
        label="Motivo del rechazo",
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Se le envía a la pyme.",
    )


class FormularioSuspension(forms.Form):
    tipo_medida_cuenta = forms.ChoiceField(label="Medida", choices=TipoMedidaCuenta.choices)
    motivo = forms.CharField(
        label="Motivo", widget=forms.Textarea(attrs={"rows": 3}), help_text="Se le envía a la persona."
    )
    fecha_hora_fin = forms.DateTimeField(
        label="Hasta",
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local", "data-no-pasado": ""}),
        help_text="Vacío = hasta que la reactives. Una desvinculación definitiva no lleva fecha.",
    )


class FormularioReactivacion(forms.Form):
    motivo = forms.CharField(label="Motivo de la reactivación", widget=forms.Textarea(attrs={"rows": 2}))


class FormularioDatosComerciales(forms.ModelForm):
    """Datos que Catalina completa después de revisar a la pyme.

    Solo se muestran los campos que aplican: una pyme no formalizada no tiene categoría
    tributaria ni IVA, y la cotización solo existe en el plan BioTour a tu Medida.
    """

    class Meta:
        model = Emprendedor
        fields = [
            "categoria_tributaria",
            "tratamiento_iva",
            "estado_permisos",
            "publicidad_autorizada",
            "pago_tarjeta_autorizado",
            "precio_plan_acordado_pesos",
        ]
        labels = {
            "categoria_tributaria": "¿En qué categoría tributa en el SII?",
            "tratamiento_iva": "¿Cobra IVA?",
            "estado_permisos": "Permisos del lugar (sanitarios, municipales u otros)",
            "publicidad_autorizada": "Mostrarla en el portal solo como publicidad",
            "pago_tarjeta_autorizado": "Permitir que sus viajeros paguen con tarjeta (Mercado Pago)",
            "precio_plan_acordado_pesos": "Precio mensual acordado para BioTour a tu Medida ($)",
        }
        help_texts = {
            "categoria_tributaria": "Se ve en la carpeta tributaria o en el inicio de actividades. Para recibir reservas debe ser Primera categoría o Primera y segunda.",
            "tratamiento_iva": "Para recibir reservas debe estar Afecto a IVA, porque BioTour muestra los precios con IVA incluido.",
            "estado_permisos": "Valídalo en la visita. Si el lugar no necesita permisos especiales, marca No requerido.",
            "publicidad_autorizada": "La pyme no está formalizada, así que no puede recibir reservas. Si marcas esta casilla, su lugar aparece en el portal con el aviso Solo publicidad y el viajero la contacta directo.",
            "pago_tarjeta_autorizado": "Si no lo marcas, sus viajeros solo pueden pagar por transferencia.",
            "precio_plan_acordado_pesos": "Lo que se cobrará cada mes. Escríbelo sin puntos, por ejemplo 30000.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        pyme = self.instance
        if pyme.esta_formalizado:
            self.fields.pop("publicidad_autorizada")
        else:
            for campo in ("categoria_tributaria", "tratamiento_iva", "pago_tarjeta_autorizado"):
                self.fields.pop(campo)
        plan_a_medida = pyme.solicita_cotizacion_plan or any(
            getattr(plan, "codigo_plan", None) == "medida"
            for plan in (pyme.plan_suscripcion_postulacion, getattr(pyme, "plan_suscripcion_vigente", None))
        )
        if not plan_a_medida and not pyme.precio_plan_acordado_pesos:
            self.fields.pop("precio_plan_acordado_pesos")


class FormularioConfiguracionPlanes(forms.ModelForm):
    class Meta:
        model = ConfiguracionPlanes
        fields = [
            "dias_prueba_gratis",
            "dias_gracia_pago",
            "dias_aviso_renovacion",
            "cambios_plan_por_ciclo",
            "prorratear_ascenso_plan",
        ]


class FormularioVideo(forms.ModelForm):
    class Meta:
        model = VideoProducido
        fields = [
            "emprendedor",
            "fecha_mes_video",
            "titulo_video_producido",
            "enlace_video_producido",
            "redes_publicacion_video",
            "fecha_hora_publicacion_video",
        ]
        widgets = {
            "fecha_mes_video": forms.DateInput(attrs={"type": "date"}),
            "fecha_hora_publicacion_video": forms.DateTimeInput(attrs={"type": "datetime-local", "data-no-futuro": ""}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["emprendedor"].queryset = Emprendedor.objects.filter(estado_postulacion="aprobada")
