from django.urls import path

from . import views_evaluaciones, views_lugares, views, views_contenido, views_cuentas, views_suscripciones, views_terminos, views_reservas

app_name = "panel"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("postulaciones/", views.lista_postulaciones, name="lista_postulaciones"),
    path("postulaciones/<int:id_emprendedor>/", views.detalle_postulacion, name="detalle_postulacion"),
    path(
        "postulaciones/<int:id_emprendedor>/visita-por-agendar/",
        views.pasar_a_visita_por_agendar,
        name="pasar_a_visita_por_agendar",
    ),
    path("postulaciones/<int:id_emprendedor>/agendar-visita/", views.agendar_visita, name="agendar_visita"),
    path("postulaciones/<int:id_emprendedor>/visita-realizada/", views.visita_realizada, name="visita_realizada"),
    path("postulaciones/<int:id_emprendedor>/revision-sii/", views.revision_sii, name="revision_sii"),
    path("postulaciones/<int:id_emprendedor>/aprobar/", views.aprobar, name="aprobar"),
    path("postulaciones/<int:id_emprendedor>/rechazar/", views.rechazar, name="rechazar"),
    path(
        "postulaciones/<int:id_emprendedor>/datos-comerciales/", views.datos_comerciales, name="datos_comerciales"
    ),
    path("documentos/<int:id_documento>/", views.ver_documento, name="ver_documento"),
    # Planes
    path("suscripciones/", views_suscripciones.lista_suscripciones, name="lista_suscripciones"),
    path("suscripciones/configuracion/", views_suscripciones.configuracion_planes, name="configuracion_planes"),
    path("reservas/configuracion/", views_reservas.configuracion_reservas, name="configuracion_reservas"),  # equipo B
    path("suscripciones/videos/", views_suscripciones.videos, name="videos"),
    path("historial/", views.historial, name="historial"),
    # Contenido: seccion es "banners", "campanas" o "anuncios"
    path("contenido/<str:seccion>/", views_contenido.lista, name="contenido_lista"),
    path("contenido/<str:seccion>/agregar/", views_contenido.editar, name="contenido_crear"),
    path("contenido/<str:seccion>/<int:id_objeto>/", views_contenido.editar, name="contenido_editar"),
    # Términos y condiciones
    path("terminos/", views_terminos.lista_terminos, name="lista_terminos"),
    path("terminos/nueva/", views_terminos.nueva_version_terminos, name="nueva_version_terminos"),
    # Cuentas
    path("cuentas/", views_cuentas.lista_cuentas, name="lista_cuentas"),
    path("cuentas/<int:id_usuario>/", views_cuentas.detalle_cuenta, name="detalle_cuenta"),
    path("cuentas/<int:id_usuario>/suspender/", views_cuentas.suspender, name="suspender"),
    path("cuentas/<int:id_usuario>/reactivar/", views_cuentas.reactivar, name="reactivar"),
    path("evaluaciones/", views_evaluaciones.lista_evaluaciones, name="evaluaciones"),
    path("evaluaciones/<int:id_evaluacion>/revisar/", views_evaluaciones.revisar_evaluacion, name="revisar_evaluacion"),
    path("evaluaciones/<int:id_evaluacion>/respuesta/", views_evaluaciones.revisar_respuesta, name="revisar_respuesta"),
    path("evaluaciones/<int:id_evaluacion>/reporte/", views_evaluaciones.revisar_reporte, name="revisar_reporte"),  # equipo B
    path("lugares/", views_lugares.lista_lugares, name="lugares"),
    path("lugares/<int:id_lugar>/", views_lugares.detalle_lugar, name="detalle_lugar"),
    path("lugares/<int:id_lugar>/verificar/", views_lugares.verificar_lugar, name="verificar_lugar"),
    path("lugares/<int:id_lugar>/sancionar/", views_lugares.sancionar, name="sancionar"),
    path("lugares/<int:id_lugar>/levantar-sancion/", views_lugares.levantar_sancion, name="levantar_sancion"),
    path("solicitudes/<int:id_solicitud>/responder/", views_lugares.responder_solicitud, name="responder_solicitud"),
    path("politicas/", views_lugares.lista_politicas, name="politicas"),
    path("politicas/nueva/", views_lugares.editar_politica, name="politica_nueva"),
    path("politicas/<int:id_politica>/", views_lugares.editar_politica, name="politica_editar"),
]
