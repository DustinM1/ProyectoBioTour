from django import forms

from .models import Anuncio, Banner, CampanaDescuento, VersionTerminos


class CampoFechaHora(forms.DateTimeInput):

    input_type = "datetime-local"

    def __init__(self, attrs=None):
        super().__init__(attrs, format="%Y-%m-%dT%H:%M")


class FormularioBanner(forms.ModelForm):
    class Meta:
        model = Banner
        fields = ["imagen_banner", "titulo_banner", "texto_banner", "fecha_hora_inicio_banner", "fecha_hora_fin_banner", "orden_en_carrusel", "banner_activo"]
        widgets = {"fecha_hora_inicio_banner": CampoFechaHora(), "fecha_hora_fin_banner": CampoFechaHora()}


class FormularioCampana(forms.ModelForm):
    class Meta:
        model = CampanaDescuento
        fields = ["nombre_campana", "tipo_descuento", "valor_descuento", "fecha_hora_inicio_campana", "fecha_hora_fin_campana", "campana_activa"]
        widgets = {"fecha_hora_inicio_campana": CampoFechaHora(), "fecha_hora_fin_campana": CampoFechaHora()}


class FormularioAnuncio(forms.ModelForm):
    class Meta:
        model = Anuncio
        fields = ["titulo_anuncio", "texto_anuncio", "imagen_anuncio", "enlace_boton_anuncio", "campana_descuento", "fecha_hora_inicio_anuncio", "fecha_hora_fin_anuncio", "orden_en_carrusel", "anuncio_activo"]
        widgets = {"fecha_hora_inicio_anuncio": CampoFechaHora(), "fecha_hora_fin_anuncio": CampoFechaHora()}

    def clean_enlace_boton_anuncio(self):
        from config.enlaces import validar_enlace
        return validar_enlace(self.cleaned_data.get("enlace_boton_anuncio"))


class FormularioVersionTerminos(forms.ModelForm):
    class Meta:
        model = VersionTerminos
        fields = ["publico_de_terminos", "numero_version", "archivo_pdf_terminos", "fecha_hora_vigencia_terminos", "pedir_nueva_aceptacion"]
        widgets = {"fecha_hora_vigencia_terminos": CampoFechaHora()}


class FormularioAceptarTerminos(forms.Form):
    acepto = forms.BooleanField(label="Leí y acepto los términos y condiciones")
