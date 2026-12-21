@echo off
REM ==================================================================
REM  BioTour - iniciar en Windows (sin MySQL, sin GitHub)
REM  Doble clic en este archivo. La primera vez tarda unos minutos.
REM  Para detener la pagina: cierren esta ventana o apreten Ctrl + C.
REM ==================================================================
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  === BioTour ===
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo  No encuentro Python. Instalen Python 3.12 o 3.13 desde python.org
  echo  y en la primera pantalla marquen "Add python.exe to PATH".
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo  [1/5] Creando el entorno virtual...
  python -m venv .venv
)
set PY=.venv\Scripts\python.exe

echo  [2/5] Instalando lo necesario (solo la primera vez tarda)...
%PY% -m pip install --disable-pip-version-check -q -r requirements-local.txt
if errorlevel 1 (
  echo  No se pudo instalar. Revisen que tengan internet y vuelvan a intentar.
  pause
  exit /b 1
)

if not exist ".env" (
  echo  [3/5] Creando el archivo .env para usar SQLite...
  %PY% -c "import secrets;open('.env','w',encoding='utf-8').write('DJANGO_SECRET_KEY='+secrets.token_urlsafe(50)+'\nDJANGO_DEBUG=True\nDB_MOTOR=sqlite\nMP_MODE=demo\n')"
) else (
  echo  [3/5] Ya existe el archivo .env, lo uso tal cual.
)

set NUEVA=0
if not exist "db_pruebas.sqlite3" set NUEVA=1

echo  [4/5] Preparando la base de datos...
%PY% manage.py migrate -v 0
if errorlevel 1 (
  echo  Fallo la base de datos. Copien el mensaje de arriba y envienlo al equipo.
  pause
  exit /b 1
)
if "%NUEVA%"=="1" (
  echo        Cargando los datos de ejemplo...
  %PY% manage.py cargar_datos_ejemplo
  %PY% manage.py cargar_demo
)

echo  [5/5] Abriendo BioTour en http://127.0.0.1:8000/
echo.
echo  Cuentas para probar:
echo    Administradora: administradora@ejemplo.cl   clave Ejemplo.2026
echo    Viajera:        camila@correo.cl            clave BioTour.Demo2026
echo    Emprendedora:   pilar@nativo.cl             clave BioTour.Demo2026
echo.
echo  Para detener la pagina: cierren esta ventana o apreten Ctrl + C.
echo.
start "" http://127.0.0.1:8000/
%PY% manage.py runserver
pause
