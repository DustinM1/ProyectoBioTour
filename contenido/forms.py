from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import Anuncio, Banner, CampanaDescuento, VersionTerminos


class CampoFechaHora(forms.DateTimeInput):

    input_type = "datetime-local"

    def __init__(self, attrs=None):
        super().__init__(attrs, format="%Y-%m-%dT%H:%M")


class FechasSinPasado:
    """Inicio y término de algo que se va a mostrar: nada empieza ni termina en el pasado.

    Un inicio que ya pasó solo se acepta si no se cambió (por ejemplo, al editar un banner que ya se ve).
    """

    campo_inicio = campo_fin = None
    TOLERANCIA = timedelta(minutes=10)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        inicio, fin = self.fields.get(self.campo_inicio), self.fields.get(self.campo_fin)
        if fin is not None:
            fin.widget.attrs.update({"data-no-pasado": ""})
            if inicio is not None:
                fin.widget.attrs["data-despues-de"] = f"id_{self.campo_inicio}"
        if inicio is not None and self.instance._state.adding:
            inicio.widget.attrs["data-no-pasado"] = ""

    def clean(self):
        datos = super().clean()
        ahora = timezone.now()
        inicio = datos.get(self.campo_inicio) if self.campo_inicio else None
        fin = datos.get(self.campo_fin) if self.campo_fin else None
        if inicio and self.campo_inicio in self.changed_data and inicio < ahora - self.TOLERANCIA:
            self.add_error(self.campo_inicio, "No puede empezar en un día u hora que ya pasó.")
        if fin and self.campo_fin in self.changed_data and fin <= ahora:
            self.add_error(self.campo_fin, "No puede terminar en un día u hora que ya pasó.")
        if inicio and fin and fin < inicio and self.campo_fin not in self.errors:
            self.add_error(self.campo_fin, "El fin no puede ser anterior al inicio.")
        return datos


class FormularioBanner(FechasSinPasado, forms.ModelForm):
    campo_inicio, campo_fin = "fecha_hora_inicio_banner", "fecha_hora_fin_banner"

    class Meta:
        model = Banner
        fields = ["imagen_banner", "titulo_banner", "texto_banner", "fecha_hora_inicio_banner", "fecha_hora_fin_banner", "orden_en_carrusel", "banner_activo"]
        widgets = {"fecha_hora_inicio_banner": CampoFechaHora(), "fecha_hora_fin_banner": CampoFechaHora()}


class FormularioCampana(FechasSinPasado, forms.ModelForm):
    campo_inicio, campo_fin = "fecha_hora_inicio_campana", "fecha_hora_fin_campana"

    class Meta:
        model = CampanaDescuento
        fields = ["nombre_campana", "tipo_descuento", "valor_descuento", "fecha_hora_inicio_campana", "fecha_hora_fin_campana", "campana_activa"]
        widgets = {"fecha_hora_inicio_campana": CampoFechaHora(), "fecha_hora_fin_campana": CampoFechaHora()}


class FormularioAnuncio(FechasSinPasado, forms.ModelForm):
    campo_inicio, campo_fin = "fecha_hora_inicio_anuncio", "fecha_hora_fin_anuncio"

    class Meta:
        model = Anuncio
        fields = ["titulo_anuncio", "texto_anuncio", "imagen_anuncio", "enlace_boton_anuncio", "campana_descuento", "fecha_hora_inicio_anuncio", "fecha_hora_fin_anuncio", "orden_en_carrusel", "anuncio_activo"]
        widgets = {"fecha_hora_inicio_anuncio": CampoFechaHora(), "fecha_hora_fin_anuncio": CampoFechaHora()}

    def clean_enlace_boton_anuncio(self):
        from config.enlaces import validar_enlace
        return validar_enlace(self.cleaned_data.get("enlace_boton_anuncio"))


class FormularioVersionTerminos(FechasSinPasado, forms.ModelForm):
    campo_inicio = "fecha_hora_vigencia_terminos"

    class Meta:
        model = VersionTerminos
        fields = ["publico_de_terminos", "numero_version", "archivo_pdf_terminos", "fecha_hora_vigencia_terminos", "pedir_nueva_aceptacion"]
        widgets = {"fecha_hora_vigencia_terminos": CampoFechaHora()}


class FormularioAceptarTerminos(forms.Form):
    acepto = forms.BooleanField(label="Leí y acepto los términos y condiciones")
