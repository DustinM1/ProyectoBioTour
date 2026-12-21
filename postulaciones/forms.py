"""Formulario público "Postula tu pyme" (RF-11, HU-08)."""
from django import forms
from django.db import transaction
from django.utils import timezone

from contenido.models import VersionTerminos
from contenido.opciones import PublicoDeTerminos
from cuentas.models import Emprendedor
from cuentas.opciones import CategoriaTributaria, EstadoRevisionTributaria, SituacionTributaria, TratamientoIva
from catalogos.models import CodigoPlan, Comodidad, Comuna, PlanSuscripcion, TipoServicio

from .models import ComodidadDelEmprendedor, DocumentoDelEmprendedor, TipoServicioDelEmprendedor
from .validadores import validar_extension_documento, validar_tamano_documento

# Campo del formulario -> texto que se guarda en documentos_del_emprendedor.tipo_documento
# (los tipos son los ejemplos de la base de datos v6)
DOCUMENTOS = {
    "documento_inicio_actividades": "Inicio de actividades",
    "documento_escritura_empresa": "Escritura de la empresa",
}

# Campos que solo tienen sentido si la pyme está formalizada.
# Si no lo está, no se guardan (Ley 21.719: solo los datos necesarios)
CAMPOS_TRIBUTARIOS = ["rut_emprendimiento", "razon_social", "representante_legal", "giro_tributario"]

AVISO_SIN_FORMALIZAR = (
    "Entiendo que, sin inicio de actividades en el SII, mi pyme no podrá recibir reservas ni pagos "
    "por la página, solo aparecer como publicidad si BioTour lo autoriza, y que no podré aprovechar "
    "todos los beneficios del plan. BioTour Emprende puede acompañarme a formalizarme."
)


def campo_documento(etiqueta):
    return forms.FileField(
        label=etiqueta,
        required=False,
        validators=[validar_extension_documento, validar_tamano_documento],
    )


