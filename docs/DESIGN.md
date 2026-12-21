# DESIGN.md · BioTour

Formato de la colección awesome-design-md. Describe el diseño que propuso el equipo en
`biotour_claro.html`, `biotour_oscuro.html` y `panel_administradora.html`, tal como quedó aplicado
en Django. Sirve para que cualquier página nueva (del equipo o del equipo B) se vea igual que el resto.

Dónde está cada cosa

| Archivo | Qué tiene |
|---|---|
| `static/css/diseno.css` | El CSS del prototipo del portal, copiado tal cual (tema claro y oscuro) |
| `static/css/ajustes.css` | Las correcciones mínimas y lo que Django necesita (mensajes, errores de formularios, tablas) |
| `static/css/panel.css` | El CSS del prototipo del panel de la administradora, copiado tal cual |
| `static/css/panel_ajustes.css` | Lo mínimo que el panel necesita para los formularios de Django |
| `static/js/biotour.js` | El comportamiento del prototipo del portal (íconos, dibujos de paisaje, carruseles, menú del celular, modo oscuro, letra grande) |
| `static/js/panel.js` | El comportamiento del prototipo del panel (grupos del menú, menú del celular, modo oscuro) |
| `static/img/logo-*.png` | Los logos que venían dentro de los archivos del diseño |

## 1. Tema visual y ambiente

Naturaleza del Biobío, cálido y tranquilo. Portada con paisaje de montaña, verde bosque profundo y
naranjo atardecer. Pensado para personas mayores, con letra grande, botones amplios y animaciones suaves.
El portal habla como BioTour. El panel es sobrio, claro y ordenado, para trabajar muchas horas.

## 2. Colores y su uso

### Portal, tema claro (el que se abre siempre)

| Variable | Color | Uso |
|---|---|---|
| `--bg` | #F5F7F0 | Fondo crema verdoso |
| `--surface` | #FFFFFF | Tarjetas, buscador, formularios |
| `--surface-2` | #EAF0E4 | Fondos suaves |
| `--line` | #D3DDCB | Bordes |
| `--fg` | #1C2A1D | Texto principal |
| `--muted` | #56654F | Texto secundario |
| `--accent` | #E38B22 | Naranjo, botones principales ("Buscar", "Reservar") |
| `--deep` | #2C4A2E | Verde bosque, cabecera al bajar y pie de página |
| `--tacc` | #436E44 | Verde de los títulos de sección |

### Portal, tema oscuro (botón "Modo oscuro")

| Variable | Color | Uso |
|---|---|---|
| `--bg` | #0F1A11 | Fondo |
| `--surface` | #16241A | Tarjetas |
| `--fg` | #EEF2EA | Texto principal |
| `--muted` | #A9B8A5 | Texto secundario |
| `--accent` | #EF9B2D | Naranjo de botones |
| `--tacc` | #DCCF5C | Mostaza de los títulos |
| `--foot` | #122016 | Pie de página |

### Panel de la administradora

| Variable | Claro | Oscuro | Uso |
|---|---|---|---|
| `--bg` | #F6F7F5 | #111513 | Fondo |
| `--surface` | #FFFFFF | #171C19 | Tarjetas, tablas, barra lateral |
| `--fg` | #1C2420 | #E5E9E5 | Texto |
| `--muted` | #5E6A62 | #9BA69E | Texto secundario |
| `--brand` | #2C4A2E | #9CCB9E | Logo y sección activa |
| `--accent` | #36643A | #7DB881 | Botón principal |
| `--ok`, `--warn`, `--bad` | verde, ámbar, rojo | versiones suaves | Estados (punto de color antes del texto) |

## 3. Tipografía

| Dónde | Letra | Uso |
|---|---|---|
| Portal, títulos | Montserrat (700 a 800) | "Descubre el Biobío", títulos de sección, nombre del lugar |
| Portal, texto | Lora | Párrafos, menú, botones, formularios |
| Panel | Inter (400 a 700) | Todo el panel |

Los títulos de sección van centrados y en verde (`--tacc`). Sin mayúsculas forzadas (ver sección 7).

## 4. Componentes

