from django import forms
from django.contrib import admin

from postulaciones.models import (
    ComodidadDelEmprendedor,
    DocumentoDelEmprendedor,
    TipoServicioDelEmprendedor,
)

from .models import Emprendedor, SuspensionCuenta, Usuario, Viajero


class FormularioUsuario(forms.ModelForm):
    """Agrega un campo para escribir una contraseña nueva.

    La contraseña nunca se muestra: en la tabla solo queda cifrada.
    """

    nueva_contrasena = forms.CharField(
        label="Nueva contraseña",
        widget=forms.PasswordInput,
        required=False,
        help_text="Déjala vacía para no cambiarla.",
    )

    class Meta:
        model = Usuario
        fields = [
            "correo_usuario",
            "rol_usuario",
            "estado_cuenta",
            "correo_verificado",
            "fecha_hora_verificacion_correo",
        ]

    def save(self, commit=True):
        usuario = super().save(commit=False)
        if self.cleaned_data["nueva_contrasena"]:
            usuario.set_password(self.cleaned_data["nueva_contrasena"])
        elif not usuario.pk:
            usuario.set_unusable_password()
        if commit:
            usuario.save()
        return usuario


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    form = FormularioUsuario
    list_display = ["correo_usuario", "rol_usuario", "estado_cuenta", "correo_verificado"]
    list_filter = ["rol_usuario", "estado_cuenta"]
    search_fields = ["correo_usuario"]
    readonly_fields = ["fecha_hora_registro_cuenta", "last_login"]


@admin.register(Viajero)
class ViajeroAdmin(admin.ModelAdmin):
    list_display = ["nombre_viajero", "apellido_paterno_viajero", "usuario"]
    search_fields = ["nombre_viajero", "apellido_paterno_viajero", "usuario__correo_usuario"]


class TipoServicioDelEmprendedorEnLinea(admin.TabularInline):
    model = TipoServicioDelEmprendedor
    extra = 0


class ComodidadDelEmprendedorEnLinea(admin.TabularInline):
    model = ComodidadDelEmprendedor
    extra = 0


class DocumentoDelEmprendedorEnLinea(admin.TabularInline):
    model = DocumentoDelEmprendedor
    extra = 0


@admin.register(Emprendedor)
class EmprendedorAdmin(admin.ModelAdmin):
    list_display = [
        "nombre_emprendimiento",
        "estado_postulacion",
        "situacion_tributaria",
        "estado_revision_tributaria",
        "plan_suscripcion_postulacion",
        "usuario",
    ]
    list_filter = ["estado_postulacion", "situacion_tributaria", "estado_revision_tributaria"]
    search_fields = ["nombre_emprendimiento", "correo_postulacion", "rut_emprendimiento"]
    inlines = [
        TipoServicioDelEmprendedorEnLinea,
        ComodidadDelEmprendedorEnLinea,
        DocumentoDelEmprendedorEnLinea,
    ]


@admin.register(SuspensionCuenta)
class SuspensionCuentaAdmin(admin.ModelAdmin):
    list_display = ["usuario", "tipo_medida_cuenta", "fecha_hora_inicio_suspension", "fecha_hora_fin_suspension"]
    list_filter = ["tipo_medida_cuenta"]
