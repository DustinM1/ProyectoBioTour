# Manual de estudio de BioTour

Este manual explica **qué hace cada parte de la página, por qué funciona así y dónde está en el código**.
Sirve para estudiar antes de presentar y para que cada integrante encuentre rápido su parte.

Para hacerla funcionar, lean primero `COMO_EJECUTAR.md`. Todas las pruebas de este manual se pueden hacer
con las cuentas de ejemplo que aparecen ahí.

---

## Índice

1. Qué es BioTour
2. Las cuatro personas que usan la página
3. Cómo está armado el proyecto
4. La parte pública (portal)
5. Cuentas, perfil y avisos
6. Postular una pyme
7. El panel de la administradora (Catalina)
8. Planes y pagos de las pymes
9. El panel del emprendedor: la ficha en 5 pasos
10. Reservar (viajero)
11. Reservas recibidas, calendario y fechas cerradas (emprendedor)
12. Evaluaciones
13. Sanciones y volver a publicarse
14. Lo que pasa solo (tareas programadas)
15. Las reglas de negocio más importantes
16. La base de datos
17. Diseño y accesibilidad
18. Pruebas y revisión de datos
19. Lo que queda para después
20. Preguntas de repaso

---

## 1. Qué es BioTour

BioTour es una página de turismo de la **Provincia del Biobío**. Las pymes (cabañas, campings, tours, termas)
postulan, Catalina las **visita en persona** y, si las aprueba, publican su ficha. Los viajeros buscan,
reservan, pagan por transferencia y después evalúan su visita.

Lo que la diferencia de otras páginas:

- Cada lugar se **verifica en persona** antes de publicarse.
- La pyme paga un **plan mensual** a BioTour y recibe el **100 % de sus reservas** (sin comisión).
- Una pyme **no formalizada** (sin inicio de actividades en el SII) puede aparecer solo como **publicidad**, sin reservas por la página.
- Está pensada para **personas mayores**: letra grande, botones con texto, pasos numerados, errores en palabras simples.

---

## 2. Las cuatro personas que usan la página

| Persona | Qué hace | Cuenta de ejemplo |
|---|---|---|
| **Visitante** (sin cuenta) | Mira lugares, busca, ve ofertas, postula su pyme | — |
| **Viajero** | Reserva, paga, cancela, guarda favoritos, evalúa | `camila@correo.cl` |
| **Emprendedor** (pyme aprobada) | Arma su ficha, recibe reservas, cierra fechas, responde evaluaciones, paga su plan | `pilar@nativo.cl` |
| **Administradora** (Catalina) | Revisa postulaciones, aprueba pymes, publica contenido, revisa evaluaciones, sanciona lugares | `administradora@ejemplo.cl` |

Cada usuario tiene un **rol** (`usuarios.rol_usuario`). Después de ingresar, cada rol va a su pantalla
(`cuentas/views.py`, función `despues_de_ingresar`).

Las pantallas se protegen con **decoradores**: `@solo_viajeros`, `@solo_emprendedores` (`cuentas/decoradores.py`)
y `@solo_administradora` (`cuentas/permisos.py`). Si alguien entra a una dirección que no le corresponde, la página
lo manda al inicio con un mensaje, o responde "prohibido" (403).

---

## 3. Cómo está armado el proyecto

Es un proyecto **Django 5.2** con **MySQL** (o SQLite para probar). Cada carpeta es una "app" con una responsabilidad:

| App | Qué tiene |
|---|---|
| `config/` | Configuración (`settings.py`), direcciones principales (`urls.py`) y las tareas que corren solas (`tareas.py`) |
| `catalogos/` | Listas fijas: comunas, categorías, tipos de servicio, comodidades, planes, políticas de cancelación, criterios de evaluación, y las opciones (`opciones.py`) |
| `cuentas/` | Usuarios, viajeros, emprendedores, ingresar, registro, perfil, avisos, suspensiones |
| `postulaciones/` | "Postula tu pyme" y sus documentos |
| `portal/` | La parte pública: portada, búsqueda, ficha del lugar, ofertas, términos |
| `contenido/` | Banners, anuncios, campañas de descuento y términos y condiciones |
| `pagos/` | Planes de las pymes, cuotas mensuales y Mercado Pago |
| `panel/` | El panel de Catalina e historial de acciones |
| `fichas/` | El panel del emprendedor: lugares, cabañas, actividades, servicios, fotos, fechas cerradas, calendario |
| `reservas/` | Reservas, evaluaciones, reglas de disponibilidad y de devolución |
| `gestion/` | Cupones, sanciones, solicitudes para volver a publicarse, avisos |
| `templates/` y `static/` | Plantilla base, CSS y JavaScript del diseño del equipo |

