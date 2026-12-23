#!/bin/bash
cd "$(dirname "$0")"
if [ ! -x ".venv/bin/python" ]; then echo "Primero corran ./iniciar.sh una vez."; exit 1; fi
echo "Cargando muchos datos de prueba... (tarda menos de un minuto)"
.venv/bin/python manage.py cargar_muchos_datos
echo "Listo. Ahora corran ./iniciar.sh para ver la página."
