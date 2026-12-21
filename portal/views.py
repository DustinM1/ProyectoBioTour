"""Portal público.

UNIÓN DE LOS PROYECTOS (docs/UNION.md):
- inicio: buscador y lugares del equipo B, más banners, anuncios y categorías del equipo A.
- buscar y ficha_lugar: del equipo B, con la visibilidad de la regla 4 de la base v11.
- postula: lleva al formulario Postula tu pyme del equipo A (se mantiene el nombre portal:postula acordado).
- terminos y aceptar_terminos: del equipo A.
"""
import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from catalogos import opciones
from catalogos.models import Categoria, Comuna, PoliticaCancelacion
from contenido.forms import FormularioAceptarTerminos
from contenido.models import AceptacionTerminos, Anuncio, Banner, CampanaDescuento, VersionTerminos
from django.utils import timezone
from contenido.opciones import PublicoDeTerminos
from contenido.terminos import version_por_aceptar
from postulaciones.views import postular
from fichas.models import FotoDelLugar, LugarTuristico, ServicioRecreativo, UnidadReservable
from reservas.models import Evaluacion


def _lugares_visibles():
    """Regla 4 (base v11): publicado, cuenta activa (equipo B) y, además, la pyme con su plan o prueba vigente
    y sin una cuota en revisión (equipo A, planes del prototipo del profesor)."""
    return (
        LugarTuristico.objects.visibles_en_portal()
        .con_calificacion()
        .select_related("comuna", "emprendedor")
        .prefetch_related(
            Prefetch("unidades", queryset=UnidadReservable.objects.select_related("tipo_servicio")),
            Prefetch("actividades", queryset=ServicioRecreativo.objects.select_related("tipo_servicio")),
            Prefetch(
                "fotos",
                queryset=FotoDelLugar.objects.filter(unidad_reservable__isnull=True, servicio_recreativo__isnull=True),
            )
        )
    )


def _datos_tarjeta(lugar):
    """Datos que muestra la tarjeta del diseño (tipo para las pestañas, precio "desde" y su unidad).
    Se calculan con lo que la pyme ya cargó en su ficha; no se inventa nada."""
    unidades = [u for u in lugar.unidades.all() if u.unidad_activa]
    actividades = [a for a in lugar.actividades.all() if a.servicio_recreativo_activo]
    lugar.clase_tarjeta = str((unidades or actividades)[0].tipo_servicio) if (unidades or actividades) else ""
    lugar.capacidad_max = max([u.capacidad_personas for u in unidades] or [0])  # lo que dice la tarjeta
    lugar.capacidad_total = max([x.capacidad_personas for x in unidades + actividades] or [0])  # para filtrar por personas
    # Campaña de descuento vigente: la tarjeta muestra la etiqueta (base v11, campanas_descuento)
    lugar.campana = CampanaDescuento.vigente_para(lugar)
    if unidades:
        es_camping = any("camping" in str(u.tipo_servicio).lower() for u in unidades)
        lugar.tipo_tarjeta = "camp" if es_camping else "aloj"
        barata = min(unidades, key=lambda u: u.precio_base_pesos)
        lugar.precio_desde, lugar.unidad_precio = barata.precio_base_pesos, "noche"
    elif actividades:
        lugar.tipo_tarjeta = "act"
        barata = min(actividades, key=lambda a: a.precio_base_pesos)
        lugar.precio_desde = barata.precio_base_pesos
        lugar.unidad_precio = "persona" if barata.tipo_ocupacion == "por_cupos" else "grupo"
    else:
        lugar.tipo_tarjeta, lugar.precio_desde, lugar.unidad_precio = "aloj", None, ""
    return lugar


def _con_plan_vigente(lugares):
    return [
        lugar for lugar in lugares
        if lugar.emprendedor.acceso_vigente and not lugar.emprendedor.tiene_cuota_en_revision
    ]


