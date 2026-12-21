# Integración de las funciones del equipo B en la base del equipo A (21 de diciembre de 2026)

La base es el proyecto del equipo A (rama `union`), con su diseño, que es el diseño final.
Se agregaron funciones del equipo B que faltaban, solo en las pantallas de **emprendedores y viajeros**.
En la **primera parte** no se tocó la portada, el panel de la administradora (`panel/`), `contenido/`, `pagos/` ni `postulaciones/`.
En la **segunda parte** sí hubo cambios acotados en `panel/`, `contenido/`, `portal/` y `gestion/` (pantallas nuevas del panel,
reportes de evaluaciones, IVA, campañas y cupones). **Todos están listados uno por uno en la sección "Cambios fuera de nuestras carpetas"**.

## Qué se agregó

| Función | Quién la hizo en el equipo B | Dónde quedó |
|---|---|---|
| Bloqueo de 15 minutos después de 5 intentos fallidos de ingreso con el mismo correo. Mientras dura, no se revisa la contraseña (no consulta la base ni calcula el cifrado) | Javier | `cuentas/views.py` (`IngresarView`), ajustes `BIOTOUR_MAX_INTENTOS_INGRESO` y `BIOTOUR_SEGUNDOS_BLOQUEO_INGRESO` |
| Avisos importantes también por correo (reserva nueva, comprobante recibido, cancelada, expirada, no se presentó, devolución) | Javier | `cuentas/avisos.py` (`crear_aviso`, lista `ASUNTOS_POR_CORREO`) |
| Voucher por correo cuando la pyme acepta la reserva | Luis Torres | `reservas/correos.py`, `reservas/templates/reservas/correo_voucher.txt`, `reservas/servicios.py` (`aceptar`), `fichas/views.py` (`aceptar_reserva`) |
| Recordatorio por correo para evaluar la visita | Seba | `python manage.py recordar_evaluaciones` (`reservas/management/commands/`) |
| Cerrar una actividad solo unas horas (regla 32 de la v11) | Seba | `fichas/models.py` (`hora_inicio_bloqueo`, `hora_fin_bloqueo`), `reservas/reglas.py`, `fichas/forms.py`, `fichas/views.py` (`bloqueos`) |
| Calendario por semana, con las llegadas, salidas y actividades de hoy | Seba | `fichas/views.py` (`_calendario_semana`), `fichas/templates/fichas/calendario_semana.html` |
| Mapa para marcar dónde está el lugar (paso 1 de la ficha) | Dustin | `fichas/templates/fichas/_mapa_ubicacion.html`, `static/js/mapa_lugar.js` |
| Enlace para leer los términos para viajeros antes de crear la cuenta | Dustin | `cuentas/templates/cuentas/registro_viajero.html` |
| 16 pruebas de seguridad OWASP (SEG-01 a SEG-16 del informe), adaptadas a las rutas de esta versión | Dustin | `cuentas/tests_seguridad.py` |

También:
- Si el correo de verificación no sale (servidor de correo caído), la cuenta igual se crea (`cuentas/verificacion.py`).
- No se puede cerrar dos veces lo mismo (mismo día, o horas que se topan).

### Segunda parte (21 de diciembre, tarde): términos y condiciones y base v11

Se usaron los términos (prestadores y viajeros) como base; los valores (3,0, 5 evaluaciones, plazos) se cambian en el `.env` o en el panel sin tocar el código.

