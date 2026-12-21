"""Panel · secciones que funcionan igual: lista, agregar y editar.

Contenido (banners, campañas, anuncios), planes, cupones y las listas de la página
(comunas, categorías, tipos de servicio, comodidades, criterios). Lo que cambia entre
ellas está en el diccionario SECCIONES. Así Catalina no necesita el administrador de Django.
No hay botón para borrar: para que algo deje de verse, se desmarca "activo" (regla 1).
"""
from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from catalogos.models import Categoria, Comodidad, Comuna, CriterioEvaluacion, PlanSuscripcion, TipoServicio
from contenido.forms import FormularioAnuncio, FormularioBanner
from gestion.models import Cupon

from .forms_listas import (
    FormularioCampanaConLugares, FormularioCategoria, FormularioComodidad, FormularioComuna, FormularioCriterio,
    FormularioCupon, FormularioPlan, FormularioTipoServicio,
)
from contenido.models import Anuncio, Banner, CampanaDescuento
from cuentas.permisos import solo_administradora

from .historial import registrar_accion

SECCIONES = {
    "banners": {
        "titulo": "Banners de portada",
        "grupo": "Contenido del portal",
        "modelo": Banner,
        "formulario": FormularioBanner,
        "columnas": [
            ("Título", "__str__"),
            ("Desde", "fecha_hora_inicio_banner"),
            ("Hasta", "fecha_hora_fin_banner"),
            ("Orden", "orden_en_carrusel"),
            ("Activo", "banner_activo"),
        ],
    },
    "campanas": {
        "titulo": "Campañas de descuento",
        "grupo": "Contenido del portal",
        "descripcion": "Al editar una campaña eliges los lugares que entran. Se muestran en la página Ofertas.",
        "modelo": CampanaDescuento,
        "formulario": FormularioCampanaConLugares,
        "columnas": [
            ("Campaña", "nombre_campana"),
            ("Tipo", "get_tipo_descuento_display"),
            ("Valor", "valor_descuento"),
            ("Desde", "fecha_hora_inicio_campana"),
            ("Hasta", "fecha_hora_fin_campana"),
            ("Lugares", "total_lugares"),
            ("Activa", "campana_activa"),
        ],
    },
    "anuncios": {
        "titulo": "Anuncios del carrusel",
        "grupo": "Contenido del portal",
        "modelo": Anuncio,
        "formulario": FormularioAnuncio,
        "columnas": [
            ("Título", "titulo_anuncio"),
            ("Campaña", "campana_descuento"),
            ("Desde", "fecha_hora_inicio_anuncio"),
            ("Hasta", "fecha_hora_fin_anuncio"),
            ("Activo", "anuncio_activo"),
        ],
    },
    "planes": {
        "titulo": "Planes",
        "grupo": "Pymes",
        "descripcion": "Precios y beneficios de los tres planes. Lo que cambies aquí se ve en Postula tu pyme y en Mi plan.",
        "modelo": PlanSuscripcion,
        "formulario": FormularioPlan,
        "sin_agregar": True,  # Los planes son tres y fijos (código digital, impulso, medida)
        "columnas": [
            ("Plan", "nombre_plan"), ("Nombre", "nombre_comercial_plan"), ("Precio mensual", "precio_mensual_pesos"),
            ("Videos al mes", "videos_mensuales_incluidos"), ("Al postular", "disponible_al_postular"),
        ],
    },
    "cupones": {
        "titulo": "Cupones de descuento",
        "grupo": "Contenido del portal",
        "descripcion": "El viajero escribe el código en el paso 3 de la reserva. Sirven para cabañas y espacios.",
        "modelo": Cupon,
        "formulario": FormularioCupon,
        "columnas": [
            ("Código", "codigo_cupon"), ("Tipo", "get_tipo_descuento_display"), ("Valor", "valor_descuento"),
            ("Sirve para", "get_alcance_cupon_display"), ("Hasta", "fecha_hora_fin_cupon"), ("Activo", "cupon_activo"),
            ("Aceptado por la pyme", "aceptado_por_la_pyme"),
        ],
    },
    "comunas": {
        "titulo": "Comunas", "grupo": "Listas de la página", "modelo": Comuna, "formulario": FormularioComuna,
        "columnas": [("Comuna", "nombre_comuna"), ("Activa", "comuna_activa")],
    },
    "categorias": {
        "titulo": "Categorías", "grupo": "Listas de la página", "modelo": Categoria, "formulario": FormularioCategoria,
        "descripcion": "Las de \"¿Qué te gustaría hacer?\" en la portada.",
        "columnas": [("Categoría", "nombre_categoria"), ("Activa", "categoria_activa")],
    },
    "tipos": {
        "titulo": "Tipos de servicio", "grupo": "Listas de la página", "modelo": TipoServicio, "formulario": FormularioTipoServicio,
        "descripcion": "Los que marca la pyme al postular y al crear sus cabañas y actividades.",
        "columnas": [("Tipo", "nombre_tipo_servicio"), ("Grupo", "get_grupo_tipo_servicio_display"), ("Activo", "tipo_servicio_activo")],
    },
    "comodidades": {
        "titulo": "Comodidades", "grupo": "Listas de la página", "modelo": Comodidad, "formulario": FormularioComodidad,
        "columnas": [("Comodidad", "nombre_comodidad"), ("Activa", "comodidad_activa")],
    },
    "criterios": {
        "titulo": "Criterios de evaluación", "grupo": "Listas de la página", "modelo": CriterioEvaluacion,
        "formulario": FormularioCriterio,
        "descripcion": "Las partes que el viajero puede calificar después de su visita (opcionales).",
        "columnas": [("Criterio", "nombre_criterio"), ("Orden", "orden_en_formulario"), ("Activo", "criterio_activo")],
    },
}


