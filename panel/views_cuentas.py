"""Panel · Cuentas: ver cuentas, suspenderlas y reactivarlas."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from cuentas import servicios
from cuentas.models import Usuario
from cuentas.opciones import EstadoCuenta, RolUsuario
from cuentas.permisos import solo_administradora

from .forms import FormularioReactivacion, FormularioSuspension
from .models import HistorialDeAccion


@solo_administradora
def lista_cuentas(request):
    cuentas = Usuario.objects.all().order_by("correo_usuario")
    rol = request.GET.get("rol", "")
    estado = request.GET.get("estado", "")
    buscar = request.GET.get("buscar", "").strip()
    if rol:
        cuentas = cuentas.filter(rol_usuario=rol)
    if estado:
        cuentas = cuentas.filter(estado_cuenta=estado)
    if buscar:
        cuentas = cuentas.filter(correo_usuario__icontains=buscar)
    contexto = {
        "cuentas": cuentas,
        "rol": rol,
        "estado": estado,
        "buscar": buscar,
        "roles": RolUsuario.choices,
        "estados": EstadoCuenta.choices,
    }
    return render(request, "panel/cuentas/lista.html", contexto)


@solo_administradora
def detalle_cuenta(request, id_usuario):
    cuenta = get_object_or_404(Usuario, pk=id_usuario)
    historial = HistorialDeAccion.objects.filter(
        tabla_afectada=Usuario._meta.db_table, id_fila_afectada=cuenta.pk
    ).select_related("usuario_que_actuo")
    contexto = {
        "cuenta": cuenta,
        "suspensiones": cuenta.suspensiones.all(),
        "historial": historial,
        "puede_suspender": cuenta.estado_cuenta == EstadoCuenta.ACTIVA
        and cuenta.rol_usuario != RolUsuario.ADMINISTRADORA,
        "puede_reactivar": cuenta.estado_cuenta == EstadoCuenta.SUSPENDIDA,
        "formulario_suspension": FormularioSuspension(),
        "formulario_reactivacion": FormularioReactivacion(),
    }
    return render(request, "panel/cuentas/detalle.html", contexto)


def _mostrar_errores(request, error_o_formulario):
    if isinstance(error_o_formulario, ValidationError):
        mensajes = error_o_formulario.messages
    else:
        mensajes = [m for errores in error_o_formulario.errors.values() for m in errores]
    for mensaje in mensajes:
        messages.error(request, mensaje)


@solo_administradora
@require_POST
def suspender(request, id_usuario):
    cuenta = get_object_or_404(Usuario, pk=id_usuario)
    formulario = FormularioSuspension(request.POST)
    if formulario.is_valid():
        try:
            servicios.suspender_cuenta(
                cuenta,
                request.user,
                formulario.cleaned_data["tipo_medida_cuenta"],
                formulario.cleaned_data["motivo"],
                formulario.cleaned_data["fecha_hora_fin"],
            )
            messages.success(request, "Cuenta suspendida. Se le avisó a la persona.")
        except ValidationError as error:
            _mostrar_errores(request, error)
    else:
        _mostrar_errores(request, formulario)
    return redirect("panel:detalle_cuenta", id_usuario=cuenta.pk)


@solo_administradora
@require_POST
def reactivar(request, id_usuario):
    cuenta = get_object_or_404(Usuario, pk=id_usuario)
    formulario = FormularioReactivacion(request.POST)
    if formulario.is_valid():
        try:
            servicios.reactivar_cuenta(cuenta, request.user, formulario.cleaned_data["motivo"])
            messages.success(request, "Cuenta reactivada.")
        except ValidationError as error:
            _mostrar_errores(request, error)
    else:
        _mostrar_errores(request, formulario)
    return redirect("panel:detalle_cuenta", id_usuario=cuenta.pk)