| Función | Términos | Dónde quedó |
|---|---|---|
| La pyme marca **"No recibí el pago o no calza"** con un motivo. La reserva pasa a *Pago observado* (las fechas siguen apartadas y el viajero tiene un plazo nuevo para subir otro comprobante) o a *Pago rechazado* (se liberan las fechas) | Prestadores 11 y 12 | `reservas/servicios.py` (`observar_pago`, `rechazar_pago`), `fichas/views.py` (`observar_pago`), `reservas/templates/reservas/detalle.html` |
| Comprobantes guardados uno por uno (tabla `comprobantes_transferencia` de la v11), con número de operación y titular opcionales. **No se acepta el mismo archivo dos veces** (huella SHA-256) ni un archivo que no sea foto o PDF de verdad (se revisan los primeros bytes) | v11 | `reservas/models.py` (`ComprobanteTransferencia`), `reservas/forms.py` |
| **Suspensión automática** cuando el promedio real (sin redondear) de la pyme baja de 3,0 con al menos 5 evaluaciones verificadas. Suspende todos sus lugares, con una sanción `baja_calificacion` por lugar, y avisa a la pyme y a la administradora | Prestadores 16.1 | `fichas/calidad.py` (`suspender_por_calificacion`) |
| **Seguimiento de 90 días** después de volver: solo cuentan las evaluaciones nuevas; si llegan 5 nuevas bajo 3,0 se suspende otra vez. Al terminar los 90 días se avisa a la administradora | Prestadores 17.1 | `fichas/calidad.py` (`calificacion_de`, `avisar_fin_de_seguimiento`) |
| La pyme ve su calificación y su estado (destacado, activo, en observación) en "Mis lugares" | Prestadores 16.3 | `fichas/templates/fichas/panel.html` |
| La pyme **pide revisar una evaluación** falsa u ofensiva. La evaluación sigue visible mientras se revisa; la administradora la mantiene o la retira y la pyme recibe la respuesta | Prestadores 15.5, viajeros 24.4 | `fichas/views.py` (`reportar_evaluacion`), `panel/views_evaluaciones.py` (`revisar_reporte`) |
| **Plazos en "Para hacer hoy"**: devoluciones primero, con los días hábiles que quedan (feriados de Chile incluidos), y comprobantes sin revisar hace más de 24 horas en rojo. Recordatorio diario por correo | Prestadores 12 | `reservas/plazos.py`, `python manage.py recordar_plazos` |
| **Datos de la reserva según la v11**: neto e IVA (el precio publicado ya incluye IVA: neto = total × 100 / 119), plazo de pago en `fecha_hora_limite_pago`, cuenta bancaria **congelada** al reservar, historial en `eventos_reserva` y la cuenta bancaria en su propia tabla `cuentas_bancarias` (una por pyme, ya no por lugar) | v11 | `reservas/models.py`, `fichas/models.py` (`CuentaBancaria`), `fichas/forms.py` (`PoliticaYPagoForm`) |
| **Reprogramar**: la pyme propone otra fecha con un motivo (mismas noches, o una hora válida de la actividad, y que esté libre). El viajero acepta o rechaza; si rechaza, se cancela con el 100 % de devolución | Viajeros 12 y 13 | `reservas/servicios.py` (`proponer_reprogramacion`, `aceptar_reprogramacion`, `rechazar_reprogramacion`, `anular_reprogramacion`) |
| Una reserva que vence sin comprobante queda **Expirada** (antes quedaba Cancelada), como dice la v11 | v11 | `reservas/servicios.py` (`expirar_sin_comprobante`) |

## Cambios fuera de nuestras carpetas (mínimos, para avisar al equipo A)

