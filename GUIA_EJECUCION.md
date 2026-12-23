# Guía para ejecutar BioTour en Windows

> Para solo verla funcionar en cualquier computador, sin MySQL ni GitHub, basta `COMO_EJECUTAR.md` (doble clic en `iniciar.bat`). Esta guía es para trabajar con MySQL, como en el proyecto real.

Esta guía es para **ejecutar y probar** el proyecto de referencia. Las explicaciones de cada parte vienen después, en las lecciones.

Los comandos se escriben en la **terminal de VS Code** (menú Terminal → Nueva terminal). Es PowerShell.

Si algún paso da un error, copien el mensaje completo y mándenmelo.

---

## Parte 1. Instalar (cada uno en su computador)

### 1.1 Python
Ya lo tienen. Revisen la versión:
```
python --version
```
Debe decir **3.12** o **3.13**. Si dice otra cosa o da error, instalen Python 3.13 desde python.org y, en la primera pantalla del instalador, marquen **"Add python.exe to PATH"**.

### 1.2 Git
1. Descarguen **Git for Windows** desde git-scm.com e instálenlo con las opciones que vienen marcadas.
2. Cierren y abran VS Code, y revisen:
```
git --version
```
3. Configuren su nombre y correo (el mismo correo de su cuenta de GitHub):
```
git config --global user.name "Su Nombre"
git config --global user.email "su_correo@ejemplo.com"
```

### 1.3 MySQL
1. Descarguen **MySQL Community Server 8.4 LTS** para Windows (instalador MSI) desde dev.mysql.com/downloads/mysql.
2. Al configurarlo, elijan una contraseña para el usuario `root` y **anótenla**.
3. Descarguen e instalen **MySQL Workbench** desde dev.mysql.com/downloads/workbench.

### 1.4 Cuenta de GitHub
Cada uno crea su cuenta en github.com, si no la tiene, y le pasa su nombre de usuario a Victor.

---

## Parte 2. Crear la base de datos (cada uno)

1. Abran MySQL Workbench y entren a la conexión local con `root`.
2. Abran una pestaña de consultas (ícono SQL+), peguen esto, **cambien la contraseña** y ejecútenlo con el rayo:

```sql
CREATE DATABASE biotour CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'biotour_app'@'localhost' IDENTIFIED BY 'escriban-una-contrasena';
GRANT ALL PRIVILEGES ON biotour.* TO 'biotour_app'@'localhost';
GRANT ALL PRIVILEGES ON test_biotour.* TO 'biotour_app'@'localhost';
FLUSH PRIVILEGES;
```

`test_biotour` es la base que Django crea y borra sola cada vez que corren las pruebas.

---

### Si ya habían creado las tablas con la versión anterior (antes de la unión)

Las migraciones se generaron de nuevo al unir los proyectos, así que la base hay que crearla vacía otra vez.
En MySQL Workbench, conectados como `root`, ejecuten (se borran solo los datos de ejemplo):
```sql
DROP DATABASE biotour;
CREATE DATABASE biotour CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
El usuario `biotour_app` y sus permisos se mantienen. Después sigan desde el paso 4.4.

## Parte 3. Subir el proyecto a GitHub (solo Victor)

1. En github.com, botón **New** (nuevo repositorio):
   - Nombre: `biotour`
   - Marcar **Private**
   - **No** marquen "Add a README", ni .gitignore, ni licencia (el proyecto ya los trae)
   - **Create repository**
2. En el repositorio: **Settings → Collaborators → Add people**, y agreguen a Fernando y Benjamín con su usuario de GitHub.
3. Descompriman `biotour_referencia.zip`. Abran la carpeta `biotour` en VS Code (Archivo → Abrir carpeta).
4. En la terminal (cambien `SU_USUARIO` por su usuario de GitHub):
```
git remote add origin https://github.com/SU_USUARIO/biotour.git
git push -u origin main
```
La primera vez se abre el navegador para iniciar sesión en GitHub. Acepten.

5. Recarguen la página del repositorio: deben ver los archivos, y en "commits" una lección por commit.

Después cada uno sigue con la Parte 4.

---

## Parte 4. Ejecutar el proyecto

### 4.1 Obtener el proyecto
- **Victor:** ya lo tiene abierto.
- **Fernando y Benjamín:** acepten la invitación que les llegó por correo, y después:
```
git clone https://github.com/SU_USUARIO_DE_VICTOR/biotour.git
cd biotour
code .
```
(`code .` abre la carpeta en VS Code. Sigan en la terminal de esa ventana.)

### 4.2 Entorno virtual e instalación
El entorno virtual es una carpeta `.venv` con las librerías solo de este proyecto.
```
python -m venv .venv
.venv\Scripts\Activate.ps1
```
Si sale un error rojo que dice que la ejecución de scripts está deshabilitada:
```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```
Respondan `S` (o `Y`) y vuelvan a correr `.venv\Scripts\Activate.ps1`.

Cuando está activo, la línea de la terminal empieza con `(.venv)`. **Cada vez que abran una terminal nueva** tienen que activarlo de nuevo.

Instalen las librerías:
```
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4.3 Archivo .env
```
copy .env.ejemplo .env
```
Abran `.env` en VS Code y completen:
- `DB_CONTRASENA`: la contraseña que pusieron a `biotour_app` en la Parte 2.
- `DJANGO_SECRET_KEY`: generen una con este comando y peguen el resultado:
```
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Revisen que todo esté bien conectado:
```
python manage.py check --database default
```
Debe decir: `System check identified no issues (0 silenced).`

### 4.4 Migraciones (crear las tablas)

Los archivos de migración ya vienen en el proyecto. Cada uno solo corre:
```
python manage.py migrate
```

### 4.5 Pruebas automáticas
```
python manage.py test
```
Debe terminar con:
```
Ran 207 tests in ...s

