"""
Cuentas: ingresar, salir y registro de viajeros.
A cargo del INTEGRANTE 1 del equipo B (ver GUIA_EQUIPO_B.md).
"""
import hashlib

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.cache import cache
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone

from catalogos import opciones
from contenido.models import AceptacionTerminos, VersionTerminos  # UNIÓN: antes en gestion

from django.contrib.auth import logout
from django.http import Http404
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.http import require_POST

from gestion.models import Aviso
from panel.models import HistorialDeAccion

from .forms import CerrarCuentaForm, IngresoForm, MisDatosViajeroForm, RegistroViajeroForm
from .verificacion import enviar_verificacion, generador_verificacion
from .models import Usuario, Viajero


# ---------------------------------------------------------------------------
# Bloqueo después de varios intentos fallidos (aporte de Javier, equipo B)
# 5 intentos malos con el mismo correo bloquean el ingreso por 15 minutos, aunque después
# se escriba la contraseña correcta. Se cuenta por correo, así una persona no bloquea a otra.
# ---------------------------------------------------------------------------
def _clave_intentos(correo):
    correo = (correo or '').strip().lower()
    return 'biotour_ingreso_' + hashlib.sha256(correo.encode()).hexdigest()


def _mensaje_bloqueo():
    minutos = max(1, settings.BIOTOUR_SEGUNDOS_BLOQUEO_INGRESO // 60)
    return (f'Demasiados intentos fallidos con este correo. Por tu seguridad, espera {minutos} minutos '
            'y vuelve a intentarlo, o usa "¿Olvidaste tu contraseña?".')


class IngresarView(LoginView):
    template_name = 'cuentas/ingresar.html'
    authentication_form = IngresoForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        correo = request.POST.get('username', '')
        if cache.get(_clave_intentos(correo), 0) >= settings.BIOTOUR_MAX_INTENTOS_INGRESO:
            # Formulario SIN los datos enviados (solo el correo como valor inicial): así no se valida
            # la contraseña, ni se consulta la base ni se calcula el cifrado mientras dura el bloqueo.
            form = self.get_form_class()(request, initial={'username': correo})
            form.cleaned_data = {}  # un formulario sin datos no lo tiene, y add_error lo necesita
            form.add_error(None, _mensaje_bloqueo())
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        cache.delete(_clave_intentos(form.cleaned_data.get('username')))
        respuesta = super().form_valid(form)
        if not form.cleaned_data.get('recordarme'):
            # Sin "recordarme", la sesión se cierra al cerrar el navegador.
            self.request.session.set_expiry(0)
        return respuesta

    def form_invalid(self, form):
        correo = self.request.POST.get('username')
        if correo:
            clave = _clave_intentos(correo)
            intentos = cache.get(clave, 0) + 1
            cache.set(clave, intentos, settings.BIOTOUR_SEGUNDOS_BLOQUEO_INGRESO)
            if intentos >= settings.BIOTOUR_MAX_INTENTOS_INGRESO:
                form.errors.clear()
                form.add_error(None, _mensaje_bloqueo())
        return super().form_invalid(form)


class SalirView(LogoutView):
    pass


@login_required
def despues_de_ingresar(request):
    """Después de ingresar, cada rol va a su pantalla principal."""
    usuario = request.user
    if usuario.es_administradora:
        return redirect('panel:inicio')  # UNIÓN: el panel de la administradora (equipo A)
    if usuario.es_emprendedor:
        return redirect('fichas:panel')
    return redirect('reservas:mis_reservas')


def registro_viajero(request):
    if request.user.is_authenticated:
        return redirect('cuentas:despues_de_ingresar')

    form = RegistroViajeroForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        datos = form.cleaned_data
        with transaction.atomic():
            usuario = Usuario.objects.create_user(
                correo_usuario=datos['correo_usuario'],
                password=datos['password1'],
                rol_usuario=opciones.RolUsuario.VIAJERO,
            )
            Viajero.objects.create(
                usuario=usuario,
                nombre_viajero=datos['nombre_viajero'].strip(),
                apellido_paterno_viajero=datos['apellido_paterno_viajero'].strip(),
                apellido_materno_viajero=datos['apellido_materno_viajero'].strip(),
                telefono_viajero=datos['telefono_viajero'].strip() or None,
            )
            # Guarda la aceptación de la versión vigente de los términos, si BioTour ya subió una.
            version = (
                VersionTerminos.objects.filter(
                    publico_de_terminos=opciones.PublicoDeTerminos.VIAJEROS,
                    fecha_hora_vigencia_terminos__lte=timezone.now(),
                ).order_by('-fecha_hora_vigencia_terminos').first()
            )
            if version:
                AceptacionTerminos.objects.create(usuario=usuario, version_terminos=version)

        login(request, usuario)
        enviar_verificacion(request, usuario)
        messages.success(
            request,
            f'¡Bienvenido a BioTour, {usuario.viajero.nombre_viajero}! Tu cuenta quedó lista. '
            'Te enviamos un correo para confirmar que es tuyo.',
        )
        return redirect('portal:inicio')

    return render(request, 'cuentas/registro_viajero.html', {'form': form})


# ---------------------------------------------------------------------------
# Mi perfil, mis avisos, verificar el correo y cerrar la cuenta (Integrante 1, tareas 3, 4, 5 y 7)
# ---------------------------------------------------------------------------

@login_required
def mi_perfil(request):
    """Mi perfil: datos de la cuenta y, para el viajero, sus datos editables. El correo no se cambia aquí."""
    usuario = request.user
    form = None
    if usuario.es_viajero and hasattr(usuario, 'viajero'):
        form = MisDatosViajeroForm(request.POST or None, instance=usuario.viajero)
        if request.method == 'POST' and form.is_valid():
            form.save()
            messages.success(request, 'Tus datos quedaron guardados.')
            return redirect('cuentas:mi_perfil')
    return render(request, 'cuentas/mi_perfil.html', {
        'form': form,
        'emprendedor': getattr(usuario, 'emprendedor', None) if usuario.es_emprendedor else None,
    })


@login_required
@require_POST
def reenviar_verificacion(request):
    if not request.user.correo_verificado:
        enviar_verificacion(request, request.user)
        messages.success(request, f'Te enviamos un correo a {request.user.correo_usuario}. Abre el enlace que trae.')
    return redirect('cuentas:mi_perfil')


def verificar_correo(request, uidb64, token):
    try:
        usuario = Usuario.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (Usuario.DoesNotExist, ValueError, TypeError, OverflowError):
        usuario = None
    if usuario is not None and usuario.correo_verificado:
        messages.success(request, 'Tu correo ya estaba confirmado.')
    elif usuario is not None and generador_verificacion.check_token(usuario, token):
        usuario.correo_verificado = True
        usuario.fecha_hora_verificacion_correo = timezone.now()
        usuario.save(update_fields=['correo_verificado', 'fecha_hora_verificacion_correo'])
        messages.success(request, '¡Listo! Tu correo quedó confirmado.')
    else:
        messages.error(request, 'El enlace no sirve o ya venció. Ingresa a "Mi perfil" y pide uno nuevo.')
    return redirect('cuentas:mi_perfil' if request.user.is_authenticated else 'cuentas:ingresar')


@login_required
def mis_avisos(request):
    """Mis avisos: los más nuevos primero. Al abrir la página, los no leídos quedan como leídos."""
    avisos = list(request.user.avisos.select_related('reserva', 'lugar')[:100])
    no_leidos = [a.pk for a in avisos if not a.aviso_leido]
    if no_leidos:
        Aviso.objects.filter(pk__in=no_leidos).update(aviso_leido=True)
    return render(request, 'cuentas/mis_avisos.html', {'avisos': avisos, 'no_leidos': set(no_leidos)})


@login_required
def cerrar_cuenta(request):
    """Cerrar mi cuenta (términos para viajeros, punto 32): estado cerrada_por_usuario. No se borra nada (regla 1)."""
    if not request.user.es_viajero:
        raise Http404
    from reservas.models import Reserva
    from reservas.reglas import ESTADOS_QUE_OCUPAN
    activas = Reserva.objects.filter(viajero=request.user.viajero, estado_reserva__in=ESTADOS_QUE_OCUPAN).count()
    form = CerrarCuentaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        usuario = request.user
        usuario.estado_cuenta = opciones.EstadoCuenta.CERRADA_POR_USUARIO
        usuario.save(update_fields=['estado_cuenta'])
        HistorialDeAccion.registrar(usuario, 'Cerró su cuenta', usuario, form.cleaned_data.get('motivo'), seccion='Cuentas')
        logout(request)
        messages.success(request, 'Tu cuenta quedó cerrada. Gracias por haber usado BioTour.')
        return redirect('portal:inicio')
    return render(request, 'cuentas/cerrar_cuenta.html', {'form': form, 'activas': activas})
