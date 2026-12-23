import mimetypes
import os
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.http import FileResponse, Http404
from django.utils.functional import LazyObject


def carpeta_privada():
    return Path(os.environ.get('BIOTOUR_ARCHIVOS_PRIVADOS') or getattr(settings, 'BIOTOUR_ARCHIVOS_PRIVADOS', '')
                or Path(settings.BASE_DIR) / 'privado')


class AlmacenPrivado(FileSystemStorage):

    def __init__(self, **kwargs):
        super().__init__(location=str(carpeta_privada()), base_url=None, **kwargs)

    def url(self, name):
        from django.urls import reverse
        return reverse('archivo_privado', args=[name])


class _AlmacenPerezoso(LazyObject):
    def _setup(self):
        self._wrapped = AlmacenPrivado()


_almacen = _AlmacenPerezoso()


def almacen_privado():
    return _almacen


MARCAS_HEIC = {b'heic', b'heix', b'heim', b'heis', b'hevc', b'hevx', b'mif1', b'msf1'}


def tipo_real(inicio):
    if inicio.startswith(b'%PDF'):
        return 'pdf'
    if inicio.startswith(b'\xff\xd8\xff'):
        return 'jpg'
    if inicio.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'png'
    if inicio[:4] == b'RIFF' and inicio[8:12] == b'WEBP':
        return 'webp'
    if inicio[4:8] == b'ftyp' and inicio[8:12] in MARCAS_HEIC:
        return 'heic'
    return None


EXTENSIONES = {'pdf': ('.pdf',), 'jpg': ('.jpg', '.jpeg'), 'png': ('.png',), 'webp': ('.webp',), 'heic': ('.heic', '.heif')}


def revisar_archivo(archivo, tipos=('pdf', 'jpg', 'png', 'webp', 'heic'), tamano_maximo_mb=8,
                    mensaje='El archivo tiene que ser una foto (JPG o PNG) o un PDF.'):
    if archivo is None:
        return archivo
    nombre = (archivo.name or '').lower()
    if not nombre.endswith(tuple(e for t in tipos for e in EXTENSIONES[t])):
        raise ValidationError(mensaje)
    if archivo.size > tamano_maximo_mb * 1024 * 1024:
        raise ValidationError(f'El archivo pesa más de {tamano_maximo_mb} MB. Súbelo con menos resolución o como PDF.')
    inicio = archivo.read(16)
    archivo.seek(0)
    tipo = tipo_real(inicio)
    if tipo not in tipos:
        raise ValidationError('Ese archivo no parece una foto ni un PDF de verdad. Sube el documento original.')
    if not nombre.endswith(EXTENSIONES[tipo]):
        raise ValidationError('El nombre del archivo no coincide con lo que contiene (por ejemplo, una foto con nombre .pdf). '
                              'Sube el archivo tal como lo descargaste.')
    if tipo in ('jpg', 'png', 'webp'):
        from PIL import Image
        try:
            with Image.open(archivo) as imagen:
                imagen.verify()
        except Exception:
            raise ValidationError('La foto está dañada o incompleta. Sácala de nuevo o súbela como PDF.')
        finally:
            archivo.seek(0)
    return archivo


TIPOS_MIME = {'pdf': 'application/pdf', 'jpg': 'image/jpeg', 'png': 'image/png', 'webp': 'image/webp', 'heic': 'image/heic'}


def servir(campo_archivo, nombre_descarga=None):
    if not campo_archivo:
        raise Http404
    try:
        archivo = campo_archivo.open('rb')
    except (FileNotFoundError, OSError):
        raise Http404
    inicio = archivo.read(16)
    archivo.seek(0)
    tipo = tipo_real(inicio)
    nombre = nombre_descarga or os.path.basename(campo_archivo.name)
    if not os.path.splitext(nombre)[1]:
        nombre += EXTENSIONES[tipo][0] if tipo else os.path.splitext(campo_archivo.name)[1]
    if tipo:
        respuesta = FileResponse(archivo, content_type=TIPOS_MIME[tipo], filename=nombre)
    else:
        respuesta = FileResponse(archivo, as_attachment=True, filename=nombre,
                                 content_type=mimetypes.guess_type(nombre)[0] or 'application/octet-stream')
    if tipo != 'pdf':
        respuesta['Content-Security-Policy'] = "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"
    respuesta['X-Content-Type-Options'] = 'nosniff'
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta


def mover_a_privado(app, modelo, *campos):
    def mover(apps, schema_editor):
        import shutil
        Modelo = apps.get_model(app, modelo)
        origen_raiz, destino_raiz = Path(settings.MEDIA_ROOT), carpeta_privada()
        for campo in campos:
            for nombre in Modelo.objects.exclude(**{campo: ''}).exclude(**{f'{campo}__isnull': True}).values_list(campo, flat=True):
                origen, destino = origen_raiz / nombre, destino_raiz / nombre
                if origen.is_file() and not destino.exists():
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(origen), str(destino))
    return mover


def _puede_ver(usuario, nombre):
    from django.db.models import Q
    from gestion.models import ArchivoSolicitudReincorporacion
    from postulaciones.models import DocumentoDelEmprendedor
    from reservas.models import ComprobanteTransferencia, Reserva

    def de_la_reserva(reserva):
        return (usuario.es_viajero and reserva.viajero.usuario_id == usuario.pk) or \
            (usuario.es_emprendedor and reserva.lugar.emprendedor.usuario_id == usuario.pk)

    comprobante = ComprobanteTransferencia.objects.select_related(
        'reserva__viajero', 'reserva__lugar__emprendedor').filter(archivo_comprobante=nombre).first()
    if comprobante:
        return comprobante.archivo_comprobante if de_la_reserva(comprobante.reserva) else None
    reserva = Reserva.objects.select_related('viajero', 'lugar__emprendedor').filter(
        Q(archivo_comprobante_transferencia=nombre) | Q(archivo_comprobante_devolucion=nombre)).first()
    if reserva:
        campo = reserva.archivo_comprobante_devolucion if reserva.archivo_comprobante_devolucion.name == nombre \
            else reserva.archivo_comprobante_transferencia
        return campo if de_la_reserva(reserva) else None
    adjunto = ArchivoSolicitudReincorporacion.objects.select_related(
        'solicitud_reincorporacion__sancion__lugar__emprendedor').filter(archivo_adjunto=nombre).first()
    if adjunto:
        dueno = adjunto.solicitud_reincorporacion.sancion.lugar.emprendedor.usuario_id
        return adjunto.archivo_adjunto if (usuario.es_administradora or usuario.pk == dueno) else None
    documento = DocumentoDelEmprendedor.objects.filter(archivo_documento=nombre).first()
    if documento:
        return documento.archivo_documento if usuario.es_administradora else None
    return None


def ver_archivo_privado(request, nombre):
    from django.contrib.auth.views import redirect_to_login
    if not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    campo = _puede_ver(request.user, nombre)
    if campo is None:
        raise Http404
    return servir(campo)
