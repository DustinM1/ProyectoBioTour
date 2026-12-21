"""Rutas principales de BioTour.

Cada app tiene su propio archivo urls.py, y aquí solo se "incluyen".
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("cuentas.urls")),
    path("emprendedor/", include("fichas.urls")),  # Panel del emprendedor (equipo B)
    path("reservas/", include("reservas.urls")),  # Reservas del viajero (equipo B)
    path("panel/", include("panel.urls")),
    path("mi-plan/", include("pagos.urls")),
    path("", include("postulaciones.urls")),
    path("", include("portal.urls")),
]

# Solo en desarrollo: Django muestra los archivos subidos a media/
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Textos del administrador de Django
admin.site.site_header = "BioTour · administración"
admin.site.site_title = "BioTour"
admin.site.index_title = "Tablas de BioTour"
