from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm

from .models import Usuario, Viajero


class IngresoForm(AuthenticationForm):
    """Inicio de sesión con correo y contraseña, con textos simples."""
    username = forms.EmailField(label='Tu correo', widget=forms.EmailInput(attrs={'autocomplete': 'email', 'autofocus': True}))
    password = forms.CharField(label='Tu contraseña', strip=False, widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))
    recordarme = forms.BooleanField(label='Mantener mi sesión abierta en este equipo', required=False, initial=True)

    error_messages = {
        'invalid_login': 'El correo o la contraseña no son correctos. Revisa que estén bien escritos e inténtalo de nuevo.',
        'inactive': 'Esta cuenta no está activa. Escríbenos por WhatsApp y te ayudamos.',
    }


class RegistroViajeroForm(forms.Form):
    nombre_viajero = forms.CharField(label='Nombre', max_length=100)
    apellido_paterno_viajero = forms.CharField(label='Apellido paterno', max_length=100)
    apellido_materno_viajero = forms.CharField(label='Apellido materno', max_length=100)
    correo_usuario = forms.EmailField(label='Correo electrónico', max_length=150, help_text='Lo usarás para ingresar.')
    telefono_viajero = forms.CharField(
        label='Teléfono (opcional)', max_length=20, required=False,
        help_text='Para que el lugar pueda coordinar tu llegada. Ej.: +56 9 1234 5678',
        widget=forms.TextInput(attrs={'type': 'tel', 'autocomplete': 'tel'}),
    )
    password1 = forms.CharField(
        label='Crea una contraseña', strip=False, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        help_text='Al menos 8 letras o números. Puedes usar una frase fácil de recordar.',
    )
    password2 = forms.CharField(
        label='Repite la contraseña', strip=False, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
    acepta_terminos = forms.BooleanField(label='Leí y acepto los términos y condiciones para viajeros')

    def clean_correo_usuario(self):
        correo = self.cleaned_data['correo_usuario'].strip().lower()
        if Usuario.objects.filter(correo_usuario=correo).exists():
            raise forms.ValidationError('Ya existe una cuenta con este correo. Si es tuya, usa "Ingresar".')
        return correo

    def clean(self):
        datos = super().clean()
        p1, p2 = datos.get('password1'), datos.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', 'Las dos contraseñas no son iguales. Escríbelas de nuevo.')
        if p1:
            usuario_temporal = Usuario(correo_usuario=datos.get('correo_usuario', ''))
            try:
                password_validation.validate_password(p1, usuario_temporal)
            except forms.ValidationError as error:
                self.add_error('password1', error)
        return datos


class MisDatosViajeroForm(forms.ModelForm):
    """Mis datos del viajero (tarea 3 del Integrante 1). El correo no se cambia aquí."""

    class Meta:
        model = Viajero
        fields = ['nombre_viajero', 'apellido_paterno_viajero', 'apellido_materno_viajero', 'telefono_viajero']
        labels = {
            'nombre_viajero': 'Nombre', 'apellido_paterno_viajero': 'Apellido paterno',
            'apellido_materno_viajero': 'Apellido materno', 'telefono_viajero': 'Teléfono (opcional)',
        }
        help_texts = {'telefono_viajero': 'Para que el lugar pueda coordinar tu llegada. Ej.: +56 9 1234 5678'}
        widgets = {'telefono_viajero': forms.TextInput(attrs={'type': 'tel', 'autocomplete': 'tel'})}


class CerrarCuentaForm(forms.Form):
    confirmo = forms.BooleanField(
        label='Entiendo que no podré volver a ingresar con esta cuenta',
        error_messages={'required': 'Marca la casilla para confirmar que quieres cerrar tu cuenta.'},
    )
    motivo = forms.CharField(label='¿Nos cuentas por qué? (opcional)', required=False, widget=forms.Textarea(attrs={'rows': 3}))


class OlvideContrasenaForm(PasswordResetForm):
    """"Olvidé mi contraseña" con la tabla usuarios (el correo es correo_usuario y la cuenta activa es estado_cuenta)."""
    email = forms.EmailField(label='Tu correo', max_length=150, widget=forms.EmailInput(attrs={'autocomplete': 'email'}))

    def get_users(self, email):
        from catalogos import opciones
        return (
            u for u in Usuario.objects.filter(correo_usuario__iexact=email, estado_cuenta=opciones.EstadoCuenta.ACTIVA)
            if u.has_usable_password()
        )