def inicio(request):
    visibles = _con_plan_vigente(_lugares_visibles().order_by("-fecha_hora_primera_publicacion"))
    contexto = {
        "lugares": [_datos_tarjeta(lugar) for lugar in visibles[:8]],
        # Datos reales para la portada (docs/DESIGN.md: concreto antes que decorativo)
        "total_lugares": len(visibles),
        "todas_las_comunas": Comuna.objects.order_by("-comuna_activa", "nombre_comuna"),
        "comunas": Comuna.objects.filter(comuna_activa=True),
        "categorias": Categoria.objects.filter(categoria_activa=True),
        "banners": Banner.vigentes(),
        "anuncios": Anuncio.vigentes().select_related("campana_descuento"),
    }
    return render(request, "portal/inicio.html", contexto)


def ofertas(request):
    """Ofertas: los anuncios vigentes y las campañas de descuento vigentes con sus lugares.
    La página existe siempre; si la administradora no ha publicado nada, lo dice."""
    ahora = timezone.now()
    visibles = {l.pk: l for l in _con_plan_vigente(_lugares_visibles())}
    campanas = []
    for campana in CampanaDescuento.objects.filter(
        campana_activa=True, fecha_hora_inicio_campana__lte=ahora, fecha_hora_fin_campana__gte=ahora,
    ).prefetch_related("lugares_en_campana").order_by("fecha_hora_fin_campana"):
        lugares = [_datos_tarjeta(visibles[e.lugar_id]) for e in campana.lugares_en_campana.all() if e.lugar_id in visibles and e.estado_participacion == "aceptada"]  # equipo B
        campanas.append({"campana": campana, "lugares": lugares})
    return render(request, "portal/ofertas.html", {
        "anuncios": Anuncio.vigentes().select_related("campana_descuento"),
        "campanas": campanas,
    })


def _fechas_y_personas(get):
    """Fechas y personas del buscador (portada o búsqueda). Devuelve (llegada, salida, personas, error)."""
    hoy = timezone.localdate()
    llegada = salida = None
    error = ""
    try:
        if get.get("llegada"):
            llegada = datetime.date.fromisoformat(get["llegada"])
        if get.get("salida"):
            salida = datetime.date.fromisoformat(get["salida"])
    except ValueError:
        error = "Revisa las fechas."
    if llegada and llegada < hoy:
        llegada, error = None, "La llegada no puede ser una fecha pasada."
    if llegada and salida and salida <= llegada:
        salida, error = None, "La salida tiene que ser después de la llegada."
    if llegada and not salida:
        salida = llegada + datetime.timedelta(days=1)  # Sin salida: una noche
    personas = 0
    for clave in ("personas", "adultos", "ninos"):
        valor = get.get(clave, "")
        if valor.isdigit():
            personas += int(valor)
    return llegada, salida, min(personas, 50), error


def _disponible(lugar, llegada, salida, personas):
    """El lugar tiene algo que se puede reservar esas fechas para esas personas (regla 20)."""
    from reservas import reglas
    if not lugar.reservas_habilitadas:
        return False
    for unidad in lugar.unidades.all():
        if unidad.unidad_activa and unidad.capacidad_personas >= max(personas, 1) and \
                reglas.unidad_disponible(unidad, llegada, salida, max(personas, 1)):
            return True
    for actividad in lugar.actividades.all():
        if actividad.servicio_recreativo_activo and actividad.capacidad_personas >= max(personas, 1):
            dias = (salida - llegada).days or 1
            for n in range(dias):
                dia = llegada + datetime.timedelta(days=n)
                if not actividad.bloqueos.filter(fecha_inicio_bloqueo__lte=dia, fecha_fin_bloqueo__gte=dia,
                                                 hora_inicio_bloqueo__isnull=True).exists():  # un cierre de unas horas no la saca del día
                    return True
    return False


