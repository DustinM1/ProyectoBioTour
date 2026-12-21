from django.urls import path

from . import views

app_name = "portal"

# Los nombres portal:inicio, portal:buscar, portal:ficha_lugar y portal:postula
# son los acordados con el equipo B. No se cambian.
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("buscar/", views.buscar, name="buscar"),
    path("ofertas/", views.ofertas, name="ofertas"),
    path("lugar/<int:id_lugar>/", views.ficha_lugar, name="ficha_lugar"),
    path("postula/", views.postula, name="postula"),
    path("terminos/aceptar/", views.aceptar_terminos, name="aceptar_terminos"),
    path("terminos/<str:publico>/", views.terminos, name="terminos"),
]
