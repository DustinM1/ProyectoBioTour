from django.urls import path

from . import views

app_name = "pagos"

urlpatterns = [
    path("", views.mi_plan, name="mi_plan"),
    path("elegir/<str:codigo>/", views.elegir_plan, name="elegir_plan"),
    path("cancelar-cambio/", views.cancelar_cambio, name="cancelar_cambio"),
    path("cuotas/<str:referencia>/", views.cuota, name="cuota"),
    path("cuotas/<str:referencia>/pagar/", views.pagar, name="pagar"),
    path("cuotas/<str:referencia>/consultar/", views.consultar_pago, name="consultar_pago"),
    path("cuotas/<str:referencia>/simulacion/", views.pago_simulado, name="pago_simulado"),
    path("cuotas/<str:referencia>/anular/", views.anular_cuota, name="anular_cuota"),
    path("cuotas/<str:referencia>/retorno/", views.retorno_pago, name="retorno_pago"),
    path("aviso-mercado-pago/", views.aviso_mercado_pago, name="aviso_mercado_pago"),
]
