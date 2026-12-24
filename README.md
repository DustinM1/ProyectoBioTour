# BioTour

Portal turístico de la Provincia del Biobío, con el panel de la administradora y las reservas de viajeros y emprendedores.
Proyecto Django 5.2 (Python 3.12 o 3.13).

## Instalar y abrir (sin MySQL)

1. Instalar Python 3.12 o 3.13 desde python.org, marcando "Add python.exe to PATH".
2. Doble clic en `iniciar.bat` (en Mac o Linux, `bash iniciar.sh`).
   Crea el entorno, instala lo necesario, prepara una base SQLite con datos de ejemplo y abre http://127.0.0.1:8000/.
3. Opcional, más datos de prueba (80 viajeros, 30 pymes, cerca de 250 reservas): doble clic en `cargar_muchos_datos.bat`.

Cuentas de ejemplo (datos inventados):

| Rol | Correo | Contraseña |
|---|---|---|
| Administradora | administradora@ejemplo.cl | Ejemplo.2026 |
| Viajera | camila@correo.cl | BioTour.Demo2026 |
| Emprendedora | pilar@nativo.cl | BioTour.Demo2026 |

## Usar MySQL (XAMPP)

1. Encender MySQL en XAMPP y crear la base `biotour` (utf8mb4).
2. Copiar `.env.ejemplo` como `.env` y completar `DB_NOMBRE`, `DB_USUARIO` y `DB_CONTRASENA`. No poner `DB_MOTOR=sqlite`.
3. `pip install -r requirements.txt`, luego `python manage.py migrate`, `python manage.py cargar_datos_ejemplo` y `python manage.py cargar_demo`.
4. `python manage.py runserver`.

## Comandos útiles

| Comando | Para qué |
|---|---|
| `python manage.py test` | Corre todas las pruebas automáticas |
| `python manage.py respaldar` | Respalda datos y archivos en `respaldos/` (borra los de más de 30 días) |
| `python manage.py actualizar_programados` | Tareas programadas (cada 5 minutos en un servidor) |
| `python manage.py conciliar_pagos` | Revisa pagos de Mercado Pago pendientes |
| `python manage.py recordar_plazos` y `recordar_evaluaciones` | Recordatorios diarios por correo |

El archivo `.env` nunca se sube a GitHub. `MP_MODE=demo` simula Mercado Pago sin credenciales.
