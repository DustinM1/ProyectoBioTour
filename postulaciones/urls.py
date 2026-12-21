from django.urls import path

from . import views

app_name = "postulaciones"

urlpatterns = [
    path("postula-tu-pyme/", views.postular, name="postular"),
    path("postula-tu-pyme/enviada/", views.postulacion_enviada, name="enviada"),
]