| Componente | Clase | Cómo se ve |
|---|---|---|
| Cabecera | `.hdr .barra` | Una sola línea verde bosque: logo, menú y a la derecha "Letra más grande", "Modo oscuro" y la cuenta (menú desplegable con el nombre) |
| Portada | `.hero-b`, `#hzHero` | Banners de la administradora como diapositivas. Si no hay, el dibujo de paisaje |
| Buscador | `.srch .sbar` | Barra blanca redondeada con "¿Qué te gustaría hacer?", "¿Dónde?", fechas, "¿Cuántos?" y botón naranjo |
| Categorías | `.cats-ph`, `a.cph` | Círculos con dibujo de paisaje y el nombre abajo |
| Tarjeta de lugar | `a.c-dk` | Foto arriba, nombre en naranjo, comuna y precio "desde", evaluación o "Nuevo en BioTour", "Ver más +" |
| Pestañas | `.dtabs` | Todos, Alojamientos, Actividades, Campings, con barra naranja bajo la elegida |
| Ficha del lugar | `.ficha` | Galería, datos, opciones con precio, adicionales, política de cancelación, evaluaciones y caja de precio |
| Formularios | `.box .field` | Caja blanca, etiqueta arriba, ayuda abajo, error en rojo con el texto del problema |
| Pie | `.sfoot.v-verde` | Verde bosque con montañas dibujadas, Explora y Contacto (teléfono y WhatsApp) |
| Celular | `.mtop`, `#drawer`, `#tabbar` | Barra con menú y perfil arriba, barra Inicio, Explorar y Perfil abajo |
| Panel | `.app .side .main` | Barra lateral verde suave con grupos Pymes, Contenido del portal y Cuentas y control. La sección abierta en verde con letra blanca. Tablas `.t` con la fila entera tocable y un botón "Ver" visible (también en el celular) |
| Panel del emprendedor | `.emp-menu`, `.pasos-ficha` | Menú de pestañas (Mis lugares, Reservas recibidas, Calendario, Cerrar fechas, Evaluaciones, Mi plan) y los 5 pasos de la ficha con un ✓ en los listos |
| Reserva | `.pasos`, `.cuenta-t`, `.voucher` | Pasos 1 a 3, tabla de la cuenta con el total, voucher que se imprime solo |

Si no hay foto, `biotour.js` dibuja un paisaje (`data-pal` elige los colores). Cuando la pyme sube
fotos, se ve la foto real.

## 5. Distribución

Contenido centrado con márgenes amplios. Secciones separadas por mucho aire. En el portal, tarjetas en
grilla de 3 columnas en computador y 1 en celular. En el panel, encabezado de página (`.ph`), filtros
(`.tools`) y una tabla o dos columnas (`.grid2`) con la columna de acciones a la derecha.

## 6. Profundidad

Sombras suaves en tarjetas y buscador (`--shadow`). En tema oscuro la sombra es más marcada.
El panel casi no usa sombras, solo bordes.

## 7. Qué se corrigió (mínimo) para que no parezca hecho con IA

Solo esto se cambió del diseño del equipo, en `static/css/ajustes.css`.

| Antes | Ahora | Por qué |
|---|---|---|
| Títulos de sección, portada, botones, pestañas, etiquetas de comuna, "Ver más" y títulos del pie en MAYÚSCULAS con letras separadas | Mayúscula solo al inicio | Las mayúsculas espaciadas en todo son una marca típica de páginas generadas, y cuestan más de leer |
| Títulos del pie en letra de máquina de escribir | Misma letra del resto | Igual que lo anterior |
| "Volver al inicio" y "Ver todos" en naranjo sobre fondo claro | En verde en el tema claro | El naranjo sobre crema se leía poco |
| Textos de ejemplo del prototipo y nombres de personas | Datos reales de la base y la voz de BioTour | Nada inventado en pantalla |
| Dibujos de paisaje en todas las tarjetas | Foto real cuando la pyme la sube | Las fotos reales dan confianza |
| Cabecera de dos filas transparente sobre la foto (20 dic) | Una sola línea con fondo verde | Los colores no se distinguían y el mensaje de bienvenida quedaba encima |
| Panel todo blanco, la flecha para entrar casi no se veía (20 dic) | Barra lateral verde suave, botón "Ver" en cada fila, títulos de tarjeta con fondo | No se sabía dónde apretar |
| Campos que se estiraban al lado de un campo con ayuda (20 dic) | Cada campo con su propio alto | Apellido materno y repetir contraseña se veían enormes |

Lo que no se pasó del prototipo, porque el sistema todavía no lo tiene: el calendario de disponibilidad,
los filtros de precio en la búsqueda y los íconos de redes sociales (no hay enlaces reales).

## 8. Celular

Bajo 860 px desaparece la cabecera de computador y aparecen la barra de arriba (menú y perfil) y la
barra de abajo. Nada debe salirse del ancho de la pantalla. En el panel, la barra lateral se abre con
el botón de menú.

## 9. Para hacer una página nueva

1. Extender `base.html` (portal) o `panel/base_panel.html` (panel).
2. En el portal, usar `.pag` con `h1` y `.bajada`, y cajas `.box`. Para formularios, `{% include "includes/formulario.html" %}`.
3. En el panel, usar `.ph`, `.card` con `.hd` y `.bd`, tablas `.tw table.t` con `data-l` en cada celda, y `{% include "includes/formulario_panel.html" %}`.
4. Colores siempre con las variables (`var(--accent)`), nunca escritos a mano, para que el modo oscuro funcione.
5. Revisar con `python docs/herramientas/revisar_diseno.py`.
