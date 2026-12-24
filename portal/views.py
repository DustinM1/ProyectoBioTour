import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Exists, OuterRef, Prefetch, Q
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
from gestion.models import LugarEnCampana
from reservas.models import Evaluacion


def _lugares_visibles():
    from pagos.models import CuotaSuscripcion
    return (
        LugarTuristico.objects.visibles_en_portal()
        .con_calificacion()
        .annotate(cuota_en_revision=Exists(CuotaSuscripcion.objects.filter(emprendedor=OuterRef("emprendedor"), en_revision=True)))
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
    unidades = [u for u in lugar.unidades.all() if u.unidad_activa]
    actividades = [a for a in lugar.actividades.all() if a.servicio_recreativo_activo]
    lugar.clase_tarjeta = str((unidades or actividades)[0].tipo_servicio) if (unidades or actividades) else ""
    lugar.capacidad_max = max([u.capacidad_personas for u in unidades] or [0])
    lugar.capacidad_total = max([x.capacidad_personas for x in unidades + actividades] or [0])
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
    if hasattr(lugar, "_campanas"):
        lugar.campana = max(lugar._campanas, key=lambda c: c.descuento_sobre(lugar.precio_desde or 0), default=None)
    else:
        lugar.campana = CampanaDescuento.vigente_para(lugar, monto=lugar.precio_desde or 0)
    return lugar


def _con_plan_vigente(lugares):
    from pagos.models import ConfiguracionPlanes
    configuracion = ConfiguracionPlanes.obtener()
    lugares = list(lugares)
    for lugar in lugares:
        lugar.emprendedor._configuracion_planes = configuracion
        if hasattr(lugar, "cuota_en_revision"):
            lugar.emprendedor._cuota_en_revision = lugar.cuota_en_revision
    vigentes = [l for l in lugares if l.emprendedor.acceso_vigente and not l.emprendedor.tiene_cuota_en_revision]
    ahora = timezone.now()
    campanas = {l.pk: [] for l in vigentes}
    for participacion in LugarEnCampana.objects.filter(
            lugar_id__in=campanas, estado_participacion="aceptada", campana_descuento__campana_activa=True,
            campana_descuento__fecha_hora_inicio_campana__lte=ahora, campana_descuento__fecha_hora_fin_campana__gt=ahora,
    ).select_related("campana_descuento"):
        campanas[participacion.lugar_id].append(participacion.campana_descuento)
    for lugar in vigentes:
        lugar._campanas = campanas[lugar.pk]
    return vigentes


DESTACADOS_POR_PESTANA = 12


def inicio(request):
    visibles = _con_plan_vigente(_lugares_visibles().order_by("-fecha_hora_primera_publicacion"))
    tarjetas = [_datos_tarjeta(lugar) for lugar in visibles]
    # "Todos" muestra los 12 más nuevos; cada pestaña (alojamientos, actividades, campings) trae sus propios 12.
    destacados, vistos = [], set()
    for indice, lugar in enumerate(tarjetas):
        lugar.en_todos = indice < DESTACADOS_POR_PESTANA
    for tipo in (None, "aloj", "act", "camp"):
        for lugar in [l for l in tarjetas if tipo is None or l.tipo_tarjeta == tipo][:DESTACADOS_POR_PESTANA]:
            if lugar.pk not in vistos:
                vistos.add(lugar.pk)
                destacados.append(lugar)
    contexto = {
        "lugares": destacados,
        "total_lugares": len(visibles),
        "todas_las_comunas": Comuna.objects.order_by("-comuna_activa", "nombre_comuna"),
        "comunas": Comuna.objects.filter(comuna_activa=True),
        "categorias": Categoria.objects.filter(categoria_activa=True),
        "banners": Banner.vigentes(),
        "anuncios": Anuncio.vigentes().select_related("campana_descuento"),
    }
    return render(request, "portal/inicio.html", contexto)


def ofertas(request):
    ahora = timezone.now()
    visibles = {l.pk: l for l in _con_plan_vigente(_lugares_visibles())}
    campanas = []
    for campana in CampanaDescuento.objects.filter(
        campana_activa=True, fecha_hora_inicio_campana__lte=ahora, fecha_hora_fin_campana__gte=ahora,
    ).prefetch_related("lugares_en_campana").order_by("fecha_hora_fin_campana"):
        lugares = [_datos_tarjeta(visibles[e.lugar_id]) for e in campana.lugares_en_campana.all() if e.lugar_id in visibles and e.estado_participacion == "aceptada"]
        campanas.append({"campana": campana, "lugares": lugares})
    return render(request, "portal/ofertas.html", {
        "anuncios": Anuncio.vigentes().select_related("campana_descuento"),
        "campanas": campanas,
    })


def _fechas_y_personas(get):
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
        salida = llegada + datetime.timedelta(days=1)
    personas = 0
    for clave in ("personas", "adultos", "ninos"):
        valor = get.get(clave, "")
        if valor.isdigit():
            personas += int(valor)
    return llegada, salida, min(personas, 50), error


def _disponible(lugar, llegada, salida, personas):
    from reservas import reglas
    if not lugar.reservas_habilitadas:
        return False
    for unidad in lugar.unidades.all():
        if unidad.unidad_activa and unidad.capacidad_personas >= max(personas, 1) and \
                reglas.unidad_disponible(unidad, llegada, salida, max(personas, 1)):
            return True
    for actividad in lugar.actividades.all():
        if actividad.servicio_recreativo_activo and actividad.capacidad_personas >= max(personas, 1):
            dias = [llegada + datetime.timedelta(days=n) for n in range((salida - llegada).days or 1)]
            if reglas.algun_horario_libre(actividad, dias, max(personas, 1)):
                return True
    return False


def buscar(request):
    lugares = _lugares_visibles()
    texto = request.GET.get("que", "").strip()
    comuna = request.GET.get("comuna", "")
    categoria = request.GET.get("categoria", "")
    tipo = request.GET.get("tipo", "")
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
        "criterios": _promedio_por_criterio(lugar),
        "adicionales": lugar.servicios_complementarios.filter(
            servicio_complementario_activo=True, es_adicional_pagado=True
        ),
        "puede_reservar": bool(lugar.reservas_habilitadas and lugar.emprendedor.puede_tener_reservas and (unidades or actividades)),
        "qs_reserva": _solo(request.GET, ("llegada", "salida", "personas", "adultos", "ninos")),
        "es_favorito": (
            request.user.is_authenticated and request.user.es_viajero and hasattr(request.user, "viajero")
            and lugar.favoritos.filter(viajero=request.user.viajero).exists()
        ),
    }
    return render(request, "portal/ficha_lugar.html", contexto)


def _promedio_por_criterio(lugar):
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
    return postular(request)


def terminos(request, publico):
    if publico not in PublicoDeTerminos.values:
        raise Http404("No existen esos términos")
    contexto = {
        "version": VersionTerminos.vigente(publico),
        "publico": PublicoDeTerminos(publico).label,
        "codigo_publico": publico,
        "politicas": PoliticaCancelacion.objects.filter(politica_activa=True).prefetch_related("tramos"),
    }
    return render(request, "portal/terminos.html", contexto)


@login_required
def aceptar_terminos(request):
    version = version_por_aceptar(request.user)
    if version is None:
        return redirect("portal:inicio")

    if request.method == "POST":
        formulario = FormularioAceptarTerminos(request.POST)
        if formulario.is_valid():
            AceptacionTerminos.objects.get_or_create(usuario=request.user, version_terminos=version)
            messages.success(request, "Gracias. Quedó registrada tu aceptación.")
            return redirect("portal:inicio")
    else:
        formulario = FormularioAceptarTerminos()
    return render(request, "portal/aceptar_terminos.html", {"version": version, "formulario": formulario})
