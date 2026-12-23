# Cómo hacer funcionar BioTour en cualquier computador

Sin GitHub, sin MySQL y sin escribir comandos. Solo se necesita **Python** e internet la primera vez.

---

## En Windows

**1. Instalar Python (solo una vez)**

- Entren a **python.org**, botón **Downloads**, y descarguen Python 3.13.
- Al abrir el instalador, en la primera pantalla **marquen la casilla "Add python.exe to PATH"**. Es muy importante.
- Aprieten **Install Now** y esperen a que termine.

**2. Descomprimir el proyecto**

- Clic derecho en `biotour_union.zip` → **Extraer todo** → **Extraer**.
- Queda una carpeta `biotour`. Ábranla.

**3. Doble clic en `iniciar.bat`**

- Se abre una ventana negra. La primera vez tarda entre 2 y 5 minutos, porque instala lo necesario y crea la base de datos con lugares, reservas y cuentas de ejemplo.
- Al terminar, se abre solo el navegador en **http://127.0.0.1:8000/**.
- Si Windows muestra "Windows protegió su PC", aprieten **Más información** → **Ejecutar de todas formas**.

**4. Para cerrarla**, cierren la ventana negra. **Para volver a abrirla**, doble clic otra vez en `iniciar.bat` (las siguientes veces parte en segundos y conserva todo lo que hicieron).

---

## En Mac o Linux

1. Instalen Python 3.13 desde **python.org** (en Linux suele venir instalado).
2. Descompriman `biotour_union.zip`.
3. Abran la aplicación **Terminal**, escriban `bash ` (con un espacio), arrastren el archivo `iniciar.sh` a la ventana y aprieten Enter.
4. Para cerrarla, aprieten **Ctrl + C** en la Terminal.

---

## Cuentas para probar

| Quién | Correo | Contraseña |
|---|---|---|
| Administradora (Catalina) | `administradora@ejemplo.cl` | `Ejemplo.2026` |
| Viajera | `camila@correo.cl` | `BioTour.Demo2026` |
| Emprendedora con reservas | `pilar@nativo.cl` | `BioTour.Demo2026` |
| Emprendedora solo de publicidad | `rosa@quesos.cl` | `BioTour.Demo2026` |

Los correos que manda la página (por ejemplo, "olvidé mi contraseña") no salen a internet: aparecen escritos en la ventana negra.

---

## Ver la página con muchos datos

`iniciar.bat` carga pocos datos, los justos para la demostración. Para ver la página "llena" (80 viajeros,
30 pymes con sus lugares, unas 250 reservas y más de 100 evaluaciones, con nombres chilenos inventados):

1. Abran `iniciar.bat` al menos una vez y ciérrenlo.
2. Doble clic en **`cargar_muchos_datos.bat`** (en Mac o Linux, `bash cargar_muchos_datos.sh`).
3. Abran `iniciar.bat` de nuevo.

Todas esas cuentas usan la contraseña `BioTour.Demo2026` (por ejemplo, `javiera.gonzalez.1@ejemplo.cl`).
Para volver a los datos chicos, borren `db_pruebas.sqlite3` y abran `iniciar.bat`.
Para la demostración frente a Catalina usen los datos chicos, porque la guía cuenta con ellos.

---

## Si algo sale mal

| Lo que pasa | Qué hacer |
|---|---|
| "No encuentro Python" | Reinstalen Python marcando **"Add python.exe to PATH"** y reinicien el computador |
| Se abre la Microsoft Store al escribir python | En Windows: Configuración → Aplicaciones → Alias de ejecución de aplicaciones → apaguen los dos de Python |
| "No se pudo instalar" | Revisen que tengan internet y vuelvan a abrir `iniciar.bat` |
| El navegador dice "No se puede acceder a este sitio" | Esperen a que la ventana negra diga "Starting development server" y recarguen la página |
| La ventana dice "That port is already in use" | Ya hay otra ventana de BioTour abierta. Ciérrenla |
| Quiero empezar de cero con los datos de ejemplo | Cierren la ventana, borren el archivo `db_pruebas.sqlite3` de la carpeta y abran `iniciar.bat` de nuevo |

---

## Qué hace `iniciar.bat` por dentro

`iniciar.bat` enciende **todo el proyecto**, no solo una parte. Mercado Pago queda en modo `demo` (pagos simulados).
Por si quieren entenderlo (no hace falta para usarlo):

1. Crea una carpeta `.venv` con las librerías solo de este proyecto.
2. Instala Django y lo demás de `requirements-local.txt`.
3. Crea el archivo `.env` con una clave secreta nueva y `DB_MOTOR=sqlite`, para usar una base de datos en un archivo (`db_pruebas.sqlite3`) en vez de MySQL.
4. Crea las tablas (`python manage.py migrate`) y, la primera vez, carga los datos de ejemplo.
5. Enciende la página (`python manage.py runserver`).

Para trabajar con MySQL, como en el proyecto real, sigan `GUIA_EJECUCION.md`.