OK
```

### 4.6 Datos de ejemplo y servidor
```
python manage.py cargar_datos_ejemplo
python manage.py cargar_demo
python manage.py runserver
```
Abran **http://127.0.0.1:8000/** en el navegador. Para detener el servidor: `Ctrl + C` en la terminal.

---

## Parte 5. Qué revisar en el navegador

Las cuentas que terminan en `@ejemplo.cl` (de `cargar_datos_ejemplo`) usan la contraseña `Ejemplo.2026`.
Las de `cargar_demo` (equipo B: `admin@biotour.cl`, `pilar@nativo.cl`, `claudia@huicalafquen.cl`, `rosa@quesos.cl`, `camila@correo.cl`, `diego@correo.cl`) usan `BioTour.Demo2026`.

El sitio usa el diseño del equipo (los archivos `biotour_claro.html`, `biotour_oscuro.html` y `panel_administradora.html`), descrito en `docs/DESIGN.md`. El portal parte en tema claro. La cabecera es una sola línea verde: logo, menú y, a la derecha, "Letra más grande", "Modo oscuro" y la cuenta (con sesión, un botón con el nombre que abre Mis reservas, Mis avisos, Mi perfil y Cerrar sesión). El panel de la administradora tiene su barra lateral clara y su propio botón "Modo oscuro" abajo a la izquierda.

| # | Hagan esto | Debe pasar |
|---|---|---|
| 1 | Abrir el inicio | Portada "Descubre el Biobío" con el buscador, "¿Qué te gustaría hacer?" con las 6 categorías, "Destacados de la semana" con los lugares de `cargar_demo` y "Explora por comuna" |
| 2 | "Ingresar" con `viajero@ejemplo.cl` | Lo lleva a "Mis reservas". Arriba aparecen "Mis reservas" y "Salir (su nombre)", y no aparece "Panel" |
| 3 | Escribir en la barra `127.0.0.1:8000/panel/` | Error 403 (prohibido) |
| 4 | Botón "Salir" | Vuelve al inicio sin sesión |
| 5 | Ir a `127.0.0.1:8000/panel/` sin sesión | Lo manda a "Ingresar" |
| 6 | "Ingresar" con `administradora@ejemplo.cl` | Lo lleva al Panel. En la barra lateral no hay enlace a Django: todo se hace en el panel |
| 7 | Entrar al Panel | "Resumen general" con "Para hacer hoy" y "Postulaciones por estado": Recibida 1, Visita agendada 1, Aprobada 1 y el resto en 0 (más las aprobadas de `cargar_demo`) |
| 8 | (Solo para el equipo, no para Catalina) Escribir en la barra `127.0.0.1:8000/admin/` | Aparecen también las apps del equipo B: Fichas, Gestión y Reservas (Reservas solo con `DJANGO_DEBUG=True`, regla 34) |
| 9 | (Equipo, en `/admin/`) Emprendedores → "Domos de Ejemplo" → cambiar el plan a "Plan 2" → Guardar | Error: una pyme no formalizada solo puede elegir el plan de publicidad |
| 10 | (Equipo, en `/admin/`) Emprendedores → "Kayak de Ejemplo" → cambiar el RUT a `22222222-3` → Guardar | Error: el RUT no es válido |
| 11 | En MySQL Workbench, refrescar `biotour` | Aparecen las tablas `usuarios`, `viajeros`, `emprendedores`, `comunas`, `lugares_turisticos`, `reservas`, etc. |

Si todo esto funciona, el bloque base está listo.

### Bloque 2: postulaciones

| # | Hagan esto | Debe pasar |
|---|---|---|
| 12 | Sin sesión, "Postula tu pyme" | Primero aparecen los tres planes (Presencia Digital, Impulso BioTour, BioTour a tu Medida), y después el formulario por partes |
| 13 | Llenar sin marcar "Mi pyme está formalizada" y sin marcar el aviso | Error: hay que aceptar el aviso |
| 14 | Marcar el aviso y los términos, elegir Plan 2, y enviar | Página "Postulación enviada" (una pyme no formalizada puede elegir cualquier plan) |
| 15 | Postular otra vez, ahora marcando "formalizada", como Empresa, sin representante legal | Error: indica el representante legal |
| 16 | Completar todo (RUT válido, por ejemplo `11.111.111-1`), adjuntar un PDF y enviar | Página "Postulación enviada" |
| 17 | Como administradora: Panel → Postulaciones → abrir la empresa → "Pasar a visita por agendar" → agendar una visita para mañana → "Marcar visita realizada" | Cada paso muestra un mensaje y cambia el estado |
| 18 | Abrir el documento adjunto | Se abre el PDF |
| 19 | "Aprobar y crear la cuenta" | Mensaje de aprobada. En la terminal del servidor aparece el correo con el enlace para crear la contraseña y los 7 días de prueba |
| 20 | Copiar ese enlace en el navegador (en otra ventana sin sesión) y crear la contraseña | "Contraseña creada". Ya puede iniciar sesión con ese correo |
| 21 | Abrir "Kayak de Ejemplo" → Revisión del SII → Aprobada con un detalle | "Cumple los requisitos para reservar: No", porque faltan los permisos |
| 22 | En "Datos comerciales", poner Permisos = Validado y guardar | Sigue en "Puede recibir reservas hoy: No", porque aún no está aprobada (sin plan ni prueba) |
| 23 | Abrir "Domos de Ejemplo" | No aparece la revisión del SII (no está formalizada) y se ve cuándo aceptó el aviso |
| 24 | En "Domos de Ejemplo", Rechazar sin motivo | El navegador no deja enviar: el motivo es obligatorio |
| 25 | Rechazar con motivo | Queda Rechazada y en la terminal se ve el correo con el motivo |
| 26 | Panel → Cuentas y control → Historial | Todas las acciones de hoy, con quién, qué y motivo |
| 27 | Escribir en la barra la dirección de aprobar, por ejemplo `127.0.0.1:8000/panel/postulaciones/1/aprobar/` | Página en blanco (error 405): aprobar solo funciona con el botón |

### Bloque 5: lo que viene del equipo B (unión)

| # | Hagan esto | Debe pasar |
|---|---|---|
| 59 | Sin sesión, "Buscar lugares" y escribir "cabaña" | Aparecen solo los lugares con esa palabra |
| 60 | Abrir "Complejo Turístico Nativo" | Ficha con fotos, cabañas, actividades, adicionales, política de cancelación y evaluaciones |
| 61 | "Ingresar" → "Crear cuenta de viajero" y registrarse | Queda con sesión y llega a "Mis reservas" |
| 62 | Como `camila@correo.cl`, en la ficha, reservar una cabaña | Abre el paso 1 de 3 de la reserva (ver Bloque 6) |
| 63 | Como `pilar@nativo.cl` | "Mi emprendimiento" y "Mi plan". Plan de hoy: Presencia Digital (prueba gratis) |
| 64 | Botón "Letra más grande" | Todo el texto crece y queda así al cambiar de página |
| 65 | Como administradora: Panel → Pymes → Lugares → abrir un lugar | No aparecen los datos de la cuenta bancaria ni las reservas (regla 34) |
| 66 | Arriba, "Modo oscuro" | Todo el sitio pasa a fondo oscuro. Al cambiar de página se mantiene, también en el panel. "Modo claro" lo devuelve |
| 67 | Achicar la ventana del navegador al ancho de un celular | Arriba aparece el botón de menú (tres rayas) y abajo la barra Inicio, Explorar y Perfil. Nada se sale de la pantalla. En el panel, el botón de menú abre la barra lateral |
| 68 | En Postula tu pyme, marcar y desmarcar "Mi pyme está formalizada" | Con la casilla marcada aparecen los datos para el SII; sin marcar, el aviso de pyme no formalizada |

### Bloque 6: lo que faltaba del equipo B (20 dic)

Las contraseñas: `@ejemplo.cl` usan `Ejemplo.2026` y las de `cargar_demo` usan `BioTour.Demo2026`.

| # | Hagan esto | Debe pasar |
|---|---|---|
| 69 | Sin sesión, arriba "Ofertas" | Página de ofertas. Si no hay anuncios ni campañas, dice "Por ahora no hay ofertas" |
| 70 | "Iniciar sesión" → "¿Olvidaste tu contraseña?" con `camila@correo.cl` | "Revisa tu correo". En la terminal del servidor aparece el correo con el enlace |
| 71 | Como `camila@correo.cl`, arriba el botón "Camila" → "Mi perfil" | Sus datos, el correo, "Cambiar mi contraseña" y "Cerrar mi cuenta" |
| 72 | En "Mi perfil", cambiar el teléfono y guardar | "Tus datos quedaron guardados" |
| 73 | Abrir "Complejo Turístico Nativo" → "Guardar en favoritos" | El botón dice "En mis favoritos" y el lugar aparece en "Mis favoritos" |
| 74 | En la ficha, elegir "Cabaña Los Robles" → "Reservar" → fechas en un mes más, 2 adultos | Paso 2: adicionales con su precio para esa reserva |
| 75 | Marcar "Desayuno campestre" → Paso 3 | Total = cabaña por las noches + desayuno, calculado por la página |
| 76 | Marcar la casilla de la política → "Confirmar mi reserva" | Página de la reserva con los datos de la cuenta y "Subir el comprobante" |
| 77 | Volver a reservar las mismas fechas | "Esas fechas no están disponibles" |
| 78 | En la reserva, subir un PDF o una foto cualquiera | Estado "Pendiente de confirmación". El voucher dice "Pago recibido, pendiente de confirmación de la pyme" |
| 79 | Cerrar sesión, entrar como `pilar@nativo.cl` | En "Mi emprendimiento", "Para hacer hoy" muestra la reserva. Arriba, el botón "Pilar" tiene un número de avisos |
| 80 | "Revisar y aceptar" → "Aceptar la reserva" | Estado "Aceptada". La viajera recibe un aviso |
| 81 | Como `camila@correo.cl`, abrir la reserva → "Imprimir" | Se imprime solo el voucher, con "Este voucher no es un documento tributario" |
| 82 | "Cancelar mi reserva" | Dice cuánto le devuelven según la política. Al confirmar queda "Cancelada" |
| 83 | Como `pilar@nativo.cl`, abrir esa reserva | "Devuelve $... al viajero" con el botón para subir el comprobante de la devolución |
| 84 | "Mi emprendimiento" → "Crear un lugar nuevo" | Paso 1 de 5. Al guardar queda en Borrador y pasa al paso 2 |
| 85 | Pasos 2 a 5: agregar una cabaña, una actividad y un servicio incluido | Cada uno aparece en su lista con "Editar" y "Pausar" (pausar no borra) |
| 86 | Paso 5 → "Publicar mi lugar" sin fotos | El botón está desactivado y dice que falta subir una foto |
| 87 | "Fotos" → subir una foto → Paso 5 → "Publicar mi lugar" | "¡Tu lugar está publicado!" y aparece en el portal |
| 88 | "Cerrar fechas" → elegir una cabaña y un día | Ese día aparece "Cerrado" en "Calendario", y no se puede reservar |
| 89 | Como `administradora@ejemplo.cl`: Panel → Contenido del portal → Evaluaciones | Lista de evaluaciones por revisar con "Publicar" y "No publicar" (pide motivo) |
| 90 | Correr `python manage.py actualizar_programados` | Además de las cuentas, dice cuántas reservas se cancelaron por no subir el comprobante a tiempo |

Los plazos: el de 24 horas para subir el comprobante (y la tasa de IVA) los cambia la administradora en Panel › Pymes › Reservas y publicidad; los 30 días para evaluar vienen de los términos para viajeros (punto 23.1) y están en el `.env` (`BIOTOUR_DIAS_PARA_EVALUAR`).

### Bloque 7: Catalina hace todo en su panel (20 dic)

Como `administradora@ejemplo.cl`. Ya no necesita entrar a Django.

| # | Hagan esto | Debe pasar |
|---|---|---|
| 91 | Sin sesión, "Postula tu pyme" → "¿Qué ofreces?" | Cuatro grupos cerrados. Al abrir uno y marcar una casilla, el grupo dice "1 marcada". Ya no aparece SERNATUR |
| 92 | Panel → Pymes → Planes y precios → editar Presencia Digital y cambiar el precio | En Postula tu pyme se ve el precio nuevo |
| 93 | Panel → Contenido del portal → Cupones → Agregar `VERANO27`, 10 %, todas las cabañas | Como `camila@correo.cl`, en el paso 3 de una reserva, "Aplicar" el cupón descuenta el 10 % |
| 94 | Panel → Campañas de descuento → editar una (o agregar) y marcar "Complejo Turístico Nativo" | En la página "Ofertas" aparece la campaña con ese lugar (si está vigente) |
| 95 | Panel → Pymes → Lugares → abrir un lugar → "Marcar como verificado" | La ficha dice "Verificado en persona por BioTour" |
| 96 | En ese lugar, "Sancionar" con motivo | Deja de aparecer en el portal. La pyme ve un aviso |
| 97 | Como la pyme, Mi emprendimiento → paso 5 | Dice que el lugar está sancionado y ofrece "Pedir volver a publicar" (antes de 30 días solo si marca que fue un error) |
| 98 | Como administradora, en el lugar, "Aprobar y volver a publicar" | El lugar vuelve al portal, con seguimiento por 90 días |
| 99 | Panel → Listas de la página → Categorías → desactivar una | Desaparece de "¿Qué te gustaría hacer?" en la portada |
| 100 | Listas de la página → Políticas de cancelación → abrir "Flexible" | Dice que ya se usó en reservas y solo deja activarla o desactivarla |
| 101 | "Crear una política" con 3 tramos | Aparece en la lista y la pueden elegir las pymes en su paso 5 |
| 102 | Pymes → Videos del mes | Explica para qué sirve. Cada pyme que le falta su video tiene "Registrar video" con 3 campos |

### Bloque 8: regla 6, cupones, datos de BioTour y muchos datos (21 dic)

| # | Hagan esto | Debe pasar |
|---|---|---|
| 103 | Como administradora, Datos de BioTour → escribir teléfono, WhatsApp, correo e Instagram → Guardar | Abajo, en el portal, aparecen en "Contacto" y en "Síguenos". Al apretarlos llevan al teléfono, WhatsApp, correo o red |
| 104 | Dejar Instagram vacío y guardar | Desaparece del pie. Nunca se muestra un dato inventado |
| 105 | Con la campaña de la fila 94 vigente, agregar un cupón para todas las cabañas | Se guarda, y aparece el aviso "se topa en las mismas fechas con la campaña..." |
| 106 | Correr `cargar_muchos_datos.bat` (o `python manage.py cargar_muchos_datos`) | Dice cuántos viajeros, pymes, reservas y evaluaciones cargó, y que 1 pyme se suspendió sola por calificación |
| 107 | Como administradora, Resumen general | Una pyme "está cerca del mínimo", con su promedio |
| 108 | Panel → Lugares, filtrar "Suspendido por calificación" | Aparece la pyme bajo 3,0, con la sanción "Suspensión automática (regla 6)" |

### Revisar los datos

Después de probar, corran `python manage.py revisar_datos`. Debe decir "Sin problemas". Si encuentra algo, dice qué reserva, lugar o evaluación rompe qué regla.

## Errores comunes

| Error | Qué hacer |
|---|---|
| `KeyError: 'DJANGO_SECRET_KEY'` | Falta el archivo `.env` o está mal escrito. Revisen el paso 4.3 |
| `Access denied for user 'biotour_app'` | La contraseña del `.env` no coincide con la de la Parte 2 |
| `Unknown database 'biotour'` | Falta el `CREATE DATABASE` de la Parte 2 |
| `Can't connect to MySQL server` | MySQL no está encendido. Busquen "Servicios" en Windows y enciendan "MySQL84" |
| `No module named 'django'` | El entorno virtual no está activo. Corran `.venv\Scripts\Activate.ps1` |
| `pip install mysqlclient` falla | Mándenme el error completo |
| `Table 'biotour.usuarios' doesn't exist` | Falta correr `python manage.py migrate` |

