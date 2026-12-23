# Guía del equipo B · Reservas de viajeros y emprendedores

El equipo B tiene 4 integrantes. Cada uno es dueño de una parte, pero todos trabajan sobre la **misma base**:
el modelo 9.5 (ya creado), la plantilla `base.html` y el CSS accesible.

> **Estado al 20 de diciembre.** Las tareas de los 4 integrantes ya quedaron hechas (sin la fase 2: cobro de Mercado Pago
> a la pyme y Google Calendar). Cada uno revisa su parte, la prueba en el navegador (GUIA_EJECUCION.md, Bloque 6)
> y corrige lo que encuentre. Dónde quedó cada cosa:
>
> | Integrante | Archivos | Pruebas |
> |---|---|---|
> | 1 · Cuentas | `cuentas/views.py` (mi_perfil, mis_avisos, verificar_correo, cerrar_cuenta), `cuentas/avisos.py` (crear_aviso), `cuentas/verificacion.py`, `templates/registration/olvide_*` y `cambiar_contrasena.html` | `cuentas/tests_perfil.py` |
> | 2 · Ficha | `fichas/forms.py`, `fichas/views.py` (pasos 1 a 5, fotos, publicar), `fichas/templates/fichas/` | `fichas/tests_panel.py` |
> | 3 · Reserva | `reservas/reglas.py` (las 4 reglas), `reservas/forms.py`, `reservas/servicios.py`, `reservas/views.py` (3 pasos, detalle y voucher, comprobante, cancelar) | `reservas/tests.py`, `reservas/tests_flujo.py` |
> | 4 · Recibidas y evaluaciones | `fichas/views.py` (reservas recibidas, cerrar fechas, calendario, evaluaciones), `reservas/views.py` (evaluar), `panel/views_evaluaciones.py` | `reservas/tests_flujo.py`, `fichas/tests_panel.py` |
>
> Además: "Mis favoritos" (lo promete el registro) y la página "Ofertas".
> Las 24 horas para subir el comprobante y la tasa de IVA se cambian en Panel › Pymes › Reservas y publicidad. Los días para evaluar (30) vienen de los términos para viajeros y están en el `.env`.
> Regla 6 hecha (21 dic): el promedio es por emprendedor. Bajo 3,0 con 5 o más evaluaciones se suspende solo; cerca de 3,0 se avisa a Catalina (`gestion/calificacion.py`).

## Qué ya está hecho (punto de partida)

- Las 46 tablas del modelo 9.5 como modelos de Django, con sus restricciones.
- Datos iniciales de Catalina: 14 comunas, tipos de servicio, comodidades, categorías, los 3 planes, las 3 políticas con sus tramos y los 5 criterios.
- `python manage.py cargar_demo`: lugares, cabañas, actividades, adicionales con compatibilidad, fotos, reservas y evaluaciones de ejemplo.
- Ingresar, salir y registro de viajeros con la tabla `usuarios` (cada rol va a su pantalla).
- Portal básico: portada, búsqueda y ficha del lugar con botones "Reservar" (lo reemplaza el equipo A).
- Gestión básica en `/gestion/` (lo reemplaza el equipo A).
- Pantallas de partida de cada integrante, con un recuadro amarillo que dice qué falta.
- `reservas/reglas.py` con reglas listas (devoluciones por tramos, adicionales) y reglas por hacer, cada una con su prueba.

---

## Integrante 1 · Cuentas, acceso y base común

**Carpeta:** `cuentas/` · también cuida `templates/base.html`, `static/css/biotour.css` y los modelos.

Tareas:
1. **"Crear mi contraseña" para el emprendedor aprobado.** Cuando la administradora aprueba una postulación, se crea su `Usuario` sin contraseña. Enviarle un enlace con token (usar `PasswordResetTokenGenerator` de Django) para que cree la suya. En desarrollo, los correos se muestran en la consola (`EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'`).
2. **"Olvidé mi contraseña"** con las vistas de Django (`PasswordResetView` y siguientes), con plantillas propias en español y letra grande.
3. **"Mis datos"** del viajero: editar nombre, apellidos y teléfono. El correo no se cambia aquí.
4. **Cerrar mi cuenta** (términos para viajeros, punto 32): `estado_cuenta = cerrada_por_usuario`. No se borra nada.
5. **Verificar el correo** al registrarse (`correo_verificado`, `fecha_hora_verificacion_correo`).
6. **Aceptación de términos:** si hay una versión nueva con `pedir_nueva_aceptacion`, mostrar un aviso al ingresar hasta que la acepte.
7. **Avisos** (tabla `avisos`): una sección "Mis avisos" con los no leídos, y una función `crear_aviso(usuario, tipo, mensaje, reserva=None, lugar=None)` que usen los demás.

