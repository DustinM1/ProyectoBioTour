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
from contenido.models import AceptacionTerminos, VersionTerminos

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


INTENTOS_POR_CONEXION = 20


def _ip(request):
    encabezado = getattr(settings, 'BIOTOUR_ENCABEZADO_IP', '')
    valor = request.META.get(encabezado, '') if encabezado else ''
    if valor:
        partes = [p.strip() for p in valor.split(',') if p.strip()]
        if partes:
            return partes[-1] if encabezado == 'HTTP_X_FORWARDED_FOR' else partes[0]
    return request.META.get('REMOTE_ADDR', '')


def _clave_intentos(correo, ip=''):
    correo = (correo or '').strip().lower()
    return 'biotour_ingreso_' + hashlib.sha256(f'{correo}|{ip}'.encode()).hexdigest()


def _clave_conexion(ip):
    return 'biotour_ingreso_ip_' + hashlib.sha256(ip.encode()).hexdigest()


def _sumar_intento(clave):
    cache.add(clave, 0, settings.BIOTOUR_SEGUNDOS_BLOQUEO_INGRESO)
    try:
        return cache.incr(clave)
    except ValueError:
        cache.set(clave, 1, settings.BIOTOUR_SEGUNDOS_BLOQUEO_INGRESO)
        return 1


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
        ip = _ip(request)
        if (cache.get(_clave_intentos(correo, ip), 0) >= settings.BIOTOUR_MAX_INTENTOS_INGRESO
                or cache.get(_clave_conexion(ip), 0) >= INTENTOS_POR_CONEXION):
            form = self.get_form_class()(request, initial={'username': correo})
            form.cleaned_data = {}
            form.add_error(None, _mensaje_bloqueo())
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        cache.delete(_clave_intentos(form.cleaned_data.get('username'), _ip(self.request)))
        respuesta = super().form_valid(form)
        if not form.cleaned_data.get('recordarme'):
            self.request.session.set_expiry(0)
        return respuesta

    def form_invalid(self, form):
        correo = self.request.POST.get('username')
        errores = form.errors.as_data().get('__all__', [])
        fallo_real = any(getattr(e, 'code', '') in ('invalid_login', 'inactive') for e in errores)
        if correo and fallo_real:
            ip = _ip(self.request)
            intentos = _sumar_intento(_clave_intentos(correo, ip))
            _sumar_intento(_clave_conexion(ip))
            if intentos >= settings.BIOTOUR_MAX_INTENTOS_INGRESO:
                form.errors.clear()
                form.add_error(None, _mensaje_bloqueo())
        return super().form_invalid(form)


class SalirView(LogoutView):
    pass


@login_required
def despues_de_ingresar(request):
    usuario = request.user
    if usuario.es_administradora:
        return redirect('panel:inicio')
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
            version = (
                VersionTerminos.objects.filter(
                    publico_de_terminos=opciones.PublicoDeTerminos.VIAJEROS,
                    fecha_hora_vigencia_terminos__lte=timezone.now(),
                ).order_by('-fecha_hora_vigencia_terminos').first()
            )
            if version:
                AceptacionTerminos.objects.create(usuario=usuario, version_terminos=version)

        login(request, usuario)
        enviado = enviar_verificacion(request, usuario)
        messages.success(
            request,
            f'¡Bienvenido a BioTour, {usuario.viajero.nombre_viajero}! Tu cuenta quedó lista. '
            + ('Te enviamos un correo para confirmar que es tuyo.' if enviado
               else 'No pudimos enviarte el correo para confirmarlo; pídelo de nuevo desde "Mi perfil".'),
        )
        return redirect('portal:inicio')

    return render(request, 'cuentas/registro_viajero.html', {'form': form})


@login_required
def mi_perfil(request):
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
        if not cache.add(f'biotour_reenvio_verificacion_{request.user.pk}', True, 60):
            messages.warning(request, 'Ya te enviamos un correo hace un momento. Espera un minuto antes de pedir otro.')
        elif enviar_verificacion(request, request.user):
            messages.success(request, f'Te enviamos un correo a {request.user.correo_usuario}. Abre el enlace que trae.')
        else:
            messages.error(request, 'No pudimos enviar el correo ahora. Inténtalo de nuevo en unos minutos.')
    return redirect('cuentas:mi_perfil')


def verificar_correo(request, uidb64, token):
    try:
        usuario = Usuario.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (Usuario.DoesNotExist, ValueError, TypeError, OverflowError):
        usuario = None
    if usuario is not None and generador_verificacion.check_token(usuario, token):
        usuario.correo_verificado = True
        usuario.fecha_hora_verificacion_correo = timezone.now()
        usuario.save(update_fields=['correo_verificado', 'fecha_hora_verificacion_correo'])
        messages.success(request, '¡Listo! Tu correo quedó confirmado.')
    elif usuario is not None and request.user.is_authenticated and request.user.pk == usuario.pk and usuario.correo_verificado:
        messages.success(request, 'Tu correo ya estaba confirmado.')
    else:
        messages.error(request, 'El enlace no sirve o ya venció. Ingresa a "Mi perfil" y pide uno nuevo.')
    return redirect('cuentas:mi_perfil' if request.user.is_authenticated else 'cuentas:ingresar')


@login_required
def mis_avisos(request):
    avisos = list(request.user.avisos.select_related('reserva', 'lugar')[:100])
    no_leidos = [a.pk for a in avisos if not a.aviso_leido]
    if no_leidos:
        Aviso.objects.filter(pk__in=no_leidos).update(aviso_leido=True)
    return render(request, 'cuentas/mis_avisos.html', {'avisos': avisos, 'no_leidos': set(no_leidos)})


@login_required
def cerrar_cuenta(request):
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
