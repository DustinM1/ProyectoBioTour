from django import forms
from django.db.models import Q
from django.utils import timezone

from catalogos import opciones
from catalogos.models import (
    Categoria, Comodidad, Comuna, CriterioEvaluacion, PlanSuscripcion, PoliticaCancelacion, TipoServicio,
)
from contenido.forms import CampoFechaHora, FechasSinPasado, FormularioCampana
from cuentas.models import Emprendedor
from fichas.models import LugarTuristico, UnidadReservable
from gestion.models import Cupon, LugarEnCampana


class FormularioPlan(forms.ModelForm):
    class Meta:
        model = PlanSuscripcion
        fields = [
            "nombre_comercial_plan", "descripcion_plan", "precio_mensual_pesos", "beneficios_plan",
            "videos_mensuales_incluidos", "orden_en_formulario", "disponible_al_postular",
        ]
        help_texts = {
            "precio_mensual_pesos": "Vacío = precio a medida (se cotiza con cada pyme, como BioTour a tu Medida).",
            "beneficios_plan": "Uno por línea. Así se ven en Postula tu pyme y en Mi plan.",
        }
        widgets = {"beneficios_plan": forms.Textarea(attrs={"rows": 6})}


class FormularioCupon(FechasSinPasado, forms.ModelForm):
    campo_inicio, campo_fin = "fecha_hora_inicio_cupon", "fecha_hora_fin_cupon"

    class Meta:
        model = Cupon
        fields = [
            "codigo_cupon", "descripcion_cupon", "tipo_descuento", "valor_descuento", "alcance_cupon",
            "emprendedor", "unidad_reservable", "nota_acuerdo_pyme", "fecha_hora_inicio_cupon",
            "fecha_hora_fin_cupon", "usos_maximos_cupon", "cupon_activo",
        ]
        labels = {
            "codigo_cupon": "Código", "descripcion_cupon": "Descripción (opcional)", "tipo_descuento": "Tipo de descuento",
            "valor_descuento": "Valor", "alcance_cupon": "Sirve para", "emprendedor": "Emprendedor (si es de uno)",
            "unidad_reservable": "Cabaña o espacio (si es de una sola)", "nota_acuerdo_pyme": "Lo que conversaste con la pyme (opcional)",
            "fecha_hora_inicio_cupon": "Desde", "fecha_hora_fin_cupon": "Hasta (opcional)",
            "usos_maximos_cupon": "Usos como máximo (opcional)", "cupon_activo": "Activo",
        }
        help_texts = {
            "codigo_cupon": "Lo escribe el viajero al reservar. Ej.: VERANO27. Solo letras y números.",
            "valor_descuento": "Si es porcentaje, de 1 a 100. Si es monto fijo, en pesos.",
            "usos_maximos_cupon": "Vacío = sin límite.",
            "alcance_cupon": "El descuento sale de lo que recibe la pyme, por eso el cupón funciona solo cuando ella lo acepta "
                             "en su panel. Para un descuento en muchos lugares, usa una campaña: cada pyme decide si se suma.",
        }
        widgets = {
            "fecha_hora_inicio_cupon": CampoFechaHora(), "fecha_hora_fin_cupon": CampoFechaHora(),
            "nota_acuerdo_pyme": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["emprendedor"].queryset = Emprendedor.objects.filter(estado_postulacion="aprobada").order_by("nombre_emprendimiento")
        self.fields["unidad_reservable"].queryset = UnidadReservable.objects.select_related("lugar").order_by("lugar__nombre_lugar", "nombre_unidad")
        if not self.instance.pk:
            self.fields["fecha_hora_inicio_cupon"].initial = timezone.localtime().replace(second=0, microsecond=0)
        self.fields["alcance_cupon"].choices = [
            (v, t) for v, t in opciones.AlcanceCupon.choices if v != opciones.AlcanceCupon.TODAS_LAS_CABANAS_DE_BIOTOUR]
        if not self.instance.pk:
            self.fields["alcance_cupon"].initial = opciones.AlcanceCupon.TODAS_LAS_CABANAS_DE_UN_EMPRENDEDOR

    def clean_codigo_cupon(self):
        codigo = self.cleaned_data["codigo_cupon"].strip().upper()
        if not codigo.isalnum():
            raise forms.ValidationError("Usa solo letras y números, sin espacios.")
        return codigo

    def clean(self):
        datos = super().clean()
        tipo, valor, alcance = datos.get("tipo_descuento"), datos.get("valor_descuento"), datos.get("alcance_cupon")
        if valor is not None and valor <= 0:
            self.add_error("valor_descuento", "El valor tiene que ser mayor que 0.")
        if tipo == opciones.TipoDescuento.PORCENTAJE and valor and valor > 100:
            self.add_error("valor_descuento", "Un porcentaje no puede ser mayor que 100.")
        if alcance == opciones.AlcanceCupon.TODAS_LAS_CABANAS_DE_UN_EMPRENDEDOR and not datos.get("emprendedor"):
            self.add_error("emprendedor", "Elige el emprendedor.")
        if alcance == opciones.AlcanceCupon.UNA_SOLA_UNIDAD and not datos.get("unidad_reservable"):
            self.add_error("unidad_reservable", "Elige la cabaña o espacio.")
        inicio, fin = datos.get("fecha_hora_inicio_cupon"), datos.get("fecha_hora_fin_cupon")
        if inicio and fin and fin < inicio:
            self.add_error("fecha_hora_fin_cupon", "El fin no puede ser anterior al inicio.")
        if alcance != opciones.AlcanceCupon.TODAS_LAS_CABANAS_DE_UN_EMPRENDEDOR:
            datos["emprendedor"] = None
        if alcance != opciones.AlcanceCupon.UNA_SOLA_UNIDAD:
            datos["unidad_reservable"] = None
        acordado = {"tipo_descuento", "valor_descuento", "alcance_cupon", "emprendedor", "unidad_reservable",
                    "fecha_hora_inicio_cupon", "fecha_hora_fin_cupon", "usos_maximos_cupon"}
        if self.instance.pk and acordado & set(self.changed_data):
            self.instance.fecha_hora_aceptacion_pyme = None
        return datos

    def despues_de_guardar(self, cupon, nuevo):
        from cuentas.avisos import crear_aviso
        pyme = cupon.emprendedor_del_cupon
        if pyme and cupon.cupon_activo and cupon.fecha_hora_aceptacion_pyme is None:
            crear_aviso(pyme.usuario, "cupon_por_aceptar",
                        f"BioTour te propone el cupón {cupon.codigo_cupon} ({cupon.etiqueta}). El descuento sale de lo que recibes, "
                        "por eso funciona solo si lo aceptas en Mis lugares › Campañas y cupones.")


class FormularioCampanaConLugares(FormularioCampana):
    lugares = forms.ModelMultipleChoiceField(
        label="Lugares que entran en la campaña", required=False, widget=forms.CheckboxSelectMultiple,
        queryset=LugarTuristico.objects.none(),
        help_text="Los que marques reciben una invitación y entran cuando la pyme acepta (el descuento sale de lo que ella recibe). "
                  "Además, cualquier pyme puede sumarse sola desde su panel mientras la campaña no termine.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["lugares"].queryset = LugarTuristico.objects.filter(
            Q(estado_lugar=opciones.EstadoLugar.PUBLICADO) | Q(campanas__campana_descuento=self.instance.pk or 0)
        ).select_related("comuna").distinct().order_by("nombre_lugar")
        if self.instance.pk:
            self.fields["lugares"].initial = list(self.instance.lugares_en_campana.values_list("lugar_id", flat=True))

    def save(self, commit=True):
        campana = super().save(commit=commit)
        if commit:
            self.guardar_lugares(campana)
        return campana

    def guardar_lugares(self, campana):
        from cuentas.avisos import crear_aviso
        elegidos = {l.pk for l in self.cleaned_data.get("lugares", [])}
        actuales = set(campana.lugares_en_campana.values_list("lugar_id", flat=True))
        campana.lugares_en_campana.filter(lugar_id__in=actuales - elegidos).delete()
        invitados = []
        if {"tipo_descuento", "valor_descuento", "fecha_hora_inicio_campana", "fecha_hora_fin_campana"} & set(self.changed_data):
            para_reaceptar = campana.lugares_en_campana.filter(estado_participacion=opciones.ParticipacionCampana.ACEPTADA)
            invitados += [e.lugar for e in para_reaceptar.select_related("lugar__emprendedor__usuario")]
            para_reaceptar.update(estado_participacion=opciones.ParticipacionCampana.INVITADA, fecha_hora_respuesta_pyme=None)
        for id_lugar in elegidos - actuales:
            entrada = LugarEnCampana.objects.create(campana_descuento=campana, lugar_id=id_lugar,
                                                    estado_participacion=opciones.ParticipacionCampana.INVITADA)
            invitados.append(entrada.lugar)
        for lugar in invitados:
            crear_aviso(lugar.emprendedor.usuario, "invitacion_campana",
                        f"BioTour te invita a la campaña {campana.nombre_campana} ({campana.etiqueta}) con {lugar}. "
                        "El descuento sale de lo que recibes; tu lugar entra solo si aceptas en Mis lugares › Campañas y cupones.",
                        lugar=lugar)


class FormularioComuna(forms.ModelForm):
    class Meta:
        model = Comuna
        fields = ["nombre_comuna", "comuna_activa"]
        help_texts = {"comuna_activa": "Solo las activas aparecen en la página y en Postula tu pyme."}


class FormularioCategoria(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre_categoria", "icono_categoria", "categoria_activa"]
        widgets = {"icono_categoria": forms.RadioSelect}
        help_texts = {
            "icono_categoria": "Toca el dibujo que mejor represente la categoría. Se ve en la portada y en la búsqueda.",
            "categoria_activa": "Solo las activas aparecen en la portada (¿Qué te gustaría hacer?).",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["icono_categoria"].required = False
        self.fields["icono_categoria"].choices = [c for c in self.fields["icono_categoria"].choices if c[0]]

    def clean_icono_categoria(self):
        # Si no se elige, se mantiene el que tenía o se deduce del nombre.
        from portal.templatetags.biotour import icono_categoria
        elegido = self.cleaned_data.get("icono_categoria")
        if elegido:
            return elegido
        return self.instance.icono_categoria or icono_categoria(self.data.get("nombre_categoria", ""))


class FormularioTipoServicio(forms.ModelForm):
    class Meta:
        model = TipoServicio
        fields = ["nombre_tipo_servicio", "grupo_tipo_servicio", "tipo_servicio_activo"]


class FormularioComodidad(forms.ModelForm):
    class Meta:
        model = Comodidad
        fields = ["nombre_comodidad", "comodidad_activa"]


class FormularioCriterio(forms.ModelForm):
    class Meta:
        model = CriterioEvaluacion
        fields = ["nombre_criterio", "descripcion_criterio", "orden_en_formulario", "criterio_activo"]


class FormularioPolitica(forms.ModelForm):
    class Meta:
        model = PoliticaCancelacion
        fields = ["nombre_politica", "detalle_reembolso", "politica_activa"]
        labels = {"nombre_politica": "Nombre", "detalle_reembolso": "Explicación para el viajero", "politica_activa": "Activa"}
        help_texts = {"nombre_politica": 'Ej.: "Moderada 2027".', "politica_activa": "Solo las activas las pueden elegir las pymes."}
        widgets = {"detalle_reembolso": forms.Textarea(attrs={"rows": 3})}


class FormularioTramo(forms.Form):
    dias = forms.IntegerField(label="Desde cuántos días antes", min_value=0, required=False,
                              help_text="0 = con menos tiempo que el tramo anterior.")
    porcentaje = forms.IntegerField(label="Se devuelve (%)", min_value=0, max_value=100, required=False)


TramosFormset = forms.formset_factory(FormularioTramo, extra=1, max_num=6)


class FormularioSancion(forms.Form):
    tipo_sancion = forms.ChoiceField(label="Tipo", choices=opciones.TipoSancionLugar.choices)
    motivo = forms.CharField(label="Motivo", widget=forms.Textarea(attrs={"rows": 3}), help_text="La pyme lo va a ver.")
    hasta = forms.DateTimeField(label="Hasta (opcional)", required=False, widget=CampoFechaHora(),
                                help_text="Vacío = hasta que la levantes o apruebes una solicitud para volver.")

    def clean_hasta(self):
        hasta = self.cleaned_data.get("hasta")
        if hasta and hasta <= timezone.now():
            raise forms.ValidationError("La fecha tiene que ser futura.")
        return hasta


class FormularioMotivo(forms.Form):
    motivo = forms.CharField(label="Motivo", widget=forms.Textarea(attrs={"rows": 2}))


class FormularioVideoMes(forms.Form):
    titulo = forms.CharField(label="Título del video", max_length=150)
    enlace = forms.CharField(label="Enlace del video (opcional)", max_length=255, required=False,
                             help_text="Ej.: el enlace de la publicación en Instagram.")
    redes = forms.CharField(label="Redes donde se publicó (opcional)", max_length=150, required=False,
                            help_text="Ej.: Instagram, Facebook.")

    def clean_enlace(self):
        from config.enlaces import validar_enlace
        return validar_enlace(self.cleaned_data.get("enlace"))


class FormularioDatosBioTour(forms.ModelForm):
    class Meta:
        from contenido.models import DatosBioTour
        model = DatosBioTour
        fields = ["telefono_biotour", "whatsapp_biotour", "correo_biotour",
                  "instagram_biotour", "facebook_biotour", "tiktok_biotour", "youtube_biotour"]