También es **el encargado del modelo**: cualquier cambio en un `models.py` pasa por él y se acuerda con el equipo A (ver "Reglas del equipo").

## Integrante 2 · Ficha del emprendedor

**Carpeta:** `fichas/` (vistas del panel: lugar, unidades, actividades, servicios y fotos).

Tareas:
1. **Crear y editar la ficha en 5 pasos.** Reutilizar los textos y la idea de `docs/prototipo/templates/emprendimiento_registro.html`, pero con formularios de Django (`ModelForm` e `inlineformset_factory`), no leyendo `request.POST` campo por campo.
   - Paso 1: datos del lugar (nombre, descripción, comuna, sector, dirección, teléfono, WhatsApp, categorías, punto en el mapa para la latitud y la longitud).
   - Paso 2: unidades (cabañas, domos, espacios), con su tipo de ocupación, capacidad, precio y horas de ingreso y salida.
   - Paso 3: actividades, con duración, horario de operación, requisitos y condiciones de seguridad.
   - Paso 4: servicios complementarios. Por cada adicional, casillas con las cabañas y actividades donde se ofrece (tabla `servicios_complementarios_compatibles`). Sin casillas marcadas = vale para todo el lugar.
   - Paso 5: política de cancelación (mostrar los tramos en palabras con `{{ tramo|texto_tramo }}`), datos bancarios y publicar.
2. **Fotos subidas desde el celular o el computador** (`archivo_foto`), no enlaces. Elegir la foto principal (`orden_en_galeria = 0`).
3. **Activar y pausar** unidades, actividades y servicios sin borrarlos (regla 1).
4. **Publicar o pausar el lugar** (`borrador`, `publicado`, `pausado_por_pyme`). Antes de habilitar reservas, revisar la regla 16 (`emprendedor.puede_tener_reservas`) y la regla 23 (política y un medio de pago).
5. Pruebas en `fichas/tests.py` para cada formulario: datos correctos, datos incorrectos y la compatibilidad de adicionales.

## Integrante 3 · Reserva del viajero

**Carpeta:** `reservas/` (crear la reserva, pagarla, verla, cancelarla).

Tareas:
1. **Terminar las reglas** de `reservas/reglas.py` marcadas "POR HACER" (`unidad_disponible`, `cupos_disponibles_actividad`, `hora_dentro_del_horario`, `calcular_total`) y quitar el `@skip` de sus pruebas en `reservas/tests.py`.
2. **Formulario de reserva** en 3 pasos (fechas y personas → adicionales → revisar y pagar):
   - Unidad: fecha de llegada, fecha de salida, adultos y niños.
   - Actividad: día, y la hora de inicio elegida de una **lista de horas válidas** (no un campo de hora libre), adultos y niños.
   - Adicionales compatibles con casillas: `lugar.servicios_para(unidad=..., solo_pagados=True)`.
   - El total se calcula **en el servidor**. El JavaScript solo puede mostrar una vista previa.
3. **Guardar la reserva** con los datos congelados: `politica_cancelacion_al_reservar`, `hora_ingreso_reserva`, `hora_salida_reserva`, `hora_fin_actividad`, y el precio unitario y el subtotal de cada adicional.
4. **Pago por transferencia:** mostrar los datos bancarios y subir el comprobante (`esperando_pago` → `pendiente_confirmacion`).
5. **Detalle y voucher** (reglas 26 a 28): con `codigo_reserva` (nunca `id_reserva`), imprimible, con la frase "Este voucher no es un documento tributario". Solo lo ven el viajero, la pyme dueña y la administradora.
6. **Cancelar como viajero**, con confirmación y el monto de devolución calculado con `reglas.devolucion_por_cancelacion`.
7. **Fase 2:** pago con Mercado Pago (cobro hacia la cuenta de la pyme, aviso automático o *webhook*, `id_pago_mercado_pago`).

## Integrante 4 · Reservas recibidas, calendario y evaluaciones

**Carpetas:** `fichas/` (reservas recibidas, bloqueos, calendario) y `reservas/` (evaluaciones).

