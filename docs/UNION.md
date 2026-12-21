# Unión de los proyectos del equipo A y del equipo B

Rama `union`. La base es el proyecto del equipo A, que ya usa la base de datos v11 (planes y pagos del profesor).
Del equipo B se dejó **tal como lo tenían** todo lo que ellos van a programar y que no tenía errores.
Donde las dos versiones se pisaban, quedó la del equipo A, porque ya incluye el análisis de la v11.

## 1. Qué quedó de cada equipo

### Del equipo B (sin cambios de lógica)

| Parte | Archivos |
|---|---|
| Fichas de los lugares (lugares, unidades, actividades, adicionales y compatibles, fotos, videos, bloqueos, favoritos, reseñas de Google) y panel "Mi emprendimiento" | `fichas/` |
| Reservas y evaluaciones, reglas de cancelación y precios | `reservas/` (`models.py`, `reglas.py`, vistas, plantillas) |
| Sanciones, reincorporación, campañas por lugar, cupones y avisos | `gestion/` (solo esas tablas, ver punto 3) |
| Ingresar, salir, registro de viajeros y "después de ingresar" | `cuentas/views.py`, `cuentas/forms.py`, `cuentas/decoradores.py`, `cuentas/templates/cuentas/` |
| Buscador y ficha pública del lugar | `portal/templates/portal/buscar.html`, `ficha_lugar.html`, `_tarjeta_lugar.html` |
| Diseño del equipo aplicado también a las páginas del equipo B ("Letra más grande", "Modo oscuro") | `templates/base.html`, `static/`, `templates/includes/campo.html`, `portal/templatetags/biotour.py`, `portal/context_processors.py` |
| Listas iniciales (14 comunas, 20 tipos de servicio, 16 comodidades, 8 categorías, políticas con el texto de Catalina, criterios con descripción) | `catalogos/datos_iniciales.py` |
| Datos de demostración | `fichas/management/commands/cargar_demo.py` |
| Sus 26 pruebas | `fichas/tests.py`, `reservas/tests.py`, `cuentas/tests_equipo_b.py`, `catalogos/tests_equipo_b.py`, `portal/tests_equipo_b.py` |
| Su documentación y el prototipo | `docs/equipo_b/`, `GUIA_EQUIPO_B.md` |

Los nombres de rutas acordados por el equipo B se mantienen: `portal:inicio`, `portal:buscar`, `portal:ficha_lugar`, `portal:postula`, `cuentas:ingresar`, `cuentas:salir`, `cuentas:registro_viajero`, `reservas:nueva_unidad`, `reservas:nueva_actividad`, `reservas:mis_reservas`, `fichas:panel`.

### Del equipo A

| Parte | Archivos |
|---|---|
| Usuarios, viajeros y emprendedores con los campos v11 (datos tributarios, plan, prueba, gracia, regla 16 completa) | `cuentas/models.py` |
| Listas con los planes reales del profesor | `catalogos/models.py` (antes `listas`) |
| Postula tu pyme (planes primero, casilla de formalizada, aviso si no lo está) | `postulaciones/` |
| Planes y pagos con Mercado Pago (cuotas, órdenes, cambios de plan, videos) | `pagos/` |
| Panel de la administradora | `panel/` |
| Banners, campañas, anuncios y términos y condiciones | `contenido/` |
| Crear contraseña de la pyme aprobada | `cuentas/urls.py` (`cuentas:crear_contrasena`) |
| Ajustes de Django | `config/` |

## 2. Cómo se juntaron las partes que se pisaban

| Tema | Cómo quedó |
|---|---|
| Nombre del paquete | `config` (equipo A). El equipo B usaba `biotur` |
| `.env` | Se aceptan los nombres de los dos equipos (`DJANGO_SECRET_KEY` o `SECRET_KEY`, `DB_NOMBRE` o `DB_NAME`, etc.). Se agregaron `BIOTOUR_WHATSAPP_AYUDA` y `BIOTOUR_TELEFONO_AYUDA` |
| Inicio de sesión | El del equipo B. El provisorio del equipo A (`login`, `logout`) se quitó |
| Portada | Buscador y lugares (B) más banners, anuncios y categorías (A) |
| `portal:postula` | Muestra el formulario Postula tu pyme del equipo A |
| Menú | El del equipo B, más "Mi plan" para la pyme y "Panel" para la administradora. El pie tiene los enlaces a los términos |
| Campañas de descuento | Quedan en `contenido` (A). `gestion.LugarEnCampana` y `reservas.Reserva` apuntan a `contenido.CampanaDescuento` |
| Historial de acciones | `panel.HistorialDeAccion` (A). Se agregó `HistorialDeAccion.registrar(...)`, que es como lo llama el equipo B |
| Integraciones de Mercado Pago y Google Calendar | Se pasaron a `cuentas/models.py` |
| Funciones que el equipo B usa de los modelos compartidos | Se agregaron sin cambiar su código: `es_viajero`, `es_emprendedor`, `nombre_para_mostrar`, `nombre_completo`, `nombre_contacto_completo`, `puede_tener_reservas`, `porcentaje_para`, y `create_user(correo, clave, rol)` |
| Migraciones | Se generaron de nuevo para todo el proyecto. Las listas se cargan con `catalogos/migrations/0002_datos_iniciales.py` |

