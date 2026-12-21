"""
Formularios del panel del emprendedor (equipo B).

- Integrante 2: ficha del lugar en 5 pasos (lugar, unidades, actividades, adicionales, política y pago), fotos.
- Integrante 4: bloqueos de fechas y acciones sobre las reservas recibidas.

Son ModelForm de Django: cada formulario revisa sus datos y muestra errores en palabras simples.
"""
from django import forms
from django.utils import timezone

from catalogos import opciones
from catalogos.models import Categoria, Comodidad, GrupoTipoServicio, PoliticaCancelacion, TipoServicio
from cuentas.validadores import normalizar_rut

from .models import (
    CuentaBancaria, FechaBloqueada, FotoDelLugar, LugarTuristico, ServicioComplementario, ServicioRecreativo, UnidadReservable,
)

HORA = forms.TimeInput(attrs={'type': 'time'}, format='%H:%M')
FECHA = forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')


# ---------------------------------------------------------------------------
# Paso 1: datos del lugar
# ---------------------------------------------------------------------------

class LugarForm(forms.ModelForm):
    categorias = forms.ModelMultipleChoiceField(
        label='¿Qué tipo de lugar es?', queryset=Categoria.objects.filter(categoria_activa=True),
        widget=forms.CheckboxSelectMultiple, required=False,
        help_text='Marca todas las que correspondan. Así los viajeros te encuentran en la portada.',
    )

    class Meta:
        model = LugarTuristico
        fields = [
            'nombre_lugar', 'descripcion_lugar', 'comuna', 'sector_lugar', 'direccion_lugar',
            'telefono_lugar', 'whatsapp_lugar', 'latitud_lugar', 'longitud_lugar',
        ]
        labels = {
            'nombre_lugar': 'Nombre del lugar', 'descripcion_lugar': 'Descripción', 'comuna': 'Comuna',
            'sector_lugar': 'Sector (opcional)', 'direccion_lugar': 'Dirección (opcional)',
            'telefono_lugar': 'Teléfono (opcional)', 'whatsapp_lugar': 'WhatsApp (opcional)',
            'latitud_lugar': 'Latitud (opcional)', 'longitud_lugar': 'Longitud (opcional)',
        }
        help_texts = {
            'descripcion_lugar': 'Cuenta qué hace especial a tu lugar, en pocas líneas.',
            'sector_lugar': 'Ej.: Ralco, Huicalafquén.',
            'direccion_lugar': 'Solo la ven los viajeros con sesión iniciada.',
            'whatsapp_lugar': 'Con código de país, sin espacios. Ej.: 56912345678. Es el número de tu pyme: ahí te escriben los viajeros. Si tu pyme es de solo publicidad, escribe al menos el teléfono o el WhatsApp.',
            'latitud_lugar': 'Para el mapa. En Google Maps, mantén presionado tu lugar y copia el primer número. Ej.: -37.6800',
            'longitud_lugar': 'El segundo número. Ej.: -71.7700',
        }
        widgets = {'descripcion_lugar': forms.Textarea(attrs={'rows': 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['comuna'].queryset = self.fields['comuna'].queryset.filter(comuna_activa=True)
        self.fields['descripcion_lugar'].required = True
        if self.instance.pk:
            self.fields['categorias'].initial = list(
                self.instance.categorias_del_lugar.values_list('categoria_id', flat=True)
            )

    def clean_latitud_lugar(self):
        valor = self.cleaned_data.get('latitud_lugar')
        if valor is not None and not -90 <= valor <= 90:
            raise forms.ValidationError('La latitud va entre -90 y 90. En el Biobío es cerca de -37.')
        return valor

    def clean_longitud_lugar(self):
        valor = self.cleaned_data.get('longitud_lugar')
        if valor is not None and not -180 <= valor <= 180:
            raise forms.ValidationError('La longitud va entre -180 y 180. En el Biobío es cerca de -72.')
        return valor


# ---------------------------------------------------------------------------
# Paso 2: unidades (cabañas, domos, espacios)
# ---------------------------------------------------------------------------

class UnidadForm(forms.ModelForm):
    class Meta:
        model = UnidadReservable
        fields = [
            'tipo_servicio', 'nombre_unidad', 'descripcion_unidad', 'tipo_ocupacion', 'capacidad_personas',
            'precio_base_pesos', 'hora_ingreso', 'hora_salida',
        ]
        labels = {
            'tipo_servicio': 'Tipo', 'nombre_unidad': 'Nombre', 'descripcion_unidad': 'Descripción (opcional)',
            'tipo_ocupacion': '¿Cómo se arrienda?', 'capacidad_personas': 'Personas como máximo',
            'precio_base_pesos': 'Precio por noche (pesos)', 'hora_ingreso': 'Hora de llegada', 'hora_salida': 'Hora de salida',
        }
        help_texts = {
            'nombre_unidad': 'Ej.: Cabaña Los Robles.',
            'tipo_ocupacion': '"Espacio completo": se arrienda entera a un grupo. "Por cupos": cada persona paga su cupo (ej.: camping).',
            'precio_base_pesos': 'Precio final que paga el viajero, con IVA incluido. Si es por cupos, es por persona y por noche. Solo números.',
        }
        widgets = {'hora_ingreso': HORA, 'hora_salida': HORA, 'descripcion_unidad': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tipo_servicio'].queryset = TipoServicio.objects.filter(
            tipo_servicio_activo=True, grupo_tipo_servicio=GrupoTipoServicio.ALOJAMIENTO,
        )

    def clean_capacidad_personas(self):
        valor = self.cleaned_data['capacidad_personas']
        if valor < 1:
            raise forms.ValidationError('Tiene que caber al menos 1 persona.')
        return valor

    def clean_precio_base_pesos(self):
        valor = self.cleaned_data['precio_base_pesos']
        if valor <= 0:
            raise forms.ValidationError('El precio tiene que ser mayor que 0.')
        return valor


# ---------------------------------------------------------------------------
# Paso 3: actividades
# ---------------------------------------------------------------------------

class ActividadForm(forms.ModelForm):
    class Meta:
        model = ServicioRecreativo
        fields = [
            'tipo_servicio', 'nombre_servicio_recreativo', 'descripcion_servicio_recreativo', 'tipo_ocupacion',
            'capacidad_personas', 'duracion_minutos', 'hora_inicio_operacion', 'hora_fin_operacion',
            'precio_base_pesos', 'requisitos_participacion', 'condiciones_seguridad',
        ]
        labels = {
            'tipo_servicio': 'Tipo', 'nombre_servicio_recreativo': 'Nombre',
            'descripcion_servicio_recreativo': 'Descripción (opcional)', 'tipo_ocupacion': '¿Cómo se reserva?',
            'capacidad_personas': 'Personas como máximo', 'duracion_minutos': 'Duración (minutos)',
            'hora_inicio_operacion': 'Primera salida', 'hora_fin_operacion': 'Hora de cierre',
            'precio_base_pesos': 'Precio (pesos)', 'requisitos_participacion': 'Requisitos (opcional)',
            'condiciones_seguridad': 'Condiciones de seguridad (opcional)',
        }
        help_texts = {
            'tipo_ocupacion': '"Espacio completo": un solo grupo a la vez. "Por cupos": varias personas comparten la salida.',
            'duracion_minutos': 'Ej.: 120 para dos horas.',
            'hora_fin_operacion': 'La actividad tiene que terminar antes de esta hora.',
            'precio_base_pesos': 'Precio final que paga el viajero, con IVA incluido. Si es por cupos, es por persona; si es espacio completo, del grupo.',
            'requisitos_participacion': 'Ej.: edad mínima 12 años, buena condición física.',
        }
        widgets = {
            'hora_inicio_operacion': HORA, 'hora_fin_operacion': HORA,
            'descripcion_servicio_recreativo': forms.Textarea(attrs={'rows': 3}),
            'requisitos_participacion': forms.Textarea(attrs={'rows': 2}),
            'condiciones_seguridad': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tipo_servicio'].queryset = TipoServicio.objects.filter(tipo_servicio_activo=True).exclude(
            grupo_tipo_servicio=GrupoTipoServicio.ALOJAMIENTO,
        )

    def clean(self):
        datos = super().clean()
        inicio, fin, duracion = datos.get('hora_inicio_operacion'), datos.get('hora_fin_operacion'), datos.get('duracion_minutos')
        if datos.get('capacidad_personas') is not None and datos['capacidad_personas'] < 1:
            self.add_error('capacidad_personas', 'Tiene que caber al menos 1 persona.')
        if datos.get('precio_base_pesos') is not None and datos['precio_base_pesos'] <= 0:
            self.add_error('precio_base_pesos', 'El precio tiene que ser mayor que 0.')
        if duracion is not None and duracion <= 0:
            self.add_error('duracion_minutos', 'La duración tiene que ser mayor que 0.')
        if inicio and fin:
            if fin <= inicio:
                self.add_error('hora_fin_operacion', 'La hora de cierre tiene que ser después de la primera salida.')
            elif duracion and duracion > 0:
                minutos_abierto = (fin.hour * 60 + fin.minute) - (inicio.hour * 60 + inicio.minute)
                if duracion > minutos_abierto:
                    self.add_error('duracion_minutos', 'La actividad dura más que el horario. Alarga el horario o acorta la duración.')
        return datos


# ---------------------------------------------------------------------------
# Paso 4: servicios complementarios (incluidos o adicionales pagados) con su compatibilidad
# ---------------------------------------------------------------------------

class AdicionalForm(forms.ModelForm):
    unidades = forms.ModelMultipleChoiceField(
        label='Cabañas o espacios donde se ofrece', queryset=UnidadReservable.objects.none(),
        widget=forms.CheckboxSelectMultiple, required=False,
    )
    actividades = forms.ModelMultipleChoiceField(
        label='Actividades donde se ofrece', queryset=ServicioRecreativo.objects.none(),
        widget=forms.CheckboxSelectMultiple, required=False,
        help_text='Si no marcas ninguna casilla, vale para todo el lugar.',
    )

    class Meta:
        model = ServicioComplementario
        fields = [
            'nombre_servicio_complementario', 'comodidad', 'descripcion_servicio_complementario',
            'es_adicional_pagado', 'precio_servicio_pesos', 'tipo_cobro_servicio',
        ]
        labels = {
            'nombre_servicio_complementario': 'Nombre', 'comodidad': 'Comodidad de la lista (opcional)',
            'descripcion_servicio_complementario': 'Descripción (opcional)',
            'es_adicional_pagado': 'Se cobra aparte', 'precio_servicio_pesos': 'Precio (pesos)',
            'tipo_cobro_servicio': '¿Cómo se cobra?',
        }
        help_texts = {
            'nombre_servicio_complementario': 'Ej.: Desayuno campestre, Tinaja caliente, Wifi.',
            'comodidad': 'Si es una comodidad conocida (Wifi, Estacionamiento…), elígela para que aparezca en los filtros.',
            'es_adicional_pagado': 'Si no la marcas, es un servicio incluido en el precio.',
        }
        widgets = {'descripcion_servicio_complementario': forms.Textarea(attrs={'rows': 2})}

    def __init__(self, *args, lugar=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.lugar = lugar
        self.fields['comodidad'].queryset = Comodidad.objects.filter(comodidad_activa=True)
        self.fields['precio_servicio_pesos'].required = False
        self.fields['tipo_cobro_servicio'].required = False
        if lugar is not None:
            self.fields['unidades'].queryset = lugar.unidades.all()
            self.fields['actividades'].queryset = lugar.actividades.all()
        if self.instance.pk:
            compat = self.instance.compatibilidades.all()
            self.fields['unidades'].initial = [c.unidad_reservable_id for c in compat if c.unidad_reservable_id]
            self.fields['actividades'].initial = [c.servicio_recreativo_id for c in compat if c.servicio_recreativo_id]

    def clean(self):
        datos = super().clean()
        pagado = datos.get('es_adicional_pagado')
        if pagado:
            if not datos.get('precio_servicio_pesos') or datos['precio_servicio_pesos'] <= 0:
                self.add_error('precio_servicio_pesos', 'Si se cobra aparte, escribe un precio mayor que 0.')
            if not datos.get('tipo_cobro_servicio') or datos['tipo_cobro_servicio'] == opciones.TipoCobroServicio.INCLUIDO:
                self.add_error('tipo_cobro_servicio', 'Elige cómo se cobra: por reserva, por persona o por noche.')
        else:
            # Regla 9: un servicio incluido va con precio 0 y cobro "incluido".
            datos['precio_servicio_pesos'] = 0
            datos['tipo_cobro_servicio'] = opciones.TipoCobroServicio.INCLUIDO
        comodidad = datos.get('comodidad')
        if comodidad and self.lugar is not None:
            repetida = self.lugar.servicios_complementarios.filter(comodidad=comodidad).exclude(pk=self.instance.pk)
            if repetida.exists():
                self.add_error('comodidad', 'Esa comodidad ya está en tu lugar. Si solo algunas cabañas la tienen, márcalas en la otra.')
        return datos


# ---------------------------------------------------------------------------
# Paso 5: política de cancelación y datos para la transferencia
# ---------------------------------------------------------------------------

class PoliticaYPagoForm(forms.ModelForm):
    """
    Paso 5: la política de cancelación es del lugar; la cuenta para las transferencias es de la pyme
    (v11: tabla cuentas_bancarias, una por pyme, la misma para todos sus lugares).
    """
    CAMPOS_CUENTA = ['banco_cuenta', 'tipo_cuenta_bancaria', 'numero_cuenta_bancaria', 'titular_cuenta_bancaria', 'rut_titular_cuenta']
    banco_cuenta = forms.CharField(label='Banco', max_length=80, required=False)
    tipo_cuenta_bancaria = forms.CharField(label='Tipo de cuenta', max_length=40, required=False,
                                           help_text='Ej.: Cuenta corriente, Cuenta vista, CuentaRUT.')
    numero_cuenta_bancaria = forms.CharField(label='Número de cuenta', max_length=35, required=False)
    titular_cuenta_bancaria = forms.CharField(label='Nombre del titular', max_length=150, required=False)
    rut_titular_cuenta = forms.CharField(label='RUT del titular', max_length=16, required=False, help_text='Ej.: 12.345.678-5')

    class Meta:
        model = LugarTuristico
        fields = ['politica_cancelacion']
        labels = {'politica_cancelacion': 'Política de cancelación'}
        widgets = {'politica_cancelacion': forms.RadioSelect}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['politica_cancelacion'].queryset = PoliticaCancelacion.objects.filter(politica_activa=True).prefetch_related('tramos')
        self.fields['politica_cancelacion'].empty_label = None
        self.fields['politica_cancelacion'].required = False
        cuenta = self.instance.cuenta_bancaria if self.instance.pk else None
        if cuenta and not self.is_bound:
            for campo in self.CAMPOS_CUENTA:
                self.initial[campo] = getattr(cuenta, campo)

    def clean_rut_titular_cuenta(self):
        rut = (self.cleaned_data.get('rut_titular_cuenta') or '').strip()
        return normalizar_rut(rut) if rut else ''  # revisa el dígito verificador y lo deja como 12345678-5

    def clean(self):
        datos = super().clean()
        llenos = [c for c in self.CAMPOS_CUENTA if datos.get(c)]
        if llenos and len(llenos) < len(self.CAMPOS_CUENTA):
            for campo in self.CAMPOS_CUENTA:
                if not datos.get(campo) and campo not in self.errors:
                    self.add_error(campo, 'Completa este dato: la cuenta necesita los cinco datos para recibir transferencias.')
        return datos

    def save(self, commit=True):
        lugar = super().save(commit=commit)
        datos = {c: self.cleaned_data.get(c) for c in self.CAMPOS_CUENTA}
        if commit and all(datos.values()):
            cuenta = CuentaBancaria.objects.filter(emprendedor_id=lugar.emprendedor_id).first()
            cambio = cuenta is None or any(getattr(cuenta, c) != v for c, v in datos.items())
            if cambio:
                # Una cuenta nueva o modificada queda sin validar (v11). Las reservas ya hechas guardan su propia copia.
                CuentaBancaria.objects.update_or_create(emprendedor_id=lugar.emprendedor_id, defaults={
                    **datos, 'cuenta_validada': False, 'fecha_hora_actualizacion_cuenta': timezone.now()})
        return lugar


class FotoForm(forms.ModelForm):
    class Meta:
        model = FotoDelLugar
        fields = ['archivo_foto']
        labels = {'archivo_foto': 'Elige una foto'}
        help_texts = {'archivo_foto': 'Desde tu celular o tu computador. JPG o PNG.'}


# ---------------------------------------------------------------------------
# Integrante 4: cerrar fechas
# ---------------------------------------------------------------------------

class BloqueoForm(forms.ModelForm):
    que = forms.ChoiceField(label='¿Qué quieres cerrar?')
    field_order = ['que', 'fecha_inicio_bloqueo', 'fecha_fin_bloqueo', 'hora_inicio_bloqueo', 'hora_fin_bloqueo', 'motivo_bloqueo']

    class Meta:
        model = FechaBloqueada
        fields = ['fecha_inicio_bloqueo', 'fecha_fin_bloqueo', 'hora_inicio_bloqueo', 'hora_fin_bloqueo', 'motivo_bloqueo']
        labels = {'fecha_inicio_bloqueo': 'Desde', 'fecha_fin_bloqueo': 'Hasta (incluido)',
                  'hora_inicio_bloqueo': 'Desde la hora (opcional)', 'hora_fin_bloqueo': 'Hasta la hora (opcional)',
                  'motivo_bloqueo': 'Motivo'}
        help_texts = {
            'motivo_bloqueo': 'Ej.: mantención, uso familiar. Solo lo ves tú.',
            'hora_inicio_bloqueo': 'Solo para actividades. Déjalo vacío para cerrar el día completo. Ej.: 10:00',
            'hora_fin_bloqueo': 'Ej.: 12:00. El resto del día se puede seguir reservando.',
        }
        widgets = {'fecha_inicio_bloqueo': FECHA, 'fecha_fin_bloqueo': FECHA,
                   'hora_inicio_bloqueo': HORA, 'hora_fin_bloqueo': HORA}

    def __init__(self, *args, emprendedor=None, **kwargs):
        super().__init__(*args, **kwargs)
        opciones_que = []
        for lugar in emprendedor.lugares.prefetch_related('unidades', 'actividades'):
            grupo = [(f'u{u.pk}', u.nombre_unidad) for u in lugar.unidades.all()]
            grupo += [(f'a{a.pk}', f'{a.nombre_servicio_recreativo} (actividad)') for a in lugar.actividades.all()]
            if grupo:
                opciones_que.append((lugar.nombre_lugar, grupo))
        self.fields['que'].choices = opciones_que
        self.fields['motivo_bloqueo'].required = True

    def clean(self):
        datos = super().clean()
        inicio, fin = datos.get('fecha_inicio_bloqueo'), datos.get('fecha_fin_bloqueo')
        if inicio and fin and fin < inicio:
            self.add_error('fecha_fin_bloqueo', 'La fecha "Hasta" no puede ser anterior a "Desde".')
        # Cierre por horas (equipo B): las dos horas, en una actividad, y el término después del inicio
        h_inicio, h_fin = datos.get('hora_inicio_bloqueo'), datos.get('hora_fin_bloqueo')
        if h_inicio or h_fin:
            if not (h_inicio and h_fin):
                self.add_error('hora_fin_bloqueo' if h_inicio else 'hora_inicio_bloqueo',
                               'Escribe las dos horas, o deja las dos vacías para cerrar el día completo.')
            elif h_fin <= h_inicio:
                self.add_error('hora_fin_bloqueo', 'La hora "Hasta" tiene que ser después de la hora "Desde".')
            if not str(datos.get('que', '')).startswith('a'):
                self.add_error('hora_inicio_bloqueo', 'Las cabañas y espacios se cierran por días completos. '
                                                      'Las horas son solo para actividades.')
        return datos


class MotivoForm(forms.Form):
    motivo = forms.CharField(
        label='Motivo', widget=forms.Textarea(attrs={'rows': 3}),
        error_messages={'required': 'Escribe el motivo. El viajero lo va a ver.'},
    )


class ObservarPagoForm(forms.Form):
    nota = forms.CharField(
        label='¿Qué pasó con el pago?', widget=forms.Textarea(attrs={'rows': 3}),
        help_text='Ej.: "Todavía no me llega la transferencia" o "el monto no calza". El viajero lo va a ver.',
        error_messages={'required': 'Cuéntale al viajero qué pasó con el pago.'},
    )


class ReprogramarForm(forms.Form):
    """La pyme propone otra fecha. Una cabaña se mueve con las mismas noches; una actividad, al mismo número de personas."""
    nueva_fecha_llegada = forms.DateField(label='Nueva llegada', required=False, widget=FECHA)
    nueva_fecha_salida = forms.DateField(label='Nueva salida', required=False, widget=FECHA)
    nueva_fecha_actividad = forms.DateField(label='Nuevo día', required=False, widget=FECHA)
    nueva_hora_inicio_actividad = forms.TypedChoiceField(label='Nueva hora', required=False, coerce=str, empty_value='')
    motivo = forms.CharField(label='¿Por qué propones otra fecha?', widget=forms.Textarea(attrs={'rows': 3}),
                             help_text='Ej.: "Se cortó el camino por la lluvia". El viajero lo va a ver.',
                             error_messages={'required': 'Cuéntale al viajero por qué propones otra fecha.'})

    def __init__(self, *args, reserva=None, **kwargs):
        super().__init__(*args, **kwargs)
        if reserva is not None and reserva.es_de_unidad:
            for campo in ('nueva_fecha_actividad', 'nueva_hora_inicio_actividad'):
                del self.fields[campo]
            noches = (reserva.fecha_salida - reserva.fecha_llegada).days
            self.fields['nueva_fecha_salida'].help_text = f'Tienen que ser {noches} noche{"s" if noches != 1 else ""}, igual que la reserva.'
        elif reserva is not None:
            from reservas.reglas import horas_de_inicio_validas
            for campo in ('nueva_fecha_llegada', 'nueva_fecha_salida'):
                del self.fields[campo]
            self.fields['nueva_hora_inicio_actividad'].choices = [('', 'Elige la hora')] + [
                (h.strftime('%H:%M'), h.strftime('%H:%M')) for h in horas_de_inicio_validas(reserva.servicio_recreativo)]

    def hora(self):
        valor = self.cleaned_data.get('nueva_hora_inicio_actividad')
        if not valor:
            return None
        import datetime
        return datetime.datetime.strptime(valor, '%H:%M').time()


class DevolucionForm(forms.Form):
    comprobante = forms.FileField(label='Comprobante de la devolución', help_text='Foto o PDF de la transferencia que hiciste.')


class SolicitudVolverForm(forms.Form):
    """La pyme sancionada pide volver a publicarse (base v11, solicitudes_reincorporacion)."""
    antecedentes = forms.CharField(label='¿Qué cambiaste?', widget=forms.Textarea(attrs={'rows': 4}),
                                   help_text='Cuéntale a BioTour qué mejoraste desde la sanción.')
    es_error = forms.BooleanField(label='Creo que la sanción fue un error', required=False,
                                  help_text='Si la marcas, no necesitas esperar los 30 días.')
    archivo = forms.FileField(label='Foto o documento que lo muestre (opcional)', required=False)