Tareas:
1. **Reservas recibidas** en el panel del emprendedor: lista con filtros por estado y por fecha; aceptar, cancelar con motivo (la pyme devuelve el 100 %), marcar "no se presentó" y registrar la devolución con su comprobante. Cada cambio deja un aviso al viajero (función de avisos del Integrante 1).
2. **Cerrar fechas** (`fechas_bloqueadas`) de una unidad o de una actividad, con motivo, y volver a abrirlas.
3. **Calendario mensual** simple (una tabla HTML por mes) por unidad y actividad: reservado, bloqueado o libre, con colores **y** texto (no solo color).
4. **Evaluar la visita** (puntos 4 y 7 de Catalina): el aviso después de la estadía (`pendiente`, `recordar_luego`, `descartado`, `respondido`, hasta `fecha_limite_evaluacion`) y el formulario en el orden de Catalina: estrellas generales (obligatorio) → 5 criterios (opcionales) → texto. Queda `por_revisar`. Reutilizar el pop-up de `docs/prototipo/templates/reservas.html`.
5. **El emprendedor evalúa al viajero** (`emprendedor_a_viajero`) y **responde públicamente** a una evaluación (`estado_respuesta_emprendedor = por_revisar`).
6. **Fase 2:** sincronización con Google Calendar (reservas como eventos y eventos de Google como bloqueos).

---

## Reglas del equipo

### Accesibilidad (personas mayores)
Antes de entregar una pantalla, revísala con esta lista:
- [ ] Usa `{% extends "base.html" %}` y las clases de `biotour.css` (no estilos propios dentro de la página).
- [ ] Letra de al menos 16 px; los tamaños en `rem`. Prueba con el botón "Letra más grande".
- [ ] Cada campo con su etiqueta visible: `{% include "includes/campo.html" with campo=form.x %}`.
- [ ] Botones de al menos 48 px de alto, con texto (no solo un ícono).
- [ ] Errores en palabras simples, que digan cómo corregir. Nada de mensajes técnicos.
- [ ] Una acción principal por pantalla. Si hay muchos datos, pasos numerados ("Paso 2 de 3").
- [ ] Antes de algo que no se deshace (cancelar, rechazar), confirmar: `<form data-confirmar="¿Seguro que...?">`.
- [ ] Montos con `{{ valor|pesos }}`, notas con `{{ promedio|nota }}` y fechas en palabras: `{{ fecha|date:"l j \d\e F" }}`.
- [ ] Probada en el celular (ancho de 390 px) y solo con el teclado (Tab y Enter).

### Datos y reglas
- Nunca se borran cuentas, lugares, unidades, actividades, reservas ni evaluaciones: se cambia su estado (regla 1).
- Toda acción que afecta a otra persona lleva motivo y queda en `HistorialDeAcciones.registrar(...)` (regla 2).
- Los montos se calculan en el servidor. Nunca se usa un precio que venga del navegador.
- Las vistas revisan el rol con `@solo_viajeros` o `@solo_emprendedores`, y que la fila sea de esa persona (un emprendedor solo ve sus lugares y sus reservas).

### Git
- La rama `main` siempre funciona. Cada uno trabaja en su rama: `integrante1/crear-contrasena`, `integrante3/formulario-reserva`, etc.
- Antes de unir a `main`: `python manage.py test` sin errores y revisión de otro integrante (*pull request*).
- **Modelos:** nadie cambia un `models.py` sin avisar al Integrante 1. Si se aprueba, se crea **una** migración y se sube sola, antes que el resto del trabajo. Si dos migraciones chocan: `python manage.py makemigrations --merge`.
- Nunca subir `.env`, `media/` ni la carpeta `venv/`.

### Con el equipo A
- Los dos equipos usan **los mismos modelos y migraciones** (apps `catalogos`, `cuentas`, `fichas`, `reservas` y `gestion`). La base del equipo B se llama `biotour` y la del equipo A `biotour2`, pero ambas se crean con `python manage.py migrate` desde estos mismos archivos.
- Nombres de URL acordados, que no se cambian: `portal:inicio`, `portal:buscar`, `portal:ficha_lugar`, `portal:postula`, `cuentas:ingresar`, `reservas:nueva_unidad`, `reservas:nueva_actividad`, `reservas:mis_reservas` y `fichas:panel`.
- Cuando el equipo A entregue su portal y su gestión, reemplazan las apps `portal` y `/gestion/` sin tocar lo del equipo B.

## Orden sugerido

1. **Todos:** instalar el proyecto, cargar la demostración y recorrer las pantallas con las cuentas de prueba.
2. **Primero:** Integrante 3 con las reglas y el formulario de reserva; Integrante 2 con los pasos 1 y 2 de la ficha; Integrante 1 con "Crear mi contraseña" y la función de avisos; Integrante 4 con las reservas recibidas y los bloqueos.
3. **Después:** voucher y cancelación (3), adicionales y fotos (2), evaluaciones y calendario (4), mis datos y términos (1).
4. **Al final:** Mercado Pago (3), Google Calendar (4), una revisión de accesibilidad entre todos y unir el trabajo con el equipo A.