class FormularioPostulacion(forms.ModelForm):
    """Postula tu pyme, en el orden que pidió el profesor (regla 35):

    1. Elegir el plan.
    2. Datos del emprendimiento y del contacto.
    3. Casilla "mi pyme está formalizada".
       - Sí: datos para revisar su situación tributaria en el SII.
       - No: aceptar el aviso de lo que no podrá usar.
    4. Aceptar los términos para prestadores.
    """

    # Campos que no están en la tabla emprendedores, o que se guardan distinto
    tipos_servicio = forms.ModelMultipleChoiceField(
        label="¿Qué ofreces?",
        queryset=TipoServicio.objects.filter(tipo_servicio_activo=True),
        widget=forms.CheckboxSelectMultiple,
    )
    comodidades = forms.ModelMultipleChoiceField(
        label="Comodidades",
        queryset=Comodidad.objects.filter(comodidad_activa=True),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )
    esta_formalizado = forms.BooleanField(
        label="Mi pyme está formalizada (tiene inicio de actividades en el SII)", required=False
    )
    tipo_contribuyente = forms.ChoiceField(
        label="Tipo de contribuyente",
        choices=[
            ("", "---------"),
            (SituacionTributaria.EMPRESA, "Empresa (persona jurídica)"),
            (SituacionTributaria.PERSONA_CON_INICIO_ACTIVIDADES, "Persona natural con inicio de actividades"),
        ],
        required=False,
    )
    acepto_aviso_sin_formalizar = forms.BooleanField(label=AVISO_SIN_FORMALIZAR, required=False)
    acepto_terminos = forms.BooleanField(
        label="Declaro haber leído y acepto los términos y condiciones para prestadores", required=False
    )
    documento_inicio_actividades = campo_documento("Inicio de actividades")
    documento_escritura_empresa = campo_documento("Escritura de la empresa")

    class Meta:
        model = Emprendedor
        fields = [
            "plan_suscripcion_postulacion",
            "nombre_emprendimiento",
            "comuna",
            "descripcion_emprendimiento",
            "otro_tipo_servicio",
            "nombre_contacto",
            "apellido_paterno_contacto",
            "apellido_materno_contacto",
            "correo_postulacion",
            "telefono_contacto",
            "rut_emprendimiento",
            "razon_social",
            "representante_legal",
            "giro_tributario",
            "categoria_tributaria",
            "tratamiento_iva",
        ]
        widgets = {"plan_suscripcion_postulacion": forms.RadioSelect}
        labels = {"plan_suscripcion_postulacion": "Elige tu plan"}
        help_texts = {
            "otro_tipo_servicio": 'Solo si marcaste "Otro".',
            "representante_legal": "Solo si es empresa.",
        }

    # Para dibujar el formulario por partes, en el orden de la regla 35
    SECCIONES = [
        ("1. Elige tu plan", ["plan_suscripcion_postulacion"]),
        ("2. Tu emprendimiento", [
            "nombre_emprendimiento", "comuna", "descripcion_emprendimiento", "tipos_servicio",
            "otro_tipo_servicio", "comodidades",
        ]),
        ("3. Persona de contacto", [
            "nombre_contacto", "apellido_paterno_contacto", "apellido_materno_contacto",
            "correo_postulacion", "telefono_contacto",
        ]),
        ("4. Formalización", ["esta_formalizado"]),
        ("Si tu pyme está formalizada: datos para revisar tu situación en el SII", [
            "tipo_contribuyente", "rut_emprendimiento", "razon_social", "representante_legal",
            "giro_tributario", "categoria_tributaria", "tratamiento_iva",
            "documento_inicio_actividades", "documento_escritura_empresa",
        ]),
        ("Si tu pyme no está formalizada", ["acepto_aviso_sin_formalizar"]),
        ("5. Términos y condiciones", ["acepto_terminos"]),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["comuna"].queryset = Comuna.objects.filter(comuna_activa=True)
        planes = self.fields["plan_suscripcion_postulacion"]
        planes.queryset = PlanSuscripcion.objects.filter(disponible_al_postular=True)
        planes.label_from_instance = self.texto_del_plan
        planes.empty_label = None  # Sin la opción "---------"
        # Los términos vigentes para prestadores (se aceptan al postular, regla 30)
        self.version_terminos = VersionTerminos.vigente(PublicoDeTerminos.PRESTADORES)

    def secciones(self):
        return [(titulo, [self[nombre] for nombre in nombres]) for titulo, nombres in self.SECCIONES]

    @staticmethod
    def texto_del_plan(plan):
        if plan.es_precio_a_medida:
            precio = "precio a medida (conversemos)"
        else:
            precio = f"${plan.precio_mensual_pesos:,} mensual".replace(",", ".")
        return f"{plan.nombre_plan} · {plan.nombre_comercial_plan} · {precio}"

    def clean_correo_postulacion(self):
        return self.cleaned_data["correo_postulacion"].lower()

    def clean(self):
        datos = super().clean()
        instancia = self.instance
        ahora = timezone.now()

        tipos = datos.get("tipos_servicio") or []
        if any(tipo.nombre_tipo_servicio == "Otro" for tipo in tipos) and not datos.get("otro_tipo_servicio"):
            self.add_error("otro_tipo_servicio", 'Cuéntanos qué ofreces, ya que marcaste "Otro".')

        if datos.get("esta_formalizado"):
            if not datos.get("tipo_contribuyente"):
                self.add_error("tipo_contribuyente", "Indica si eres empresa o persona con inicio de actividades.")
            instancia.situacion_tributaria = datos.get("tipo_contribuyente") or SituacionTributaria.EMPRESA
            instancia.estado_revision_tributaria = EstadoRevisionTributaria.PENDIENTE
            instancia.fecha_hora_aceptacion_aviso_sin_formalizar = None
        else:
            instancia.situacion_tributaria = SituacionTributaria.NO_FORMALIZADO
            instancia.estado_revision_tributaria = EstadoRevisionTributaria.NO_APLICA
            for campo in CAMPOS_TRIBUTARIOS:
                datos[campo] = ""
            datos["categoria_tributaria"] = CategoriaTributaria.PENDIENTE
            datos["tratamiento_iva"] = TratamientoIva.PENDIENTE
            if not datos.get("acepto_aviso_sin_formalizar"):
                self.add_error("acepto_aviso_sin_formalizar", "Debes aceptar el aviso para continuar.")
            # Se guarda la hora en que aceptó. Si no aceptó, el formulario ya tiene el error de arriba
            # y no se guarda nada; la hora solo evita que el modelo repita el mismo error.
            instancia.fecha_hora_aceptacion_aviso_sin_formalizar = ahora

        if self.version_terminos is None:
            raise forms.ValidationError(
                "BioTour todavía no publica los términos para prestadores. Intenta más tarde."
            )
        if not datos.get("acepto_terminos"):
            self.add_error("acepto_terminos", "Debes aceptar los términos para postular.")
        instancia.version_terminos_al_postular = self.version_terminos
        instancia.fecha_hora_aceptacion_terminos_postulacion = ahora

        plan = datos.get("plan_suscripcion_postulacion")
        instancia.solicita_cotizacion_plan = bool(plan and plan.codigo_plan == CodigoPlan.MEDIDA)

        # Después, Django revisa las reglas del modelo (Emprendedor.clean)
        return datos

    @transaction.atomic  # Se guarda todo junto, o nada
    def save(self, commit=True):
        emprendedor = super().save()
        for tipo in self.cleaned_data["tipos_servicio"]:
            TipoServicioDelEmprendedor.objects.create(emprendedor=emprendedor, tipo_servicio=tipo)
        for comodidad in self.cleaned_data["comodidades"]:
            ComodidadDelEmprendedor.objects.create(emprendedor=emprendedor, comodidad=comodidad)
        if emprendedor.esta_formalizado:
            for campo, tipo_documento in DOCUMENTOS.items():
                archivo = self.cleaned_data.get(campo)
                if archivo:
                    DocumentoDelEmprendedor.objects.create(
                        emprendedor=emprendedor, tipo_documento=tipo_documento, archivo_documento=archivo
                    )
        return emprendedor
