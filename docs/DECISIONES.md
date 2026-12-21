# Decisiones técnicas del proyecto

Diferencias entre el código y la base de datos v6, y por qué.

## 1. Tablas de pareja con una columna id

En la v6, `tipos_servicio_del_emprendedor`, `comodidades_del_emprendedor` y `categorias_del_viajero` no tienen una columna id propia. La clave es la pareja, por ejemplo (emprendedor, tipo de servicio).

En el código les agregamos una columna id simple (`id_tipo_servicio_del_emprendedor`, `id_comodidad_del_emprendedor`, `id_categoria_del_viajero`), y la pareja quedó como única. Django trabaja mucho mejor así, sobre todo en el administrador. El resultado es el mismo, porque la misma pareja no se puede repetir.

## 2. Cuenta sin contraseña

La v6 dice que la contraseña queda vacía en la cuenta recién creada de un emprendedor. En el código se guarda una "contraseña no utilizable", que es la forma que tiene Django de decir "esta cuenta todavía no tiene contraseña". Con ella no se puede iniciar sesión.

## 3. Opciones fijas (Enum)

Los Enum de la v6 se guardan en MySQL como texto (`varchar`), y Django controla que solo se usen las opciones permitidas. Están en `cuentas/opciones.py` y en `listas/models.py`.

## 4. Inicio de sesión provisorio

Usamos el inicio de sesión que trae Django (`/cuentas/ingresar/`). Cuando el equipo aliado entregue el suyo, se reemplaza.

## 5. Tablas que todavía no están

Por acuerdo del grupo, no se usan las tablas del equipo aliado. Por eso quedan para después las nuestras que apuntan a ellas:

- `lugares_favoritos`, `sanciones_de_lugar`, `lugares_en_campana`, porque apuntan a `lugares_turisticos`. Por eso una campaña todavía no tiene lugares;
- `evaluaciones`, porque apunta a `reservas`;
- `cupones`, porque apunta a `unidades_reservables`;
- `avisos`, porque apunta a `lugares_turisticos` y a `reservas`;
- las que dependen de las anteriores, como `calificaciones_por_criterio`.

## 6. Datos de ejemplo

El comando `cargar_datos_ejemplo` carga:

- datos conversados con Catalina o tomados de los términos: la comuna Santa Bárbara, las tres políticas de cancelación con sus tramos y los cinco criterios de evaluación;
- los ejemplos que aparecen en la v6: tipos de servicio, comodidades y categorías. La lista completa está por confirmar;
- datos inventados SOLO como ejemplo: los planes, las personas, los correos `@ejemplo.cl` y los RUT.

## 7. Postulaciones (bloque 2)

- **Orden de los pasos.** Recibida, visita por agendar, visita agendada, visita realizada y aprobada. Se aprueba solo después de la visita (informe, HU-12). Se puede rechazar en cualquier paso antes de aprobar, siempre con motivo.
- **Revisión del SII.** Solo para pymes formalizadas. Se puede hacer en cualquier paso, también después de aprobar. Sin revisión aprobada, la pyme no puede recibir reservas en línea (regla 16).
- **Al aprobar** se crea la cuenta en `usuarios` con rol emprendedor y sin contraseña. Cómo crea su contraseña depende del inicio de sesión del equipo aliado.
- **Mismo correo con dos roles.** Está por definir en la v6. Mientras tanto, si el correo ya tiene una cuenta, no se deja aprobar y se muestra el aviso.
- **Avisos a la pyme.** El medio está por definir (informe, HU-12). Por ahora se usa el correo de Django en modo consola: el correo aparece en la terminal y no se envía.
- **Documentos.** Se aceptan PDF, JPG y PNG de hasta 5 MB (tamaño provisorio). Solo la administradora los puede abrir, desde el panel.
- **Términos para prestadores.** `aceptaciones_terminos` necesita una cuenta, y quien postula todavía no tiene. Falta definir cómo se registra que la pyme aceptó los términos al postular.

## 8. Contenido, términos y cuentas (bloque 3)

- **Sin borrar.** Banners, campañas y anuncios no se borran desde el panel. Para que dejen de verse se desmarca "activo" o se pone una fecha de fin.
- **Fechas.** Banners, anuncios, campañas y términos se muestran según sus fechas al abrir la página, así que no necesitan una tarea automática (regla general 5).
- **Suspensiones.** Las cuentas cuya suspensión ya terminó se reactivan con el comando `python manage.py actualizar_programados`. Para que corra solo hay que programarlo en el servidor donde se publique la página.
- **Suspensión con inicio inmediato.** La v6 permite una fecha de inicio. Por ahora toda suspensión empieza en el momento en que se aplica.
- **Términos.** Una versión publicada no se edita: se sube una versión nueva. Así queda claro qué versión aceptó cada persona. La administradora no acepta términos.
- **Aceptación al registrarse.** Cuando el equipo aliado haga el registro, al crear la cuenta debería guardar la aceptación en `aceptaciones_terminos`. Hay que coordinarlo con ellos.
- **Administradoras.** No se pueden suspender desde el panel, y nadie puede suspender su propia cuenta.
- **Avisos.** Siguen en modo consola, igual que en el bloque 2.

## 9. Planes y pagos (base de datos v11, prototipo del profesor)

- **Origen.** Las reglas de planes, cuotas, órdenes, cambios de plan y Mercado Pago vienen del prototipo del profesor (Guía de integración 0.7.6): `portal/services.py`, `portal/facturacion.py` y `portal/mp.py`. Se adaptaron a nuestras tablas y nombres. Los planes y sus beneficios vienen de la imagen de planes del profesor.
- **Mercado Pago solo cobra los planes.** Modo `demo` (simulación local) o `test` (ambiente de prueba). Nunca se cobra de verdad.
- **Gracia de 5 días**, como dicen los términos para prestadores (el prototipo usa 3). Se cambia en Panel → Configuración de los planes.
- **Postulación sin cuenta.** Se mantiene nuestra postulación sin cuenta, que se crea al aprobar, porque así lo pidió el profesor con `usuarios`. La prueba gratis parte al aprobar, igual que en el prototipo.
- **Crear la contraseña.** PROVISORIO: la cuenta nueva recibe por correo un enlace para crear su contraseña, con la vista que trae Django. Se reemplaza cuando el equipo aliado entregue su inicio de sesión.
- **Términos al postular.** En la base v11 `id_version_terminos_al_postular` es obligatorio. En el código queda opcional, solo para poder cargar pymes de ejemplo; el formulario Postula tu pyme lo exige siempre. Si Catalina no ha publicado términos para prestadores, el formulario no deja postular.
- **Datos de ejemplo.** El comando carga términos de ejemplo (versión 0.1, un PDF de una línea) para que se pueda postular. Catalina debe publicar los reales desde el panel.
- **Sale `incluye_reservas_en_linea`.** Las pymes no formalizadas eligen los mismos planes; lo que les impide reservar es la regla 16, no el plan.
- **BioTour Emprende** todavía no se programa: falta definir qué equipo lo hace.
- **Pago de reservas, cuentas bancarias y comprobantes** son del equipo aliado.