| Archivo | Cambio | Por qué |
|---|---|---|
| `portal/views.py` | En `_disponible`, una actividad solo se descarta si está cerrada el **día completo** | Si no, un cierre de 2 horas la sacaba del buscador todo el día |
| `config/settings.py` | Ajustes nuevos: intentos de ingreso, `CACHES`, `BIOTOUR_DIAS_RECORDATORIO_EVALUACION` | Los usan las funciones de arriba |
| `config/settings.py` | **Bloque `HTTPS=True`** al final: redirección a https, cookies seguras, HSTS de 30 días y cabecera del proxy. Solo se activa con `HTTPS=True` en el `.env` del servidor | Configuración de producción del informe (A05). Con `DJANGO_DEBUG=False` y `HTTPS=True`, `check --deploy` deja solo 1 advertencia (HSTS preload, opcional) |
| `config/settings.py` | **`LOGGING`** al final: `logs/biotour.log` (5 archivos de 1 MB) con errores de páginas, avisos de seguridad, tareas programadas (`config.tareas`) y correos que no salen. En las pruebas no escribe nada | Monitoreo del informe (A09). Se agregó `logs/` al `.gitignore` |
| Correos del equipo B | Usan `PORTAL_BASE_URL` (la del equipo A) para armar los enlaces | Así hay una sola dirección pública en el `.env` |
| `static/css/ajustes.css` | Reglas nuevas al final (calendario semanal y mapa), con las variables del diseño | No se cambió ninguna regla existente |
| **`static/js/biotour.js`** | La confirmación `data-confirmar` ahora también funciona si está en el **botón** que envía el formulario (no solo en el `<form>`). Lee `e.submitter` | Un formulario con dos botones (ej. "Mantener" y "Retirar") necesita confirmar solo uno. Los formularios que ya existían funcionan igual |
| **`panel/views_evaluaciones.py`, `panel/urls.py`, `panel/templates/panel/evaluaciones.html`** | Sección nueva **"Reportadas por la pyme"** en Evaluaciones, con el estilo del panel, y la acción `revisar_reporte` (mantener o retirar, con respuesta obligatoria para la pyme) | Sin esto el reporte no le llega a la administradora. No se cambió nada de lo que ya estaba en esa pantalla |
| **`config/tareas.py`** | Una línea: las tareas programadas también corren `suspender_por_calificacion` | Suspensión automática (16.1) |
| **`cuentas/management/commands/actualizar_programados.py`** | Tres líneas al final: suspensión por calificación y aviso de fin de seguimiento | Lo mismo, para el cron diario |
| `catalogos/opciones.py` | Estados nuevos de reserva: `pago_observado`, `pago_rechazado`, `expirada`. Listas nuevas: estados de comprobante y de reprogramación | v11 |
| `reservas/tests_flujo.py` | Una línea: la reserva que vence sin comprobante ahora espera `EXPIRADA` | v11 |
| `fichas/admin.py`, `fichas/management/commands/cargar_demo.py` | Los datos bancarios salieron de los lugares; `cargar_demo` crea la cuenta bancaria de Pilar y de Claudia | Tabla `cuentas_bancarias` |
| **`panel/views_reservas.py` (nuevo), `panel/urls.py`, `panel/templates/panel/base_panel.html`, `panel/templates/panel/reservas_configuracion.html` (nuevo)** | Pantalla nueva **"Reservas y publicidad"** en el grupo Pymes del menú, igual a "Prueba gratis y pagos". En el menú se agregó **un enlace** | Para que la administradora cambie el IVA si cambia la ley, sin tocar el código |
| **`fichas/models.py` (`visibles_en_portal`)** | Regla 17 completa: un lugar de una pyme no formalizada se ve solo si tiene `publicidad_autorizada` **y** está activa la opción "Mostrar pymes no formalizadas como Solo publicidad" (Panel › Pymes › Reservas y publicidad). Antes se revisaba solo al publicar; ahora, si se quita la autorización, el lugar deja de verse al tiro | Lo usa el portal del equipo A (buscador, portada y ficha). Las pymes formalizadas no cambian |
| **`gestion/models.py` + migración `gestion/0003_participacion_de_la_pyme`** | `lugares_en_campana`: `estado_participacion` y `fecha_hora_respuesta_pyme`. `cupones`: `fecha_hora_aceptacion_pyme` | Campañas y cupones con aceptación de la pyme (decisión 7) |
| **`contenido/models.py` (`CampanaDescuento.vigente_para`)** y **`portal/views.py` (Ofertas)** | Una condición más: solo los lugares con `estado_participacion = aceptada` | Sin descuento ni aparición en Ofertas hasta que la pyme acepta |
| **`panel/forms_listas.py`, `panel/views_contenido.py`** | Campañas: los lugares marcados quedan como invitación y la pyme recibe un aviso. Cupones: sin "todas las cabañas de BioTour", con la columna "Aceptado por la pyme" y aviso a la pyme. Una línea en la vista genérica (`despues_de_guardar`) | La pantalla y el estilo no cambian, solo los textos de ayuda |
| `panel/tests_sin_django.py` | Dos pruebas ajustadas: el cupón de prueba ahora es de un emprendedor, y la campaña muestra el lugar cuando la pyme acepta | Por la decisión 7 |
| `config/settings.py` | Se quitó `BIOTOUR_HORAS_PARA_SUBIR_COMPROBANTE`: el plazo ahora está en `configuracion_reservas` | Un solo lugar para el plazo |
| `config/settings.py` | `BIOTOUR_CALIFICACION_MINIMA=3.0`, `BIOTOUR_EVALUACIONES_MINIMAS=5`, `BIOTOUR_FERIADOS_EXTRA` (solo los feriados que se deciden cada año, como elecciones; los móviles por ley y el solsticio se calculan solos en `reservas/plazos.py`) | Se cambian en el `.env` sin tocar el código |

## Base de datos

Una migración nueva: `fichas/migrations/0002_fechabloqueada_horas.py`.
Agrega dos columnas a `fechas_bloqueadas` y la restricción `bloqueo_horas_validas`
(sin horas = día completo; con horas, las dos, el término después del inicio y solo en actividades).

Dos migraciones más (segunda parte):
- `fichas/migrations/0003_cuentas_bancarias.py`: crea `cuentas_bancarias`, **copia** la cuenta del primer lugar completo de cada pyme
  y después **borra las 5 columnas bancarias de `lugares_turisticos`**. No se pierde nada, pero hay que respaldar antes.