def _seccion(nombre):
    if nombre not in SECCIONES:
        raise Http404("Sección no encontrada")
    return SECCIONES[nombre]


def _valor(objeto, atributo):
    if atributo == "total_lugares":
        return objeto.lugares_en_campana.filter(estado_participacion="aceptada").count()  # equipo B: los que aceptaron
    valor = getattr(objeto, atributo)
    return valor() if callable(valor) else valor  # Ej.: get_tipo_descuento_display()


@solo_administradora
def lista(request, seccion):
    datos = _seccion(seccion)
    filas = [
        (objeto, [_valor(objeto, atributo) for _, atributo in datos["columnas"]])
        for objeto in datos["modelo"].objects.all()
    ]
    contexto = {
        "seccion": seccion,
        "titulo": datos["titulo"],
        "grupo": datos.get("grupo", ""),
        "descripcion": datos.get("descripcion", ""),
        "sin_agregar": datos.get("sin_agregar", False),
        "encabezados": [etiqueta for etiqueta, _ in datos["columnas"]],
        "filas": filas,
    }
    return render(request, "panel/contenido/lista.html", contexto)


@solo_administradora
def editar(request, seccion, id_objeto=None):
    """Sin id_objeto crea uno nuevo. Con id_objeto edita ese."""
    datos = _seccion(seccion)
    objeto = get_object_or_404(datos["modelo"], pk=id_objeto) if id_objeto else None
    if objeto is None and datos.get("sin_agregar"):
        raise Http404("En esta sección no se agregan filas")

    if request.method == "POST":
        formulario = datos["formulario"](request.POST, request.FILES, instance=objeto)
        if formulario.is_valid():
            nuevo = objeto is None
            guardado = formulario.save(commit=False)  # Todavía no se guarda en MySQL
            if nuevo and any(c.name == "administradora" for c in datos["modelo"]._meta.fields):
                guardado.administradora = request.user
            guardado.save()
            if hasattr(formulario, "guardar_lugares"):
                formulario.guardar_lugares(guardado)
            if hasattr(formulario, "despues_de_guardar"):  # equipo B: avisos a la pyme (cupones)
                formulario.despues_de_guardar(guardado, nuevo)
            registrar_accion(
                request.user,
                f"{'creó' if nuevo else 'editó'}: {guardado}",
                guardado,
                seccion=datos["titulo"],
            )
            messages.success(request, "Guardado.")
            return redirect("panel:contenido_lista", seccion=seccion)
    else:
        formulario = datos["formulario"](instance=objeto)

    contexto = {"seccion": seccion, "titulo": datos["titulo"], "grupo": datos.get("grupo", ""), "formulario": formulario, "objeto": objeto}
    return render(request, "panel/contenido/editar.html", contexto)
