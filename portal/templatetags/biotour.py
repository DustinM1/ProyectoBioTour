"""
Filtros de plantilla para mostrar datos como los lee una persona en Chile.

Uso en una plantilla:  {% load biotour %}  y luego  {{ precio|pesos }}  o  {{ promedio|nota }}
"""
from decimal import ROUND_DOWN, Decimal

from django import template

register = template.Library()


@register.filter
def pesos(valor):
    """24990 -> "$24.990". Vacío -> "A convenir"."""
    if valor is None or valor == '':
        return 'A convenir'
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return valor
    return '$' + f'{numero:,}'.replace(',', '.')


@register.filter
def nota(promedio):
    """
    Promedio de estrellas con un decimal y coma: 4.86 -> "4,8".
    Se TRUNCA (no se redondea) para que un 2,96 se vea "2,9" y no "3,0":
    así lo que se muestra calza con la regla de suspensión bajo 3,0 (pendiente de confirmar en la versión 10).
    """
    if promedio is None:
        return ''
    valor = Decimal(str(promedio)).quantize(Decimal('0.1'), rounding=ROUND_DOWN)
    return str(valor).replace('.', ',')


@register.filter
def rango_calificacion(promedio):
    """Rangos de calificación de BioTour que definió Catalina."""
    if promedio is None:
        return 'Nuevo en BioTour'
    valor = Decimal(str(promedio)).quantize(Decimal('0.1'), rounding=ROUND_DOWN)
    if valor >= Decimal('4.5'):
        return 'Excelente'
    if valor >= Decimal('4.0'):
        return 'Muy bueno'
    if valor >= Decimal('3.0'):
        return 'Bueno'
    if valor >= Decimal('2.0'):
        return 'Regular'
    return 'Deficiente'


@register.filter
def horas_y_minutos(minutos):
    """90 -> "1 hora y 30 minutos"."""
    try:
        minutos = int(minutos)
    except (TypeError, ValueError):
        return ''
    horas, resto = divmod(minutos, 60)
    partes = []
    if horas:
        partes.append(f'{horas} hora' + ('s' if horas != 1 else ''))
    if resto:
        partes.append(f'{resto} minuto' + ('s' if resto != 1 else ''))
    return ' y '.join(partes) or '0 minutos'


@register.filter
def texto_tramo(tramo):
    """
    Tramo de política en palabras: (120 h, 100 %) -> "Con 5 días o más de anticipación: te devuelven el 100 %".
    El tramo de 0 horas se lee como "Con menos tiempo".
    """
    horas = tramo.horas_minimas_anticipacion
    if horas == 0:
        cuando = 'Con menos tiempo'
    elif horas % 24 == 0:
        dias = horas // 24
        cuando = f'Con {dias} día{"s" if dias != 1 else ""} o más de anticipación'
    else:
        cuando = f'Con {horas} horas o más de anticipación'
    if tramo.porcentaje_devolucion == 0:
        resultado = 'sin devolución'
    else:
        resultado = f'te devuelven el {tramo.porcentaje_devolucion} %'
    return f'{cuando}: {resultado}'


# ---------------------------------------------------------------- Diseño (docs/DESIGN.md)

@register.filter
def tipo_campo(campo):
    """Cómo dibujar un campo en includes/campo.html: casilla, casillas, radios, oculto o normal."""
    from django import forms

    widget = campo.field.widget
    if campo.is_hidden:
        return 'oculto'
    if isinstance(widget, forms.CheckboxSelectMultiple):
        return 'casillas'
    if isinstance(widget, forms.RadioSelect):
        return 'radios'
    if isinstance(widget, forms.CheckboxInput):
        return 'casilla'
    return 'normal'


ICONOS_CATEGORIA = {
    # Íconos del diseño del equipo (static/js/biotour.js, lista P)
    'naturaleza': 'leaf', 'aventura': 'hike', 'río': 'wave', 'rio': 'wave', 'piscina': 'wave', 'lagos': 'wave',
    'termas': 'hot', 'tinajas': 'hot', 'nieve': 'snow', 'descanso': 'users', 'familia': 'users',
    'gastronomía': 'home', 'gastronomia': 'home', 'cultura': 'home', 'tradiciones': 'home',
    'montaña': 'mount', 'montana': 'mount', 'trekking': 'hike', 'camping': 'tent', 'relax': 'leaf',
}


