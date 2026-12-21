"""Formularios pequeños del panel. No guardan nada solos: solo revisan lo escrito."""
from django import forms

from cuentas.models import Emprendedor
from pagos.models import ConfiguracionPlanes, VideoProducido
from cuentas.opciones import EstadoRevisionTributaria, RecordatorioVisita, TipoMedidaCuenta


class FormularioAgendarVisita(forms.Form):
    fecha_hora_visita = forms.DateTimeField(
        label="Día y hora de la visita",
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
    )
    recordatorio_visita = forms.ChoiceField(label="Recordatorio", choices=RecordatorioVisita.choices)


class FormularioVisitaRealizada(forms.Form):
    fecha_visita_realizada = forms.DateField(
        label="Día de la visita", widget=forms.DateInput(attrs={"type": "date"})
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
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        help_text="Vacío = hasta que la reactives. Una desvinculación definitiva no lleva fecha.",
    )


class FormularioReactivacion(forms.Form):
    motivo = forms.CharField(label="Motivo de la reactivación", widget=forms.Textarea(attrs={"rows": 2}))


class FormularioDatosComerciales(forms.ModelForm):
    """Lo que revisa la administradora además del RUT: decide si la pyme puede recibir reservas (regla 16)."""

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
            "fecha_hora_publicacion_video": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["emprendedor"].queryset = Emprendedor.objects.filter(estado_postulacion="aprobada")
