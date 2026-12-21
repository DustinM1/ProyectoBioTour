"""Reservas y publicidad de las reservas (tabla configuracion_reservas de la v11). Agregado por el equipo B.

Una sola pantalla, con el mismo estilo que "Prueba gratis y pagos". Un cambio vale solo para las reservas nuevas:
cada reserva guarda la tasa de IVA, el neto y el IVA con que se hizo.
"""
from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render

from cuentas.permisos import solo_administradora
from reservas.models import ConfiguracionReservas

from .historial import registrar_accion

PLAZOS = [(30, '30 minutos'), (60, '1 hora'), (120, '2 horas'), (180, '3 horas'), (360, '6 horas'),
          (720, '12 horas'), (1440, '24 horas')]


class FormularioConfiguracionReservas(forms.ModelForm):
    plazo_pago_minutos = forms.TypedChoiceField(
        label='Plazo para transferir y subir el comprobante', choices=PLAZOS, coerce=int,
        help_text='Si el viajero no sube el comprobante a tiempo, la reserva vence sola y las fechas quedan libres.')

    class Meta:
        model = ConfiguracionReservas
        fields = ['tasa_iva_porcentaje', 'plazo_pago_minutos', 'publicaciones_informativas_habilitadas']
        labels = {'tasa_iva_porcentaje': 'IVA (%)',
                  'publicaciones_informativas_habilitadas': 'Mostrar pymes no formalizadas como "Solo publicidad"'}
        help_texts = {'publicaciones_informativas_habilitadas':
                      'Aparecen sin reservas, con su teléfono y WhatsApp, solo si además autorizaste su publicidad en la pyme '
                      '(Pymes › Postulaciones › Datos comerciales). Si lo desmarcas, dejan de verse todas.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        actual = self.instance.plazo_pago_minutos
        if actual not in dict(PLAZOS):  # un valor puesto a mano en la base se sigue mostrando
            self.fields['plazo_pago_minutos'].choices = sorted(PLAZOS + [(actual, self.instance.texto_plazo_pago)])


@solo_administradora
def configuracion_reservas(request):
    configuracion = ConfiguracionReservas.obtener()
    formulario = FormularioConfiguracionReservas(request.POST or None, instance=configuracion)
    if request.method == 'POST' and formulario.is_valid():
        formulario.save()
        registrar_accion(request.user, 'cambió la configuración de las reservas', configuracion,
                         seccion='Reservas', motivo=', '.join(formulario.changed_data))
        messages.success(request, 'Configuración guardada. Vale para las reservas nuevas; las que ya existen no cambian.')
        return redirect('panel:configuracion_reservas')
    return render(request, 'panel/reservas_configuracion.html', {'formulario': formulario})