**Cómo viaja un pedido.** El navegador pide una dirección → `urls.py` elige la **vista** (función en `views.py`)
→ la vista lee o guarda en la base usando los **modelos** (`models.py`) y revisa los datos con **formularios**
(`forms.py`) → responde con una **plantilla** HTML (`templates/`).

**Dónde van las reglas.** Las reglas de negocio no están en las vistas, sino en archivos aparte para poder probarlas
sin abrir el navegador:

- `reservas/reglas.py`: disponibilidad, horarios, total y devolución.
- `reservas/servicios.py`: crear, aceptar, cancelar, devolver y vencer reservas.
- `pagos/servicios.py`: elegir plan, cuotas, renovar.
- `postulaciones/servicios.py`: los pasos de la revisión de una postulación.
- `cuentas/servicios.py`: suspender y reactivar cuentas.

---

## 4. La parte pública (portal)

### Portada (`/`)
`portal/views.py → inicio`, plantilla `portal/inicio.html`.

- **Portada con banners**: los publica Catalina (Contenido del portal → Banners). Si no hay, se ve el dibujo de paisaje.
- **Buscador**: qué, dónde, llegada, salida y cuántos. Lleva a la búsqueda con esos datos.
- **¿Qué te gustaría hacer?**: las categorías activas.
- **Ofertas y novedades**: los anuncios vigentes (solo si hay).
- **Destacados de la semana**: los 8 lugares publicados más nuevos, con pestañas Alojamientos, Actividades y Campings.
- **Explora por comuna**.

### Buscar (`/buscar/`)
`portal/views.py → buscar`.

Filtra por texto, comuna, categoría, tipo (alojamiento o actividad), **fechas y personas**, y ordena por precio,
calificación o los más nuevos.

- Con **fechas**, solo muestra los lugares que tienen algo **disponible** esos días para esa cantidad de personas.
  Usa la misma regla que la reserva (`reglas.unidad_disponible`). Los lugares de solo publicidad no se muestran,
  porque no reciben reservas, y la página lo avisa abajo.
- Las fechas y las personas **viajan** a la ficha y al paso 1 de la reserva, para no escribirlas dos veces.

Solo aparecen los lugares **visibles** (regla 4): publicados, con la cuenta de la pyme activa, con su plan vigente
y sin una cuota en revisión.

### Ficha del lugar (`/lugar/<número>/`)
Fotos, "Verificado en persona por BioTour", calificación, categorías, descripción, comodidades, opciones para
reservar (cabañas y actividades), servicios adicionales, política de cancelación y evaluaciones publicadas.

- La **dirección, el teléfono y el WhatsApp** solo se ven con sesión iniciada.
- El botón **Reservar** solo aparece si de verdad se puede reservar (reglas 4, 16 y 23).
- Un lugar de **solo publicidad** dice "Solo publicidad · Contacto directo" y nunca "Nuevo en BioTour" (regla 17).
- Un viajero con sesión puede **Guardar en favoritos**.

### Ofertas (`/ofertas/`)
Anuncios vigentes y **campañas de descuento** vigentes con sus lugares. Si no hay nada, lo dice.
Los lugares en una campaña muestran su etiqueta (por ejemplo, "−10 % · Verano") en todas las tarjetas, y el
descuento **se aplica solo** al reservar.

### Términos (`/terminos/viajeros/` y `/terminos/prestadores/`)
La versión vigente en PDF y la tabla de la política de cancelación. Si Catalina publica una versión nueva con
"pedir nueva aceptación", las personas ven un aviso al ingresar hasta que la aceptan.

---

## 5. Cuentas, perfil y avisos