def buscar(request):
    lugares = _lugares_visibles()
    texto = request.GET.get("que", "").strip()
    comuna = request.GET.get("comuna", "")
    categoria = request.GET.get("categoria", "")
    tipo = request.GET.get("tipo", "")  # Menú del diseño: Alojamientos (alo) o Actividades (act)
    if texto:
        lugares = lugares.filter(Q(nombre_lugar__icontains=texto) | Q(descripcion_lugar__icontains=texto))
    if comuna.isdigit():
        lugares = lugares.filter(comuna_id=int(comuna))
    if categoria.isdigit():
        lugares = lugares.filter(categorias_del_lugar__categoria_id=int(categoria))
    if tipo == "alo":
        lugares = lugares.filter(unidades__unidad_activa=True)
    elif tipo == "act":
        lugares = lugares.filter(actividades__servicio_recreativo_activo=True)
    resultado = [_datos_tarjeta(l) for l in _con_plan_vigente(lugares.distinct().order_by("nombre_lugar"))]
    # Fechas y personas del buscador: solo los lugares con algo disponible (antes se ignoraban).
    llegada, salida, personas, error_fechas = _fechas_y_personas(request.GET)
    solo_publicidad_ocultos = 0
    if llegada:
        disponibles = []
        for lugar in resultado:
            if not lugar.reservas_habilitadas:
                solo_publicidad_ocultos += 1
            elif _disponible(lugar, llegada, salida, personas):
                disponibles.append(lugar)
        resultado = disponibles
    elif personas:
        resultado = [l for l in resultado if not l.reservas_habilitadas or (l.capacidad_total or 0) >= personas]
    # Orden del diseño. "Recomendados" deja el orden por nombre.
    orden = request.GET.get("orden", "rec")
    sin_precio = 10**12
    if orden == "pa":
        resultado.sort(key=lambda l: l.precio_desde or sin_precio)
    elif orden == "pd":
        resultado.sort(key=lambda l: -(l.precio_desde or 0))
    elif orden == "cal":
        resultado.sort(key=lambda l: -(l.promedio_biotour or 0))
    elif orden == "nue":
        resultado.sort(key=lambda l: l.fecha_hora_primera_publicacion.timestamp() if l.fecha_hora_primera_publicacion else 0, reverse=True)
    contexto = {
        "lugares": resultado,
        "orden": orden,
        "comunas": Comuna.objects.filter(comuna_activa=True),
        "categorias": Categoria.objects.filter(categoria_activa=True),
        "filtro": {"que": texto, "comuna": comuna, "categoria": categoria, "tipo": tipo},
        "llegada": llegada, "salida": salida, "personas": personas, "error_fechas": error_fechas,
        "solo_publicidad_ocultos": solo_publicidad_ocultos,
        "comuna_elegida": Comuna.objects.filter(pk=comuna).first() if comuna.isdigit() else None,
        # Para que la categoría y la ficha conserven las fechas y las personas buscadas
        "qs_sin_categoria": _sin(request.GET, "categoria"),
        "qs_reserva": _solo(request.GET, ("llegada", "salida", "personas", "adultos", "ninos")),
    }
    return render(request, "portal/buscar.html", contexto)


def _sin(get, *claves):
    copia = get.copy()
    for clave in claves + ("page",):
        copia.pop(clave, None)
    return copia.urlencode()


def _solo(get, claves):
    from django.http import QueryDict
    q = QueryDict(mutable=True)
    for clave in claves:
        if get.get(clave):
            q[clave] = get[clave]
    return q.urlencode()