- `reservas/migrations/0002_reservas_v11.py`: columnas nuevas en `reservas` (neto, IVA, cargo de procesamiento, `fecha_hora_limite_pago`,
  `datos_cuenta_bancaria_al_reservar`), calcula neto e IVA de las reservas que ya existen y crea `comprobantes_transferencia`,
  `eventos_reserva` y `reprogramaciones_reserva`.

**Tabla nueva que no estaba en la v11:** `reprogramaciones_reserva`. Ya se agregó a `docs/base_de_datos/biotour_bd_v11.dbml`
(con una nota de que la agregó el equipo B), para que el equipo A la revise.

Y una tercera: `reservas/migrations/0003_configuracion_reservas.py` crea `configuracion_reservas` (v11 + `tasa_iva_porcentaje`)
y agrega `tasa_iva_aplicada` a `reservas` (las reservas que ya existen quedan con 19 %).

Correr `python manage.py migrate` después de actualizar. Probado en MySQL 8.4 con datos reales de prueba.

## Para producción

- `python manage.py recordar_evaluaciones` y `python manage.py recordar_plazos` una vez al día (Programador de tareas o cron).
  `actualizar_programados` ya incluye la suspensión por calificación.
- El bloqueo de ingreso cuenta los intentos en la caché. Con varios procesos de Gunicorn, usar una caché compartida:
  `CACHE_BACKEND=django.core.cache.backends.db.DatabaseCache`, `CACHE_LOCATION=cache_biotour` en el `.env`
  y `python manage.py createcachetable`. Esto también hace que el middleware de tareas programadas corra una sola vez.
- `PORTAL_BASE_URL` con la dirección pública (la misma de los correos del equipo A).
- `HTTPS=True` y `DJANGO_DEBUG=False` en el `.env` del servidor.
- Correo SMTP real (`EMAIL_BACKEND` y sus datos); sin eso, los correos se muestran en la consola.

## Decisiones tomadas

1. **Cambio de plan**: queda el del equipo A (cuotas y Mercado Pago, v11).
2. **Ficha del lugar**: queda "Elige qué reservar" del equipo A.
3. **Suspensión por calificación: por emprendedor.** Los términos para prestadores (16.1) hablan del promedio "del Prestador",
   y el prestador es la pyme, no cada lugar. Así una pyme no puede esconder un lugar mal evaluado abriendo otro.
   La regla 6 del DBML se actualizó.
4. **Fin de los 90 días de seguimiento**: se avisa a la administradora, que decide. Los términos (17.1) dicen que BioTour
   "evaluará fundadamente", o sea, lo decide una persona y no el sistema.
5. **Precios con IVA incluido.** La Ley 19.496 (art. 30) exige que el precio que ve el consumidor incluya los impuestos,
   y el portal del equipo A ya muestra las tarifas tal como están guardadas. Por eso la pyme escribe el precio final y
   cada reserva separa neto e IVA. La regla 39 del DBML se actualizó (antes decía que las tarifas se guardaban netas).
7. **Campañas y cupones: el descuento lo asume la pyme, y nada se descuenta sin su aceptación.** El viajero le transfiere
   directo a la pyme, así que el descuento siempre sale de lo que ella recibe.
   - Campaña (ej. Black Friday −5 %): la crea la administradora como siempre. Cada pyme ve las campañas abiertas en
     *Mis lugares › Campañas y cupones*, con un ejemplo de cuánto recibiría, y suma sus lugares si quiere. Los lugares que
     marca la administradora quedan como **invitación** hasta que la pyme acepta. Puede salir cuando quiera; las reservas
     ya hechas mantienen su precio. Si cambian el descuento o las fechas, las pymes aceptan de nuevo.
   - Cupón: es de una pyme o de una cabaña, y funciona solo cuando la pyme lo acepta. Si no lo acepta, queda desactivado.
     Se quitó "todas las cabañas de BioTour" (para eso está la campaña). Los cupones que ya existían quedan aceptados.
6. **El IVA, el plazo de pago y si se muestran pymes de solo publicidad los cambia la administradora** en Panel › Pymes › **Reservas y publicidad** (tabla
   `configuracion_reservas` de la v11, con la columna nueva `tasa_iva_porcentaje`). Un cambio vale solo para las reservas
   nuevas: cada reserva guarda su tasa en `tasa_iva_aplicada`. El plazo para subir el comprobante queda en 24 horas.

## Pruebas

`reservas/tests_equipo_b_aportes.py` (21), `cuentas/tests_seguridad.py` (16) y `reservas/tests_equipo_b_v11.py` (38): 75 pruebas nuevas.
Total del proyecto: **268, todas bien en MySQL 8.4 y en SQLite**. `makemigrations --check` sin cambios pendientes.
