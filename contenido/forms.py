"""Formularios del panel para el contenido del portal."""
from django import forms

from .models import Anuncio, Banner, CampanaDescuento, VersionTerminos


class CampoFechaHora(forms.DateTimeInput):
    """Selector de día y hora del navegador. El formato es el que ese selector entiende."""

    input_type = "datetime-local"

    def __init__(self, attrs=None):
        super().__init__(attrs, format="%Y-%m-%dT%H:%M")


class FormularioBanner(forms.ModelForm):
    class Meta:
        model = Banner
        exclude = ["administradora"]  # Se llena sola con quien lo crea
        widgets = {"fecha_hora_inicio_banner": CampoFechaHora(), "fecha_hora_fin_banner": CampoFechaHora()}


class FormularioCampana(forms.ModelForm):
    class Meta:
        model = CampanaDescuento
        exclude = ["administradora"]
        widgets = {"fecha_hora_inicio_campana": CampoFechaHora(), "fecha_hora_fin_campana": CampoFechaHora()}


class FormularioAnuncio(forms.ModelForm):
    class Meta:
        model = Anuncio
        exclude = ["administradora"]
        widgets = {"fecha_hora_inicio_anuncio": CampoFechaHora(), "fecha_hora_fin_anuncio": CampoFechaHora()}


class FormularioVersionTerminos(forms.ModelForm):
    class Meta:
        model = VersionTerminos
        exclude = ["administradora"]
        widgets = {"fecha_hora_vigencia_terminos": CampoFechaHora()}


class FormularioAceptarTerminos(forms.Form):
    acepto = forms.BooleanField(label="Leí y acepto los términos y condiciones")
