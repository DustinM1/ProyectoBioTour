"""Plan de mantención: el respaldo se puede restaurar."""
import io
import tempfile
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase

from cuentas.models import Emprendedor, Usuario
from fichas.models import LugarTuristico


class PruebaRespaldo(TestCase):
    def test_respaldar_y_restaurar(self):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        antes = (Usuario.objects.count(), LugarTuristico.objects.count(), Emprendedor.objects.count())
        with tempfile.TemporaryDirectory() as carpeta:
            call_command('respaldar', carpeta=carpeta, stdout=io.StringIO())
            archivo = next(Path(carpeta).glob('biotour_*.json'))
            call_command('flush', interactive=False, verbosity=0, reset_sequences=False)
            self.assertEqual(Usuario.objects.count(), 0)
            call_command('loaddata', str(archivo), verbosity=0)
        self.assertEqual((Usuario.objects.count(), LugarTuristico.objects.count(), Emprendedor.objects.count()), antes)