def ficha_lugar(request, id_lugar):
    lugar = get_object_or_404(
        LugarTuristico.objects.visibles_en_portal().select_related("comuna", "politica_cancelacion", "emprendedor"),
        pk=id_lugar,
    )
    if not _con_plan_vigente([lugar]):
        raise Http404("Lugar no disponible")
    unidades = lugar.unidades.filter(unidad_activa=True).select_related("tipo_servicio").prefetch_related("fotos")
    actividades = (
        lugar.actividades.filter(servicio_recreativo_activo=True).select_related("tipo_servicio").prefetch_related("fotos")
    )
    promedio, total_evaluaciones = lugar.calificacion_biotour()
    contexto = {
        "lugar": lugar,
        "fotos": lugar.fotos.filter(unidad_reservable__isnull=True, servicio_recreativo__isnull=True),
        "unidades": [(u, lugar.servicios_para(unidad=u)) for u in unidades],
        "actividades": [(a, lugar.servicios_para(actividad=a)) for a in actividades],
        "incluidos_generales": lugar.servicios_complementarios.filter(
            servicio_complementario_activo=True, es_adicional_pagado=False, compatibilidades__isnull=True,
        ),
        "categorias": lugar.categorias_del_lugar.filter(categoria__categoria_activa=True).select_related("categoria"),
        "promedio": promedio,
        "total_evaluaciones": total_evaluaciones,
        "evaluaciones": Evaluacion.objects.filter(
            reserva__lugar=lugar,
            tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
            estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
        ).select_related("reserva__viajero")[:10],
        "tramos": lugar.politica_cancelacion.tramos.all() if lugar.politica_cancelacion else [],
        # Para el diseño: promedio por criterio (solo evaluaciones publicadas) y adicionales pagados del lugar
        "criterios": _promedio_por_criterio(lugar),
        "adicionales": lugar.servicios_complementarios.filter(
            servicio_complementario_activo=True, es_adicional_pagado=True
        ),
        # Solo se ofrece "Reservar" si de verdad se puede (reglas 4, 16 y 23). Antes bastaba reservas_habilitadas.
        "puede_reservar": bool(lugar.reservas_habilitadas and lugar.emprendedor.puede_tener_reservas and (unidades or actividades)),
        "qs_reserva": _solo(request.GET, ("llegada", "salida", "personas", "adultos", "ninos")),
        "es_favorito": (
            request.user.is_authenticated and request.user.es_viajero and hasattr(request.user, "viajero")
            and lugar.favoritos.filter(viajero=request.user.viajero).exists()
        ),
    }
    return render(request, "portal/ficha_lugar.html", contexto)


def _promedio_por_criterio(lugar):
    """Promedio de cada criterio en las evaluaciones publicadas del viajero al lugar (para las barras de la ficha)."""
    from django.db.models import Avg

    from reservas.models import CalificacionPorCriterio

    filas = (
        CalificacionPorCriterio.objects.filter(
            evaluacion__reserva__lugar=lugar,
            evaluacion__tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
            evaluacion__estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
        )
        .values("criterio_evaluacion__nombre_criterio", "criterio_evaluacion__orden_en_formulario")
        .annotate(promedio=Avg("estrellas_criterio"))
        .order_by("criterio_evaluacion__orden_en_formulario")
    )
    return [
        {"nombre": f["criterio_evaluacion__nombre_criterio"], "promedio": f["promedio"], "porcentaje": round(f["promedio"] * 20)}
        for f in filas
    ]


def postula(request):
    """Nombre acordado con el equipo B (portal:postula). Muestra el formulario Postula tu pyme del equipo A."""
    return postular(request)


def terminos(request, publico):
    """Términos vigentes para viajeros o para prestadores. Se ven sin cuenta."""
    if publico not in PublicoDeTerminos.values:
        raise Http404("No existen esos términos")
    contexto = {
        "version": VersionTerminos.vigente(publico),
        "publico": PublicoDeTerminos(publico).label,
        "codigo_publico": publico,
        # Para el diseño: las tres políticas de cancelación con sus tramos (vienen de la base)
        "politicas": PoliticaCancelacion.objects.filter(politica_activa=True).prefetch_related("tramos"),
    }
    return render(request, "portal/terminos.html", contexto)


@login_required
def aceptar_terminos(request):
    """Pide aceptar la versión vigente cuando hay una nueva que pide aceptación."""
    version = version_por_aceptar(request.user)
    if version is None:
        return redirect("portal:inicio")

    if request.method == "POST":
        formulario = FormularioAceptarTerminos(request.POST)
        if formulario.is_valid():
            AceptacionTerminos.objects.create(usuario=request.user, version_terminos=version)
            messages.success(request, "Gracias. Quedó registrada tu aceptación.")
            return redirect("portal:inicio")
    else:
        formulario = FormularioAceptarTerminos()
    return render(request, "portal/aceptar_terminos.html", {"version": version, "formulario": formulario})
