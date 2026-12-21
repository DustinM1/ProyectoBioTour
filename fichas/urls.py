from django.urls import path

from . import views

app_name = 'fichas'

urlpatterns = [
    path('', views.panel, name='panel'),
    # Integrante 2: ficha del lugar en 5 pasos y fotos
    path('lugar/nuevo/', views.lugar_nuevo, name='lugar_nuevo'),
    path('lugar/<int:id_lugar>/', views.lugar_editar, name='lugar_editar'),
    path('lugar/<int:id_lugar>/fotos/', views.fotos, name='fotos'),
    path('lugar/<int:id_lugar>/fotos/<int:id_foto>/', views.foto_accion, name='foto_accion'),
    path('lugar/<int:id_lugar>/cabanas/', views.unidades, name='unidades'),
    path('lugar/<int:id_lugar>/cabanas/nueva/', views.unidad_form, name='unidad_nueva'),
    path('lugar/<int:id_lugar>/cabanas/<int:id_unidad>/', views.unidad_form, name='unidad_editar'),
    path('lugar/<int:id_lugar>/cabanas/<int:id_unidad>/activar/', views.unidad_activar, name='unidad_activar'),
    path('lugar/<int:id_lugar>/actividades/', views.actividades, name='actividades'),
    path('lugar/<int:id_lugar>/actividades/nueva/', views.actividad_form, name='actividad_nueva'),
    path('lugar/<int:id_lugar>/actividades/<int:id_actividad>/', views.actividad_form, name='actividad_editar'),
    path('lugar/<int:id_lugar>/actividades/<int:id_actividad>/activar/', views.actividad_activar, name='actividad_activar'),
    path('lugar/<int:id_lugar>/servicios/', views.adicionales, name='adicionales'),
    path('lugar/<int:id_lugar>/servicios/nuevo/', views.adicional_form, name='adicional_nuevo'),
    path('lugar/<int:id_lugar>/servicios/<int:id_adicional>/', views.adicional_form, name='adicional_editar'),
    path('lugar/<int:id_lugar>/servicios/<int:id_adicional>/activar/', views.adicional_activar, name='adicional_activar'),
    path('lugar/<int:id_lugar>/cancelacion-y-pago/', views.politica, name='politica'),
    path('lugar/<int:id_lugar>/estado/', views.cambiar_estado, name='cambiar_estado'),
    path('lugar/<int:id_lugar>/volver-a-publicar/', views.pedir_volver, name='pedir_volver'),
    # Integrante 4: reservas recibidas, fechas cerradas, calendario y evaluaciones
    path('reservas/', views.reservas_recibidas, name='reservas_recibidas'),
    path('reservas/<str:codigo>/aceptar/', views.aceptar_reserva, name='aceptar_reserva'),
    path('reservas/<str:codigo>/cancelar/', views.cancelar_reserva, name='cancelar_reserva'),
    path('reservas/<str:codigo>/revisar-pago/', views.observar_pago, name='observar_pago'),
    path('reservas/<str:codigo>/otra-fecha/', views.proponer_reprogramacion, name='proponer_reprogramacion'),
    path('reservas/<str:codigo>/otra-fecha/retirar/', views.anular_reprogramacion, name='anular_reprogramacion'),
    path('reservas/<str:codigo>/no-se-presento/', views.no_se_presento, name='no_se_presento'),
    path('reservas/<str:codigo>/devolucion/', views.registrar_devolucion, name='registrar_devolucion'),
    path('reservas/<str:codigo>/evaluar-viajero/', views.evaluar_viajero, name='evaluar_viajero'),
    path('fechas-cerradas/', views.bloqueos, name='bloqueos'),
    path('fechas-cerradas/<int:id_bloqueo>/abrir/', views.abrir_fechas, name='abrir_fechas'),
    path('calendario/', views.calendario, name='calendario'),
    path('evaluaciones/', views.evaluaciones, name='evaluaciones'),
    path('evaluaciones/<int:id_evaluacion>/responder/', views.responder_evaluacion, name='responder_evaluacion'),
    path('evaluaciones/<int:id_evaluacion>/pedir-revision/', views.reportar_evaluacion, name='reportar_evaluacion'),
    # Equipo B: campañas y cupones (la pyme decide si asume el descuento)
    path('campanas-y-cupones/', views.campanas_y_cupones, name='campanas_y_cupones'),
    path('campanas-y-cupones/campana/<int:id_campana>/<int:id_lugar>/', views.participar_campana, name='participar_campana'),
    path('campanas-y-cupones/cupon/<int:id_cupon>/', views.responder_cupon, name='responder_cupon'),
]
