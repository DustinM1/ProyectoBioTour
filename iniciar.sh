#!/usr/bin/env bash
# ==================================================================
#  BioTour - iniciar en Mac o Linux (sin MySQL, sin GitHub)
#  En la terminal, dentro de esta carpeta:  bash iniciar.sh
#  Para detener la página: Ctrl + C
# ==================================================================
set -e
cd "$(dirname "$0")"
echo; echo " === BioTour ==="; echo
PYTHON=$(command -v python3 || command -v python || true)
if [ -z "$PYTHON" ]; then
  echo " No encuentro Python. Instalen Python 3.12 o 3.13 desde python.org"; exit 1
fi
if [ ! -x ".venv/bin/python" ]; then
  echo " [1/5] Creando el entorno virtual..."; "$PYTHON" -m venv .venv
fi
PY=.venv/bin/python
if [ "${BIOTOUR_SIN_INSTALAR:-0}" != "1" ]; then
  echo " [2/5] Instalando lo necesario (solo la primera vez tarda)..."
  $PY -m pip install --disable-pip-version-check -q -r requirements-local.txt
fi
if [ ! -f ".env" ]; then
  echo " [3/5] Creando el archivo .env para usar SQLite..."
  $PY -c "import secrets;open('.env','w',encoding='utf-8').write('DJANGO_SECRET_KEY='+secrets.token_urlsafe(50)+'\nDJANGO_DEBUG=True\nDB_MOTOR=sqlite\nMP_MODE=demo\n')"
else
  echo " [3/5] Ya existe el archivo .env, lo uso tal cual."
fi
NUEVA=0; [ -f db_pruebas.sqlite3 ] || NUEVA=1
echo " [4/5] Preparando la base de datos..."
$PY manage.py migrate -v 0
if [ "$NUEVA" = "1" ]; then
  echo "       Cargando los datos de ejemplo..."
  $PY manage.py cargar_datos_ejemplo; $PY manage.py cargar_demo
fi
echo " [5/5] BioTour queda en http://127.0.0.1:8000/"
echo
echo " Cuentas para probar:"
echo "   Administradora: administradora@ejemplo.cl   clave Ejemplo.2026"
echo "   Viajera:        camila@correo.cl            clave BioTour.Demo2026"
echo "   Emprendedora:   pilar@nativo.cl             clave BioTour.Demo2026"
echo
( sleep 2; (command -v open >/dev/null && open http://127.0.0.1:8000/) || (command -v xdg-open >/dev/null && xdg-open http://127.0.0.1:8000/) || true ) &
exec $PY manage.py runserver
