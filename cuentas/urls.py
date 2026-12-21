"""Cuentas: ingresar, salir y registro de viajeros (equipo B), y crear contraseña (equipo A).

UNIÓN: el inicio de sesión provisorio del equipo A se reemplazó por el del equipo B.
"""
from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views
from .forms import OlvideContrasenaForm

app_name = "cuentas"

urlpatterns = [
    path("ingresar/", views.IngresarView.as_view(), name="ingresar"),
    path("salir/", views.SalirView.as_view(), name="salir"),
    path("registro/", views.registro_viajero, name="registro_viajero"),
    path("inicio/", views.despues_de_ingresar, name="despues_de_ingresar"),
    # La cuenta nueva de un emprendedor aprobado crea aquí su contraseña (enlace que llega por correo).
    # Es la tarea 1 del Integrante 1 del equipo B, que el equipo A ya dejó hecha.
    path(
        "crear-contrasena/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(success_url=reverse_lazy("cuentas:contrasena_creada")),
        name="crear_contrasena",
    ),
    path("crear-contrasena/lista/", auth_views.PasswordResetCompleteView.as_view(), name="contrasena_creada"),
    # Integrante 1 (equipo B): olvidé mi contraseña, cambiar contraseña, mi perfil, avisos, verificar correo, cerrar cuenta.
    path(
        "olvide-mi-contrasena/",
        auth_views.PasswordResetView.as_view(
            template_name="registration/olvide_contrasena.html",
            form_class=OlvideContrasenaForm,
            email_template_name="registration/olvide_contrasena_correo.txt",
            subject_template_name="registration/olvide_contrasena_asunto.txt",
            success_url=reverse_lazy("cuentas:olvide_enviado"),
        ),
        name="olvide_contrasena",
    ),
    path(
        "olvide-mi-contrasena/enviado/",
        auth_views.PasswordResetDoneView.as_view(template_name="registration/olvide_contrasena_enviado.html"),
        name="olvide_enviado",
    ),
    path(
        "cambiar-contrasena/",
        auth_views.PasswordChangeView.as_view(
            template_name="registration/cambiar_contrasena.html", success_url=reverse_lazy("cuentas:contrasena_cambiada"),
        ),
        name="cambiar_contrasena",
    ),
    path(
        "cambiar-contrasena/lista/",
        auth_views.PasswordChangeDoneView.as_view(template_name="registration/contrasena_cambiada.html"),
        name="contrasena_cambiada",
    ),
    path("mi-perfil/", views.mi_perfil, name="mi_perfil"),
    path("mi-perfil/cerrar-cuenta/", views.cerrar_cuenta, name="cerrar_cuenta"),
    path("mis-avisos/", views.mis_avisos, name="mis_avisos"),
    path("verificar-correo/reenviar/", views.reenviar_verificacion, name="reenviar_verificacion"),
    path("verificar-correo/<uidb64>/<token>/", views.verificar_correo, name="verificar_correo"),
]