| Función | Dirección | Dónde está |
|---|---|---|
| Ingresar y salir | `/cuentas/ingresar/` | `cuentas/views.py` |
| Crear cuenta de viajero | `/cuentas/registro/` | `RegistroViajeroForm` |
| Confirmar el correo | enlace que llega por correo | `cuentas/verificacion.py` |
| Olvidé mi contraseña | `/cuentas/olvide-mi-contrasena/` | `OlvideContrasenaForm` |
| Crear contraseña (pyme aprobada) | enlace que llega al aprobar | `PasswordResetConfirmView` |
| Mi perfil (datos, contraseña, cerrar cuenta) | `/cuentas/mi-perfil/` | `mi_perfil`, `cerrar_cuenta` |
| Mis avisos | `/cuentas/mis-avisos/` | `mis_avisos` |

**Cómo se ve.** Arriba a la derecha, con sesión iniciada, hay un botón con el nombre de la persona. Abre su menú
y muestra un número si hay avisos sin leer.

**Avisos.** Son mensajes dentro de la página (tabla `avisos`). Cualquier parte del código deja uno con
`crear_aviso(usuario, tipo, mensaje, reserva=..., lugar=...)` (`cuentas/avisos.py`). Por ejemplo: reserva nueva,
comprobante recibido, reserva aceptada, cancelada, devolución registrada, lugar sancionado.

**Cerrar la cuenta** cambia el estado a `cerrada_por_usuario`. No se borra nada (regla 1).

**Correos.** En desarrollo, los correos se muestran en la terminal (`EMAIL_BACKEND` de consola).

---

## 6. Postular una pyme

`/postula-tu-pyme/`, `postulaciones/forms.py` y `postulaciones/templates/postulaciones/postular.html`.

1. **Elige tu plan** (los tres planes, primero, como pidió el profesor, regla 35).
2. **Tu emprendimiento**: nombre, comuna, descripción, qué ofrece (en grupos que se abren) y comodidades.
3. **Persona de contacto**.
4. **Formalización**: si está formalizada, los datos para revisar su situación en el SII (RUT, razón social,
   representante legal si es empresa, giro, categoría, IVA y documentos). Si no, acepta un aviso de lo que no podrá usar.
5. **Términos y condiciones** para prestadores (obligatorio, regla 30).

El RUT se valida con su dígito verificador (`cuentas/validadores.py`). Los datos tributarios solo se guardan si la
pyme está formalizada (Ley 21.719, solo los datos necesarios).

---

## 7. El panel de la administradora (Catalina)

`/panel/`. Todo lo que hace Catalina está aquí; **no necesita entrar al administrador de Django**.

| Grupo del menú | Sección | Qué hace |
|---|---|---|
| — | Resumen general | "Para hacer hoy" (postulaciones, evaluaciones, solicitudes, videos) y postulaciones por estado |
| Pymes | Postulaciones | Avanzar cada postulación por sus fases (ver abajo) |
| | Suscripciones | Plan de cada pyme, pagado hasta, gracia, cuotas |
| | Videos del mes | Pymes con plan Impulso a las que les falta su video; "Registrar video" |
| | Lugares | Verificado en persona, sancionar, levantar sanción, responder solicitudes |
| | Planes y precios | Precio, beneficios y videos de cada plan |
| | Prueba gratis y pagos | Días de prueba, días de gracia, aviso de renovación, cambios por ciclo |
| Contenido del portal | Banners, Anuncios, Campañas (con sus lugares), Cupones, Evaluaciones, Datos de BioTour (contacto y redes del pie), Términos | Lo que se ve en el portal |
| Cuentas y control | Cuentas, Historial | Suspender o reactivar cuentas; ver todo lo que se hizo |
| Listas de la página | Comunas, Categorías, Tipos de servicio, Comodidades, Criterios, Políticas de cancelación | Las listas que usa la página |

### Fases de una postulación (`postulaciones/servicios.py`)

`Recibida` → `Visita por agendar` → `Visita agendada` → `Visita realizada` → **Aprobada** o **Rechazada**.

- Si la pyme está formalizada, Catalina registra la **revisión del RUT en el SII**.
- En **Datos comerciales** guarda la categoría tributaria, el IVA, los permisos y si autoriza la publicidad.
- **Aprobar** crea la cuenta del emprendedor **sin contraseña** y le manda un enlace para crearla. Empieza la prueba gratis.
- **Rechazar** pide un motivo, que le llega a la pyme.

