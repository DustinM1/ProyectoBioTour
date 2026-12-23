from django.urls import path

from . import views

app_name = 'reservas'

urlpatterns = [
    path('nueva/unidad/<int:id_unidad>/', views.nueva_unidad, name='nueva_unidad'),
    path('nueva/actividad/<int:id_actividad>/', views.nueva_actividad, name='nueva_actividad'),
    path('nueva/adicionales/', views.paso_adicionales, name='paso_adicionales'),
    path('nueva/revisar/', views.paso_revisar, name='paso_revisar'),
    path('mis-reservas/', views.mis_reservas, name='mis_reservas'),
    path('mis-favoritos/', views.mis_favoritos, name='mis_favoritos'),
    path('favorito/<int:id_lugar>/', views.favorito, name='favorito'),
    path('<str:codigo>/', views.detalle, name='detalle'),
    path('<str:codigo>/comprobante/', views.subir_comprobante, name='comprobante'),
    path('<str:codigo>/comprobante/<int:id_comprobante>/archivo/', views.archivo_comprobante, name='archivo_comprobante'),
    path('<str:codigo>/devolucion/archivo/', views.archivo_devolucion, name='archivo_devolucion'),
    path('<str:codigo>/pagar/', views.pagar_mercado_pago, name='pagar_mercado_pago'),
    path('<str:codigo>/pago-simulado/', views.pago_simulado, name='pago_simulado'),
    path('<str:codigo>/pago-retorno/', views.retorno_mercado_pago, name='retorno_mercado_pago'),
    path('<str:codigo>/pago-consultar/', views.consultar_mercado_pago, name='consultar_mercado_pago'),
    path('<str:codigo>/cancelar/', views.cancelar, name='cancelar'),
    path('<str:codigo>/otra-fecha/', views.responder_reprogramacion, name='responder_reprogramacion'),
    path('<str:codigo>/evaluar/', views.evaluar, name='evaluar'),
    path('<str:codigo>/aviso-evaluacion/', views.aviso_evaluacion, name='aviso_evaluacion'),
]