### Bloque 3: contenido, términos y cuentas

Necesitan dos imágenes cualquiera (JPG o PNG) y un PDF cualquiera para probar.

| # | Hagan esto | Debe pasar |
|---|---|---|
| 28 | Como administradora: Panel → Contenido del portal → Banner de portada → Agregar, con imagen y título, sin fechas | Aparece en la lista, y en el inicio del portal se ve la imagen |
| 29 | Agregar otro banner con "Desde" mañana | No aparece en el inicio hasta mañana |
| 30 | Editar el primer banner y desmarcar "Activo" | Desaparece del inicio |
| 31 | Campañas de descuento → Agregar, con "Hasta" anterior a "Desde" | Error: el fin no puede ser anterior al inicio |
| 32 | Agregar una campaña de porcentaje con valor 150 | Error: un porcentaje no puede ser mayor que 100 |
| 33 | Crear una campaña válida, y después un anuncio con imagen asociado a ella | El anuncio aparece en el inicio, con el nombre de la campaña |
| 34 | Términos y condiciones → Publicar una versión nueva para Viajeros, que rija desde hoy temprano, con "pedir nueva aceptación" marcado | Aparece en la lista con 0 aceptaciones |
| 35 | Abajo en cualquier página, "Términos para viajeros" | Muestra la versión y el enlace al PDF |
| 36 | Cerrar sesión e iniciar como `viajero@ejemplo.cl` | Aparece el aviso "Hay una versión nueva de los términos y condiciones" |
| 37 | "Revisar y aceptar" → marcar la casilla → Aceptar | El aviso desaparece. En el panel, la versión muestra 1 aceptación |
| 38 | Como administradora: Panel → Cuentas → filtrar por rol Viajero → Ver `viajero@ejemplo.cl` | Detalle de la cuenta, sin suspensiones |
| 39 | Suspensión temporal con motivo y sin fecha "Hasta" | Estado Suspendida, y en la terminal se ve el correo con el motivo |
| 40 | Cerrar sesión e intentar entrar como `viajero@ejemplo.cl` | No deja entrar |
| 41 | Como administradora, reactivar la cuenta con motivo | Estado Activa, y el viajero puede volver a entrar |
| 42 | Elegir "Desvinculación definitiva" con fecha "Hasta" | Error: una desvinculación definitiva no tiene fecha de fin |
| 43 | Correr `python manage.py actualizar_programados` | Dice cuántas cuentas reactivó (las suspensiones cuya fecha "Hasta" ya pasó) |