### Secciones que funcionan igual
Banners, anuncios, campañas, cupones, planes y las listas comparten las mismas vistas (`panel/views_contenido.py`).
Lo que cambia entre ellas está en el diccionario `SECCIONES`. No hay botón para borrar: para que algo deje de verse,
se desmarca "activo" (regla 1).

### Historial (regla 2)
Toda acción que afecta a otra persona queda en `historial_de_acciones` con quién, qué, cuándo y el motivo
(`HistorialDeAccion.registrar(...)`).

### Lo que Catalina NO ve (regla 34)
Reservas individuales, comprobantes de transferencia ni cuentas bancarias. Tampoco edita las fichas de las pymes.

---

## 8. Planes y pagos de las pymes

`/mi-plan/`, `pagos/servicios.py`.

| Plan | Precio mensual | Incluye |
|---|---|---|
| Presencia Digital | $24.990 | Ficha, reservas, calendario, 0 % de comisión |
| Impulso BioTour | $119.990 | Lo anterior + 1 video al mes |
| BioTour a tu Medida | Se cotiza | Plan personalizado ("Conversemos") |

- Al aprobar parte la **prueba gratis** (días configurables) con Presencia Digital.
- Cada mes se paga una **cuota** con **Mercado Pago**. En modo `demo` el pago se simula; en modo `test` usa el ambiente de prueba del profesor. Nunca se cobra de verdad.
- Si vence sin pagar hay **días de gracia**. Pasada la gracia, el lugar deja de verse (regla 7).
- **Subir de plan** cobra la diferencia proporcional. **Bajar** queda programado para el próximo ciclo. Hay un límite de cambios por ciclo.
- Comandos: `python manage.py actualizar_suscripciones` (crea cuotas y avisos) y `conciliar_pagos`.

---

## 9. El panel del emprendedor: la ficha en 5 pasos

`/emprendedor/`, `fichas/views.py` y `fichas/forms.py`. Arriba hay un menú: Mis lugares, Reservas recibidas,
Calendario, Cerrar fechas, Evaluaciones y Mi plan.

**"Para hacer hoy"** muestra las reservas con comprobante por aceptar, las devoluciones pendientes y las evaluaciones sin responder.

| Paso | Qué se llena | Reglas |
|---|---|---|
| 1. Datos del lugar | Nombre, descripción, comuna, sector, dirección, teléfono, WhatsApp, categorías, latitud y longitud | Queda en **Borrador** al crearlo |
| 2. Cabañas y espacios | Tipo, capacidad, precio por noche, hora de llegada y salida, "espacio completo" o "por cupos" | Capacidad ≥ 1, precio > 0 |
| 3. Actividades | Duración, horario, capacidad, precio, requisitos, seguridad | La duración cabe en el horario (regla 10) |
| 4. Servicios y adicionales | Incluidos o pagados, cómo se cobran, en qué cabañas o actividades | Incluido = precio 0 (regla 9). Sin casillas = vale para todo el lugar (regla 33) |
| 5. Cancelación, pago y publicar | Política, cuenta bancaria, publicar, recibir reservas | Reglas 16, 17 y 23 |

- **Fotos**: se suben desde el celular o el computador. La primera es la principal.
- **Pausar** una cabaña, actividad o servicio no lo borra (regla 1).
- **Publicar** exige descripción, al menos una foto, plan vigente y, si no está formalizada, que BioTour autorice la publicidad.
- **Recibir reservas** exige que la pyme cumpla la regla 16 (formalizada, SII aprobado, primera categoría, afecta a IVA, permisos al día), una política de cancelación, un medio de pago y al menos una opción activa.
- Si falta algo, la página lo dice en una lista y el botón queda desactivado.

---

## 10. Reservar (viajero)

`reservas/views.py`, `reservas/forms.py`, `reservas/reglas.py`, `reservas/servicios.py`.

### Los 3 pasos
1. **Fechas y personas.** En una cabaña, llegada y salida. En una actividad, el día y la hora, **elegida de una lista** de horas válidas (no se escribe). Se revisa la capacidad y la disponibilidad (regla 20).
2. **Adicionales.** Los pagados que sirven para esa opción, con su precio calculado para esa reserva.
3. **Revisar y reservar.** El detalle del total, el cupón (opcional) y la casilla de la política de cancelación.

