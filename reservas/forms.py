"""
Formularios de la reserva del viajero (Integrante 3) y de la evaluación (Integrante 4).

La reserva va en 3 pasos: 1) fechas y personas, 2) adicionales, 3) revisar y pagar.
Cada paso revisa en el servidor la disponibilidad y la capacidad (regla 20).
"""
import datetime

from django import forms
from django.db.models import Q
from django.utils import timezone

from catalogos import opciones
from catalogos.models import CriterioEvaluacion
from gestion.models import Cupon

from . import reglas

FECHA = forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')


class _Personas(forms.Form):
    adultos = forms.IntegerField(label='Adultos', min_value=1, initial=2,
                                 error_messages={'min_value': 'Tiene que ir al menos 1 adulto.'})
    ninos = forms.IntegerField(label='Niños', min_value=0, initial=0, help_text='Menores de 12 años.',
                               error_messages={'min_value': 'Escribe 0 si no van niños.'})


class FechasUnidadForm(_Personas):
    llegada = forms.DateField(label='Llegada', widget=FECHA)
    salida = forms.DateField(label='Salida', widget=FECHA)
    field_order = ['llegada', 'salida', 'adultos', 'ninos']

    def __init__(self, *args, unidad, **kwargs):
        super().__init__(*args, **kwargs)
        self.unidad = unidad
        hoy = timezone.localdate().isoformat()
        self.fields['llegada'].widget.attrs.update({'min': hoy, 'data-llegada': 'id_salida'})
        self.fields['salida'].widget.attrs['min'] = hoy

    def clean(self):
        datos = super().clean()
        llegada, salida = datos.get('llegada'), datos.get('salida')
        adultos, ninos = datos.get('adultos'), datos.get('ninos')
        if llegada and llegada < timezone.localdate():
            self.add_error('llegada', 'La llegada no puede ser una fecha pasada.')
        if llegada and salida and salida <= llegada:
            self.add_error('salida', 'La salida tiene que ser después de la llegada.')
        if adultos is not None and ninos is not None:
            personas = adultos + ninos
            if personas > self.unidad.capacidad_personas:
                self.add_error('adultos', f'Caben como máximo {self.unidad.capacidad_personas} personas.')
            elif not self.errors and not reglas.unidad_disponible(self.unidad, llegada, salida, personas):
                raise forms.ValidationError('Esas fechas no están disponibles. Prueba con otras.')
        return datos


class FechaActividadForm(_Personas):
    fecha = forms.DateField(label='Día', widget=FECHA)
    hora = forms.ChoiceField(label='Hora de inicio')
    field_order = ['fecha', 'hora', 'adultos', 'ninos']

    def __init__(self, *args, actividad, **kwargs):
        super().__init__(*args, **kwargs)
        self.actividad = actividad
        self.fields['fecha'].widget.attrs['min'] = timezone.localdate().isoformat()
        horas = reglas.horas_de_inicio_validas(actividad)
        self.fields['hora'].choices = [(h.strftime('%H:%M'), f'{h:%H:%M} (termina {actividad.hora_termino(h):%H:%M})') for h in horas]

    def clean(self):
        datos = super().clean()
        fecha, hora_texto = datos.get('fecha'), datos.get('hora')
        adultos, ninos = datos.get('adultos'), datos.get('ninos')
        if fecha and fecha < timezone.localdate():
            self.add_error('fecha', 'El día no puede ser una fecha pasada.')
        if hora_texto:
            datos['hora'] = datetime.datetime.strptime(hora_texto, '%H:%M').time()
            if fecha == timezone.localdate() and datos['hora'] <= timezone.localtime().time():
                self.add_error('hora', 'Esa hora ya pasó. Elige una más tarde.')
        if adultos is not None and ninos is not None and fecha and hora_texto and not self.errors:
            personas = adultos + ninos
            libres = reglas.cupos_disponibles_actividad(self.actividad, fecha, datos['hora'])
            if libres == 0:
                raise forms.ValidationError('No quedan cupos ese día a esa hora. Prueba con otra hora u otro día.')
            if personas > libres:
                self.add_error('adultos', f'Quedan {libres} cupos a esa hora.')
        return datos