### Bloque 4: planes y pagos

En el `.env`, dejen `MP_MODE=demo`: el pago es una simulación y no se mueve dinero.

| # | Hagan esto | Debe pasar |
|---|---|---|
| 44 | Iniciar sesión con `emprendedor@ejemplo.cl` | Aparece el enlace "Mi plan" |
| 45 | Mi plan | "Plan de hoy: Presencia Digital (prueba gratis)", la fecha en que termina la prueba y los tres planes |
| 46 | En Presencia Digital, "Elegir este plan" | Página de la cuota: $24.990, vence al terminar la prueba gratis |
| 47 | "Pagar con Mercado Pago" → "Simular pago rechazado" | La cuota sigue pendiente |
| 48 | Pagar de nuevo → "Simular pago aprobado" | "Pago simulado registrado". En Mi plan: pagado hasta un mes después del fin de la prueba, y la cuota en el historial |
| 49 | En Impulso BioTour, "Elegir este plan" | Si la prueba no ha terminado, el cobro proporcional es la diferencia completa. Pagarlo |
| 50 | En Mi plan | "Plan de hoy: Impulso BioTour" y el cambio en "Cambios de plan" |
| 51 | Intentar elegir Presencia Digital | Error: se alcanzó el límite de cambios del ciclo (1) |
| 52 | En BioTour a tu Medida, "Conversemos" | "Solicitud de cotización enviada" |
| 53 | Como administradora: Panel → Pymes → Suscripciones | Cabañas de Ejemplo con su plan, pagado hasta, y "Pidió cotizar" |
| 54 | Panel → Pymes → Videos del mes | Cabañas de Ejemplo aparece: Impulso BioTour incluye 1 video y le faltan |
| 55 | Registrar un video de este mes para Cabañas de Ejemplo | Desaparece de la lista de pendientes |
| 56 | Panel → Pymes → Prueba gratis y pagos | Prueba 7 días, gracia 5 días, aviso 5 días, 1 cambio por ciclo. Se puede cambiar y guardar |
| 57 | Como viajero, escribir `127.0.0.1:8000/mi-plan/` | Error 403: es solo para emprendedores |
| 58 | Correr `python manage.py actualizar_suscripciones` | Dice cuántas mensualidades creó y cuántos avisos envió |