**El total se calcula en el servidor** (`reglas.calcular_total`). El navegador nunca manda el total.

- Cabaña completa: precio × noches. Cabaña por cupos: precio × personas × noches.
- Actividad por cupos: precio × personas. Actividad completa: precio.
- Más los adicionales (por reserva, por persona o por noche).
- Menos el descuento: el del **cupón** o el de la **campaña** del lugar, el que sea mayor. **Nunca se suman**.
  Lo ideal es que un cupón y una campaña no se topen: si Catalina guarda uno que se cruza con otro (mismas fechas y algún
  lugar en común), el panel se lo advierte (`gestion/cruces.py`).

### Al confirmar (`servicios.crear_reserva`)
- Se vuelve a revisar la disponibilidad dentro de una transacción, por si alguien reservó al mismo tiempo.
- Se **congelan** la política de cancelación, las horas de llegada y salida, y el precio de cada adicional, para que un cambio posterior de la pyme no cambie la reserva.
- Se genera el código `BT-` + 6 caracteres sin letras que se confunden (regla 28).
- Estado **Esperando pago**. La pyme recibe un aviso.

### Pagar y el voucher
- La página muestra los datos de la cuenta del lugar. El viajero transfiere y **sube el comprobante** (foto o PDF) → **Pendiente de confirmación**.
- Tiene 24 horas (configurable). Si no lo sube, la reserva **se cancela sola** y las fechas quedan libres.
- La pyme revisa y **acepta** → **Aceptada**. El voucher se puede imprimir y dice "Este voucher no es un documento tributario" (reglas 26 y 27).

### Cancelar (regla 21)
Muestra cuánto se devuelve **antes** de confirmar. Se cuentan las horas entre la cancelación y la llegada (o el
inicio de la actividad) y se usa el tramo de la política **congelada**. Si todavía no pagaba, no hay nada que
devolver. Si cancela la pyme, se devuelve el 100 %.

### Estados de una reserva
`Esperando pago` → `Pendiente de confirmación` → `Aceptada` → (después de la visita se evalúa)
En cualquier momento antes del inicio: `Cancelada`. Si no llega: `No se presentó` (sin devolución).

---

## 11. Reservas recibidas, calendario y fechas cerradas (emprendedor)

| Pantalla | Qué hace |
|---|---|
| Reservas recibidas | Lista con filtros por estado y fecha. Al abrir una: aceptar, cancelar (con motivo, 100 % de devolución), "el viajero no llegó", registrar la devolución con su comprobante, evaluar al viajero |
| Calendario | Un mes por cabaña o actividad. Cada día dice **Libre**, **Reservado** o **Cerrado**, con color y con texto |
| Cerrar fechas | Cerrar días de una cabaña o actividad con un motivo, y volver a abrirlos. No deja cerrar días que ya tienen reservas |

Cada acción deja un aviso al viajero y una fila en el historial.

---

## 12. Evaluaciones

**El viajero evalúa** (regla 22): solo una reserva **aceptada** cuyo servicio ya terminó, hasta la fecha límite
(30 días, configurable). En "Mis reservas" aparece un aviso con tres botones: Evaluar, Recordarme en 3 días y No, gracias.

El formulario sigue el orden de Catalina: **estrellas generales** (obligatorio) → **criterios** (opcionales) → texto.

**Catalina revisa** (Panel → Evaluaciones): publica o no publica (con motivo). Solo las publicadas se ven en la ficha
y cuentan para el promedio (regla 31: se trunca a un decimal).

**La pyme responde** públicamente a una evaluación publicada. Su respuesta también la revisa Catalina (regla 24).

**La pyme evalúa al viajero** (solo lo ve BioTour).

---

## 13. Sanciones y volver a publicarse

En Panel → Lugares, Catalina puede **sancionar** un lugar con un motivo y, si quiere, una fecha de fin:

| Tipo | El lugar queda |
|---|---|
| Penalización | Bajado por penalización |
| Baja calificación | Suspendido por calificación |
| Falta de pago | Suspendido por falta de pago |

El lugar deja de verse y la pyme recibe un aviso. Las reservas ya aceptadas se cumplen.