@register.filter
def icono_categoria(nombre):
    """Ícono para una categoría según las palabras de su nombre. Si no calza ninguna, la montaña."""
    for palabra in str(nombre).lower().replace(',', ' ').split():
        if palabra in ICONOS_CATEGORIA:
            return ICONOS_CATEGORIA[palabra]
    return 'mount'


ESTADOS_OK = {'aprobada', 'activa', 'pagada', 'acreditada', 'confirmada', 'publicado', 'publicada', 'finalizada', 'aplicado', 'validado'}
ESTADOS_ERROR = {'rechazada', 'rechazado', 'suspendida', 'desvinculada', 'cancelada', 'anulada', 'vencida', 'expirada', 'pago_rechazado', 'bloqueado', 'pausado'}
ESTADOS_AVISO = {'recibida', 'pendiente', 'pendiente_confirmacion', 'en_revision', 'visita_por_agendar', 'visita_agendada',
                 'visita_realizada', 'pago_observado', 'pendiente_pago', 'programado', 'borrador', 'en_gracia'}


@register.filter
def clase_estado(valor):
    """Color del punto de un estado: estado-ok, estado-aviso, estado-error o sin color."""
    clave = str(valor).lower().strip().replace(' ', '_')
    if clave in ESTADOS_OK:
        return 'estado-ok'
    if clave in ESTADOS_ERROR:
        return 'estado-error'
    if clave in ESTADOS_AVISO:
        return 'estado-aviso'
    return ''


@register.filter
def agrupar_opciones(campo):
    """Opciones de un campo de casillas agrupadas por el grupo del tipo de servicio
    (Alojamiento, Actividades al aire libre, ...), como en la postulación del diseño."""
    grupos = {}
    for opcion in campo:
        valor = opcion.data.get('value')
        instancia = getattr(valor, 'instance', None)
        grupo = getattr(instancia, 'grupo_tipo_servicio', '') or 'Otros'
        grupos.setdefault(grupo, []).append(opcion)
    return list(grupos.items())


def _plazo(horas):
    if horas % 24 == 0:
        dias = horas // 24
        return f'{dias} día{"s" if dias != 1 else ""}'
    return f'{horas} horas'


@register.filter
def filas_politica(politica):
    """Tramos de una política como en la tabla del diseño: "5 días o más", "Entre 1 día y menos de 5 días", "Menos de 24 horas"."""
    tramos = sorted(politica.tramos.all(), key=lambda t: -t.horas_minimas_anticipacion)
    filas = []
    anterior = None
    for tramo in tramos:
        h = tramo.horas_minimas_anticipacion
        if h == 0:
            texto = f'Menos de {_plazo(anterior)}' if anterior else 'En cualquier momento'
        elif anterior is None:
            texto = f'{_plazo(h)} o más'
        else:
            texto = f'Entre {_plazo(h)} y menos de {_plazo(anterior)}'
        filas.append((texto, tramo.porcentaje_devolucion))
        anterior = h
    return filas


@register.simple_tag
def pendientes_postulaciones():
    """Postulaciones que esperan un paso de BioTour (contador del menú del panel)."""
    from cuentas.models import Emprendedor
    from cuentas.opciones import EstadoPostulacion

    return Emprendedor.objects.filter(estado_postulacion__in=[
        EstadoPostulacion.RECIBIDA, EstadoPostulacion.VISITA_POR_AGENDAR, EstadoPostulacion.VISITA_REALIZADA,
    ]).count()


@register.filter
def clase_st(valor):
    """Clase de estado del panel (.st ok / warn / bad / info) según el valor guardado."""
    c = clase_estado(valor)
    return {'estado-ok': 'ok', 'estado-error': 'bad', 'estado-aviso': 'warn'}.get(c, 'info' if str(valor) in ('visita_agendada', 'recibida') else '')


@register.filter
def iniciales(texto):
    partes = [p for p in str(texto).replace('@', ' ').replace('.', ' ').split() if p]
    return ''.join(p[0].upper() for p in partes[:2]) or 'B'


@register.simple_tag
def evaluaciones_por_revisar():
    """Evaluaciones y respuestas que esperan revisión (contador del menú del panel)."""
    from django.db.models import Q
    from reservas.models import Evaluacion
    return Evaluacion.objects.filter(Q(estado_evaluacion='por_revisar') | Q(estado_respuesta_emprendedor='por_revisar')).count()


@register.simple_tag
def solicitudes_pendientes():
    """Solicitudes de pymes sancionadas para volver a publicarse (contador del menú del panel)."""
    from gestion.models import SolicitudReincorporacion
    return SolicitudReincorporacion.objects.filter(estado_solicitud='pendiente').count()