### Bloque 4b: pagar una reserva con Mercado Pago (equipo B)

Con `MP_MODE=demo` y los datos de `cargar_demo`. Pilar (Complejo Turístico Nativo) tiene "Pago con tarjeta autorizado"; Claudia no.

| # | Hagan esto | Debe pasar |
|---|---|---|
| 58a | Como `camila@correo.cl`, reservar 2 noches en la Cabaña Los Robles hasta el paso 3 | "¿Cómo quieres pagar?": Transferencia $140.000 o Mercado Pago $142.800 (incluye 2 % de cargo) |
| 58b | Elegir Mercado Pago y confirmar | La reserva queda "Esperando pago" con el botón "Pagar con Mercado Pago" y sin datos de cuenta bancaria |
| 58c | "Pagar con Mercado Pago" → "Simular pago rechazado" | Vuelve a la reserva: "El último intento de pago no se aprobó" |
| 58d | Pagar de nuevo → "Simular pago aprobado" | Reserva **Aceptada** al tiro, voucher con "Medio de pago: Mercado Pago · pagado el …", correo del voucher en la consola y aviso a Pilar |
| 58e | Cancelar esa reserva (como Pilar o como Camila con política flexible) | La devolución queda registrada sola: "Devolución por Mercado Pago" en la historia |
| 58f | Reservar en Huicalafquén (Claudia) | Solo aparece Transferencia |
| 58g | Panel → Pymes → Reservas y publicidad → cambiar el cargo a 3 % | La próxima reserva con Mercado Pago suma 3 % |