La pyme puede **pedir volver a publicarse** desde su paso 5, al menos **30 días** después (antes, solo si cree que
fue un error). Catalina responde en **10 días hábiles**. Si aprueba, el lugar vuelve con **90 días de seguimiento**.

Si la sanción tenía fecha de fin, termina sola.

### Regla 6: suspensión automática por calificación

El promedio se mide **por emprendedor**: junta las evaluaciones publicadas de **todos** sus lugares
(confirmado el 21 de diciembre). Se revisa cada vez que Catalina publica una evaluación (`gestion/calificacion.py`).

| Promedio de la pyme | Qué pasa |
|---|---|
| Bajo 3,0 y con 5 o más evaluaciones | Se suspende **sola, de inmediato** (términos para prestadores, punto 16.1). Todos sus lugares quedan "Suspendido por calificación", con su sanción, se apaga la renovación del plan y se avisa a la pyme y a Catalina |
| Desde 3,0 hasta antes de 3,5 | No se suspende. Catalina recibe un aviso y la pyme aparece en "Para hacer hoy" para que ella decida |
| Con menos de 5 evaluaciones | Nunca se suspende solo por el promedio (punto 16.2) |

El 3,5 se cambia en el `.env` (`BIOTOUR_CALIFICACION_AVISO`). El promedio se trunca a un decimal (regla 31).
Si Catalina levanta una sanción por calificación, no se vuelve a aplicar sola hasta que se publique otra evaluación.

---

## 14. Lo que pasa solo (tareas programadas)

`config/tareas.py`. Mientras alguien usa la página, como máximo cada 5 minutos:

- Las reservas que esperaban el comprobante y se les pasó el plazo **se cancelan** y liberan las fechas.
- Las cuentas cuya suspensión terminó **se reactivan**.
- Los lugares cuya sanción terminó **vuelven a publicarse**.

También se puede correr a mano: `python manage.py actualizar_programados`.
Las cuotas de los planes se renuevan con `python manage.py actualizar_suscripciones`.

---

## 15. Las reglas de negocio más importantes

Las reglas numeradas están en `docs/base_de_datos/biotour_bd_v11.dbml`. Las más preguntadas:

| Regla | En palabras |
|---|---|
| 1 | Nunca se borran cuentas, lugares, cabañas, actividades, reservas ni evaluaciones: se cambia su estado |
| 2 | Toda acción que afecta a otra persona lleva motivo y queda en el historial |
| 4 | Un lugar se ve solo si está publicado, la cuenta está activa, el plan vigente y sin cuota en revisión |
| 7 | Prueba gratis, cuota mensual, días de gracia y suspensión por falta de pago |
| 9 | Un servicio incluido tiene precio 0; uno pagado tiene precio mayor que 0 |
| 10 | La actividad termina dentro de su horario |
| 16 | Requisitos tributarios para recibir reservas |
| 17 | Solo publicidad: sin reservas, sin evaluaciones, nunca "Nuevo en BioTour" |
| 20 | No hay dos reservas que se crucen, ni se supera la capacidad, ni se reserva sobre fechas cerradas |
| 21 | Devolución según la política congelada; si cancela la pyme, 100 % |
| 22 | Solo se evalúa una reserva aceptada y terminada |
| 23 | Para recibir reservas: política y medio de pago |
| 24 | La respuesta de la pyme se revisa antes de publicarse |
| 25 | Una política ya usada no cambia sus tramos: se crea otra |
| 26 a 28 | Voucher, "no es documento tributario" y código `BT-` |
| 34 | La administradora no ve reservas, comprobantes ni cuentas bancarias |

---

## 16. La base de datos

- El diseño vigente es la **versión 11**: `docs/base_de_datos/biotour_bd_v11.dbml` (se abre en dbdiagram.io).
- Las tablas se crean con las **migraciones** de cada app (`*/migrations/`), con `python manage.py migrate`.
- Cada modelo indica su tabla con `db_table` (por ejemplo, `Reserva` → `reservas`) para que los nombres calcen con el diseño.
- Muchas reglas también las revisa la base con **restricciones** (`CheckConstraint`, `UniqueConstraint`). Por ejemplo, una reserva es de una cabaña **o** de una actividad, nunca de las dos.
- Los cambios hechos al unir los dos proyectos están en `docs/UNION.md`.

---

