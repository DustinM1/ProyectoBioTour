# Diferencias entre el DBML 9.5 y las tablas que crea Django

Las 46 tablas, sus columnas y sus nombres son los del DBML 9.5. Solo hay estas diferencias técnicas,
que conviene anotar en el DBML (versión 9.6) para que el equipo A use exactamente lo mismo.

## 1. Las tablas de unión tienen su propio id

En el DBML, estas tablas usan una clave primaria doble (por ejemplo `(id_lugar, id_categoria)`).
En Django tienen un `id` propio y una restricción única con las dos columnas, que impide los repetidos igual que antes.
Así funcionan sin problemas con el panel de Django y los formularios.

| Tabla | Clave primaria nueva | Restricción única |
|---|---|---|
| tipos_servicio_del_emprendedor | id_tipo_servicio_del_emprendedor | (id_emprendedor, id_tipo_servicio) |
| comodidades_del_emprendedor | id_comodidad_del_emprendedor | (id_emprendedor, id_comodidad) |
| categorias_del_lugar | id_categoria_del_lugar | (id_lugar, id_categoria) |
| categorias_del_viajero | id_categoria_del_viajero | (id_viajero, id_categoria) |
| lugares_favoritos | id_lugar_favorito | (id_viajero, id_lugar) |
| servicios_complementarios_de_la_reserva | id_servicio_de_la_reserva | (id_reserva, id_servicio_complementario) |
| calificaciones_por_criterio | id_calificacion_por_criterio | (id_evaluacion, id_criterio_evaluacion) |
| lugares_en_campana | id_lugar_en_campana | (id_campana_descuento, id_lugar) |
| aceptaciones_terminos | id_aceptacion_terminos | (id_usuario, id_version_terminos) |

## 2. Contraseña

`usuarios.contrasena_cifrada` guarda el cifrado de Django (PBKDF2). Para el emprendedor recién aprobado que todavía
no crea su contraseña, Django guarda un valor que empieza con `!` (contraseña no utilizable) en vez de dejarlo vacío.

## 3. Tablas propias de Django

Además de las 46 tablas, Django crea las suyas: `django_migrations`, `django_session`, `django_content_type`,
`django_admin_log`, `auth_permission`, `auth_group` y `auth_group_permissions`. No forman parte del modelo de BioTour.

## 4. Listas de opciones y valores por defecto

- Las listas (Enum) se guardan como `varchar` con los mismos valores del DBML (por ejemplo `esperando_pago`).
- Los valores por defecto (`default`) los pone Django al crear la fila. Si alguien inserta filas a mano con SQL,
  debe escribir esos valores, porque MySQL no los completa solo.

## 5. Restricciones que la base revisa sola

Varias reglas del DBML quedaron como restricciones `CHECK` en MySQL (MySQL 8 las respeta). Por ejemplo:
- Una reserva es de una unidad **o** de una actividad, con sus fechas y horas correspondientes (reglas 8 y 12).
- Estrellas entre 1 y 5; capacidad de al menos 1; precios mayores que 0.
- Cada fila de `servicios_complementarios_compatibles` y de `fechas_bloqueadas` tiene exactamente una unidad o una actividad.
- Un servicio complementario es "incluido con precio 0" o "pagado con precio mayor que 0" (regla 9).
- Un lugar con reservas habilitadas tiene política de cancelación (parte de la regla 23).

Las reglas que dependen de varias tablas (disponibilidad, mismo lugar, autor de la evaluación, etc.) se revisan en Django.