## 3. Tablas del equipo B que se quitaron porque la v11 ya las tiene en otra app

`gestion` tenía también banners, campañas, anuncios, términos, aceptaciones, suspensiones, historial y `pagos_suscripcion`.
Esas ya están en `contenido`, `cuentas`, `panel` y `pagos`. `pagos_suscripcion` salió en la v11 (la reemplazan las cuotas y las órdenes de Mercado Pago).

## 4. Error de lógica corregido en la parte del equipo B

`reservas/views.py`, `nueva_unidad` y `nueva_actividad`, solo revisaban que el lugar tuviera las reservas habilitadas.
Escribiendo la dirección a mano se podía abrir el formulario de reserva de un lugar en borrador, pausado, o de una pyme que no puede recibir reservas.
Ahora exigen las reglas 4 y 16: lugar visible en el portal y pyme que puede recibir reservas (si no, error 404).
Pruebas nuevas en `reservas/tests_union.py`.

## 5. Ajustes por la base v11 en la parte del equipo B

| Dónde | Cambio |
|---|---|
| Buscador, ficha y portada | Regla 4 de la v11: además de publicado y con la cuenta activa, la pyme tiene que tener su plan o prueba vigente y ninguna cuota en revisión |
| Administrador de Django | Regla 34: la administradora no ve la cuenta bancaria del lugar, y las reservas solo aparecen con `DJANGO_DEBUG=True` (para quien programa) |
| `cargar_demo` | Usa los campos v11 (plan al postular, términos, prueba gratis). La prueba de la demostración es de 90 días para que los lugares se vean sin pagar. Se corrigieron los RUT de ejemplo, cuyo dígito verificador no era válido |

## 6. Lo que el equipo B todavía tiene que pasar a la v11

Esto no se cambió en su código para no meter mano en lo que ellos van a programar. Hay que conversarlo con ellos:

1. Cuenta bancaria. Sigue en `lugares_turisticos`. En la v11 es la tabla `cuentas_bancarias`.
2. Reservas. Les falta neto, IVA y cargo, `datos_cuenta_bancaria_al_reservar`, `fecha_hora_limite_pago`, los estados `pago_observado`, `pago_rechazado` y `expirada`, y `id_reserva_vinculada` (cancelar juntas la cabaña y la actividad, regla 29).
3. Tablas de la v11 para reservas que aún no existen en el código: `configuracion_reservas`, `comprobantes_transferencia`, `abonos_reserva`, `eventos_reserva`, `noches_reservadas`.
4. Fechas bloqueadas con hora (regla 32).
5. Tokens de sincronización del calendario.
6. Sus 3 pruebas saltadas son tareas pendientes del Integrante 3 (disponibilidad, cupos y horario).

## 7. Resultado

- `python manage.py check`: sin problemas.
- `python manage.py test`: 146 pruebas, todas bien (3 saltadas, pendientes del equipo B).
- Recorrido de páginas con `cargar_datos_ejemplo` y `cargar_demo`: 131 páginas, todas responden lo esperado.


## Cambios del 20 de diciembre

- Se quitó el registro SERNATUR (número y documento) de la postulación, porque el equipo B no lo tenía. Migración `cuentas/0002_quitar_registro_sernatur`.
- Se desactivaron las categorías "Gastronomía" y "Cultura y tradiciones". Migración `catalogos/0003_quitar_categorias`.
- La administradora hace todo en su panel: planes, cupones, lugares en campañas, lugares (verificado, sanciones y solicitudes para volver), políticas de cancelación y las listas de la página. El administrador de Django queda solo para el equipo.