## 17. Diseño y accesibilidad

- El diseño es el del equipo (`biotour_claro.html`, `biotour_oscuro.html`, `panel_administradora.html`). Está explicado en `docs/DESIGN.md`.
- CSS: `static/css/diseno.css` (copiado del prototipo) y `static/css/ajustes.css` (correcciones y lo que necesita Django). Panel: `panel.css` y `panel_ajustes.css`.
- Botones **Letra más grande** y **Modo oscuro** en todas las páginas; la elección se recuerda.
- Formularios con etiqueta visible, ayuda debajo y errores en palabras simples (`templates/includes/campo.html`).
- Antes de algo que no se deshace, la página pregunta (`data-confirmar`).
- En el celular: barra de arriba con menú y barra de abajo con Inicio, Explorar y Mi cuenta.

---

## 18. Pruebas y revisión de datos

| Comando | Qué hace |
|---|---|
| `python manage.py test` | Corre las pruebas automáticas (todas deben decir OK) |
| `python manage.py cargar_muchos_datos` | Carga muchos datos inventados con nombres chilenos (o doble clic en `cargar_muchos_datos.bat`) |
| `python manage.py revisar_datos` | Revisa que lo guardado en la base cumpla las reglas (reservas que se cruzan, lugares con reservas sin política, evaluaciones de reservas no terminadas, etc.) |
| `python docs/herramientas/revisar_diseno.py` | Toma capturas de las páginas en computador y celular, en tema claro y oscuro |

Las pruebas están en cada app, en los archivos `tests*.py`. Por ejemplo, `reservas/tests_flujo.py` recorre una
reserva completa: reservar → subir comprobante → aceptar → voucher → evaluar → publicar.

---

## 19. Lo que queda para después

| Tema | Estado |
|---|---|
| Días para evaluar (30) | Vienen de los términos para viajeros (punto 23.1). El equipo prefiere una o dos semanas: si se cambia, hay que cambiar también los términos. Está en el `.env` |
| Horas para subir el comprobante (24) | Decidido: 24 horas. Catalina lo cambia en Panel → Pymes → Reservas y publicidad, junto con la tasa de IVA |
| Descuento de campaña y cupón | Decidido: no deberían toparse; si se topan, se usa el mayor y nunca se suman. El descuento lo asume la pyme, por eso nada se descuenta sin su aceptación (Mis lugares → Campañas y cupones) |
| Pago de reservas con Mercado Pago | Funciona en modo demo y en el ambiente de prueba (ver `docs/equipo_b/MERCADO_PAGO_RESERVAS.md`). Para cobrar de verdad falta conectar la cuenta de Mercado Pago de cada pyme y el reembolso por la API (fase 2) |
| Sincronizar con Google Calendar (mejora futura) | No está hecho. Necesita un proyecto en Google Cloud, permiso de Google y la página publicada en internet |
| Contacto y redes de BioTour | Faltan los datos reales. Catalina los escribe en Panel → Datos de BioTour y se ven en el pie de todas las páginas |
| Calificación de Google en la ficha | Viene de los datos de ejemplo; sincronizarla es de la fase 2 |

---

## 20. Preguntas de repaso

1. ¿Por qué el total de una reserva se calcula en el servidor y no en el navegador?
2. ¿Qué significa que la política de cancelación quede "congelada" al reservar? ¿Qué problema evita?
3. Un lugar está publicado pero no aparece en la búsqueda. Nombra tres razones posibles (regla 4).
4. ¿Qué diferencia hay entre "espacio completo" y "por cupos" al revisar la disponibilidad?
5. ¿Por qué la administradora no puede ver las reservas (regla 34)?
6. ¿Qué pasa con una reserva si el viajero no sube el comprobante a tiempo? ¿Quién la cancela?
7. ¿Qué cuatro cosas revisa la página antes de dejar que un lugar reciba reservas?
8. ¿Por qué no hay botones de "borrar" en el panel? ¿Cómo se esconde algo?
9. ¿Qué hace `crear_aviso` y quién lo usa?
10. ¿Cómo se sabe quién aprobó una postulación y cuándo?
11. Si Catalina quiere cambiar la política "Flexible" que ya se usó, ¿qué debe hacer y por qué?
12. ¿Qué revisa `python manage.py revisar_datos`?