class AdicionalesForm(forms.Form):
    adicionales = forms.ModelMultipleChoiceField(
        label='¿Quieres sumar algo?', queryset=None, required=False, widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, disponibles, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['adicionales'].queryset = disponibles


def buscar_cupon(codigo, modalidad):
    """Revisa un cupón para esta unidad. Devuelve (cupon, None) o (None, mensaje de error)."""
    codigo = (codigo or '').strip().upper()
    if not codigo:
        return None, None
    ahora = timezone.now()
    cupon = Cupon.objects.filter(codigo_cupon__iexact=codigo, cupon_activo=True, fecha_hora_inicio_cupon__lte=ahora).filter(
        Q(fecha_hora_fin_cupon__isnull=True) | Q(fecha_hora_fin_cupon__gte=ahora),
    ).first()
    if cupon is None or cupon.alcance_cupon == opciones.AlcanceCupon.TODAS_LAS_CABANAS_DE_BIOTOUR:
        return None, 'Ese cupón no existe o ya no está vigente.'
    if cupon.fecha_hora_aceptacion_pyme is None:  # la pyme todavía no acepta asumir el descuento
        return None, 'Ese cupón todavía no está activo.'
    if not hasattr(modalidad, 'nombre_unidad'):
        return None, 'Los cupones son para cabañas y espacios, no para actividades.'
    alcance = cupon.alcance_cupon
    if alcance == opciones.AlcanceCupon.TODAS_LAS_CABANAS_DE_UN_EMPRENDEDOR and cupon.emprendedor_id != modalidad.lugar.emprendedor_id:
        return None, 'Ese cupón no sirve en este lugar.'
    if alcance == opciones.AlcanceCupon.UNA_SOLA_UNIDAD and cupon.unidad_reservable_id != modalidad.pk:
        return None, 'Ese cupón no sirve para esta cabaña.'
    if cupon.usos_maximos_cupon is not None:
        # No cuentan las reservas que nunca se pagaron o que terminaron sin usarse (v11)
        E = opciones.EstadoReserva
        usados = cupon.reservas.exclude(estado_reserva__in=(E.CANCELADA, E.EXPIRADA, E.PAGO_RECHAZADO)).count()
        if usados >= cupon.usos_maximos_cupon:
            return None, 'Ese cupón ya se usó todas las veces que permitía.'
    return cupon, None


class RevisarForm(forms.Form):
    cupon = forms.CharField(label='Cupón de descuento (opcional)', required=False, max_length=30)
    acepto = forms.BooleanField(
        label='Leí la política de cancelación y los términos para viajeros',
        error_messages={'required': 'Marca la casilla para confirmar que leíste la política de cancelación.'},
    )


# Firmas de los tipos de archivo que se aceptan como comprobante (se revisa el contenido, no solo el nombre)
FIRMAS_COMPROBANTE = (b'%PDF', b'\xff\xd8\xff', b'\x89PNG\r\n\x1a\n')
TAMANO_MAXIMO_COMPROBANTE = 8 * 1024 * 1024


class ComprobanteForm(forms.Form):
    comprobante = forms.FileField(label='Comprobante de la transferencia', help_text='Foto o PDF. Puedes sacarle una foto con el celular.')
    numero_operacion = forms.CharField(
        label='Número de operación (opcional)', max_length=80, required=False,
        help_text='Aparece en el comprobante del banco. Ayuda al lugar a encontrar tu transferencia.')
    titular_transferencia = forms.CharField(
        label='¿A nombre de quién salió la transferencia? (opcional)', max_length=150, required=False,
        help_text='Si la hizo otra persona, escribe su nombre.')

    def clean_comprobante(self):
        archivo = self.cleaned_data['comprobante']
        nombre = archivo.name.lower()
        if not nombre.endswith(('.jpg', '.jpeg', '.png', '.pdf', '.webp', '.heic')):
            raise forms.ValidationError('El archivo tiene que ser una foto (JPG o PNG) o un PDF.')
        if archivo.size > TAMANO_MAXIMO_COMPROBANTE:
            raise forms.ValidationError('El archivo pesa más de 8 MB. Sácale una foto con menos resolución o súbelo como PDF.')
        inicio = archivo.read(12)
        archivo.seek(0)
        es_webp = inicio[:4] == b'RIFF' and inicio[8:12] == b'WEBP'
        es_heic = inicio[4:8] == b'ftyp'
        if not (inicio.startswith(FIRMAS_COMPROBANTE) or es_webp or es_heic):
            raise forms.ValidationError('Ese archivo no parece una foto ni un PDF. Sube el comprobante que te dio el banco.')
        return archivo


class CancelarForm(forms.Form):
    motivo = forms.CharField(label='¿Por qué cancelas?', widget=forms.Textarea(attrs={'rows': 3}),
                             error_messages={'required': 'Escribe el motivo. El lugar lo va a ver.'})
    confirmo = forms.BooleanField(label='Entiendo cuánto me devuelven',
                                  error_messages={'required': 'Marca la casilla para confirmar.'})


ESTRELLAS = [(5, '5 · Excelente'), (4, '4 · Muy bueno'), (3, '3 · Bueno'), (2, '2 · Regular'), (1, '1 · Malo')]


class EvaluacionForm(forms.Form):
    """Orden de Catalina: estrellas generales (obligatorio) → 5 criterios (opcionales) → texto."""
    estrellas = forms.TypedChoiceField(
        label='En general, ¿cómo te fue?', choices=ESTRELLAS, coerce=int, widget=forms.RadioSelect,
        error_messages={'required': 'Elige de 1 a 5 estrellas.'},
    )
    texto = forms.CharField(label='Cuéntanos más (opcional)', required=False, widget=forms.Textarea(attrs={'rows': 4}))

    def __init__(self, *args, con_criterios=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.criterios = list(CriterioEvaluacion.objects.filter(criterio_activo=True)) if con_criterios else []
        for criterio in self.criterios:
            self.fields[f'criterio_{criterio.pk}'] = forms.TypedChoiceField(
                label=str(criterio), choices=[('', 'Sin responder')] + ESTRELLAS, coerce=int, required=False,
                empty_value=None,
            )
        orden = ['estrellas'] + [f'criterio_{c.pk}' for c in self.criterios] + ['texto']
        self.order_fields(orden)

    def campos_criterios(self):
        return [self[f'criterio_{c.pk}'] for c in self.criterios]

    def respuestas_criterios(self):
        return [(c, self.cleaned_data.get(f'criterio_{c.pk}')) for c in self.criterios if self.cleaned_data.get(f'criterio_{c.pk}')]


class RespuestaForm(forms.Form):
    respuesta = forms.CharField(label='Tu respuesta pública', widget=forms.Textarea(attrs={'rows': 3}),
                                help_text='La verá cualquier persona en la ficha, después de que BioTour la revise.')
