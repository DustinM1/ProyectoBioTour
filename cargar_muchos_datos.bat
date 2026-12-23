@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo  Primero hagan doble clic en iniciar.bat, una vez.
  pause
  exit /b 1
)
echo  Cargando muchos datos de prueba... (tarda menos de un minuto)
.venv\Scripts\python.exe manage.py cargar_muchos_datos
echo.
echo  Listo. Ahora abran iniciar.bat para ver la pagina.
pause