Para el ambiente de prueba de Mercado Pago, ver más abajo y `docs/equipo_b/MERCADO_PAGO_RESERVAS.md`.

### Revisar el diseño con Playwright (opcional)

Con el servidor corriendo y los datos de ejemplo cargados, en otra terminal:
```
pip install playwright
playwright install chromium
python docs/herramientas/revisar_diseno.py
```
Toma capturas de 22 páginas en computador y celular, en tema claro y oscuro, y las deja en la carpeta
`capturas_diseno/`. Al final dice cuántos avisos encontró. Los de "letra de 14px" o "zona para tocar" vienen de los tamaños del diseño del equipo y son solo informativos; el que importa es "más ancha que la pantalla", que no debe aparecer.

### Probar con el ambiente de prueba de Mercado Pago (opcional)

Necesitan las credenciales de prueba que entrega el profesor (sección 6 de su guía). **Nunca las suban a GitHub ni las compartan por correo.**

1. En el `.env`: `MP_MODE=test`, `MP_ACCESS_TOKEN=` (el token de prueba) y `MP_TEST_USER_ID=` (el User ID del vendedor de prueba).
2. Reinicien el servidor, inicien sesión como `emprendedor@ejemplo.cl`, elijan un plan y presionen "Pagar con Mercado Pago". Se abre Mercado Pago en otra pestaña.
3. Paguen con la tarjeta de prueba de la guía del profesor, cierren esa pestaña y presionen **"Consultar el pago"**. Volver de Mercado Pago no basta: el pago se confirma consultando la orden.
4. Si cerraron todo antes de consultar, corran `python manage.py conciliar_pagos`.
5. Con el mismo `.env`, las **reservas** de Pilar también se pagan en Mercado Pago de prueba: "Pagar con Mercado Pago",
   pagar con la tarjeta de prueba (titular `APRO`), volver y presionar **"Ya pagué, revisar el pago"**. `conciliar_pagos` también las revisa.

## Probar rápido sin MySQL (opcional)

Para revisar algo rápido sin MySQL, en el `.env` agreguen `DB_MOTOR=sqlite`. El proyecto usa entonces un archivo `db_pruebas.sqlite3`, que no se sube a GitHub. La base oficial sigue siendo MySQL.
