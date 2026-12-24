"""
Respaldo de la base de datos y de los archivos subidos (RNF-10).

    python manage.py respaldar

Deja en la carpeta respaldos/ dos archivos con la fecha y la hora:
- biotour_AAAAMMDD_HHMM.json: todos los datos (sirve igual para MySQL o SQLite).
- biotour_AAAAMMDD_HHMM_media.zip: fotos y banners (carpeta media/).
- biotour_AAAAMMDD_HHMM_privado.zip: comprobantes y documentos (carpeta privado/).

Para restaurar en una base vacía (después de "python manage.py migrate"):
    python manage.py loaddata respaldos/biotour_AAAAMMDD_HHMM.json
y descomprimir cada .zip en su carpeta (media/ y privado/).

Los respaldos tienen datos personales: se guardan fuera de GitHub (la carpeta está en .gitignore)
y se borran los de más de 30 días (Ley 21.719, conservar solo lo necesario).
"""
import datetime
import shutil
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from config.archivos_privados import carpeta_privada

EXCLUIR = ['contenttypes', 'auth.permission', 'sessions', 'admin.logentry']
DIAS_QUE_SE_GUARDAN = 30


class Command(BaseCommand):
    help = 'Respalda los datos (JSON) y los archivos subidos (ZIP) en la carpeta respaldos/.'

    def add_arguments(self, parser):
        parser.add_argument('--carpeta', default=str(settings.BASE_DIR / 'respaldos'))

    def handle(self, *args, **opciones):
        carpeta = Path(opciones['carpeta'])
        carpeta.mkdir(parents=True, exist_ok=True)
        marca = datetime.datetime.now().strftime('%Y%m%d_%H%M')
        datos = carpeta / f'biotour_{marca}.json'
        with open(datos, 'w', encoding='utf-8') as salida:
            call_command('dumpdata', exclude=EXCLUIR, indent=1, stdout=salida)
        self.stdout.write(f'Datos: {datos} ({datos.stat().st_size // 1024} KB)')
        privado = carpeta_privada()
        for nombre, origen in (('media', Path(settings.MEDIA_ROOT)), ('privado', privado)):
            if origen.exists():
                archivo = shutil.make_archive(str(carpeta / f'biotour_{marca}_{nombre}'), 'zip', origen)
                self.stdout.write(f'Archivos: {archivo}')
        limite = datetime.datetime.now() - datetime.timedelta(days=DIAS_QUE_SE_GUARDAN)
        for viejo in carpeta.glob('biotour_*'):
            if datetime.datetime.fromtimestamp(viejo.stat().st_mtime) < limite:
                viejo.unlink()
        self.stdout.write(self.style.SUCCESS('Respaldo listo.'))
