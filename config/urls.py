from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from config import archivos_privados

urlpatterns = [
    path("admin/", admin.site.urls),
    path("archivos-privados/<path:nombre>", archivos_privados.ver_archivo_privado, name="archivo_privado"),
    path("cuentas/", include("cuentas.urls")),
    path("emprendedor/", include("fichas.urls")),
    path("reservas/", include("reservas.urls")),
    path("panel/", include("panel.urls")),
    path("mi-plan/", include("pagos.urls")),
    path("", include("postulaciones.urls")),
    path("", include("portal.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = "BioTour · administración"
admin.site.site_title = "BioTour"
admin.site.index_title = "Tablas de BioTour"
