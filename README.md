# BioTour

Portal turístico de la Provincia del Biobío y panel de la administradora.

**¿Solo quieres verla funcionar?** Lee `COMO_EJECUTAR.md`: doble clic en `iniciar.bat` (Windows) o `bash iniciar.sh` (Mac y Linux), sin MySQL ni GitHub.

**¿Quieres entender cómo funciona?** Lee `MANUAL_DE_ESTUDIO.md`: cada función de la página, sus reglas y dónde está en el código.

Este repositorio es la **versión de referencia** de nuestra parte del proyecto, el portal público y el panel de la administradora. Es privado y solo para nuestro grupo.

## Qué hay aquí

| Carpeta | Para qué |
|---|---|
| `config/` | Configuración general del proyecto Django |
| `cuentas/` | Usuarios, viajeros y emprendedores |
| `catalogos/` | Listas fijas de BioTour (comunas, tipos de servicio, comodidades, categorías, planes, políticas de cancelación, criterios) |
| `postulaciones/` | Lo que la pyme marca y adjunta al postular |
| `portal/` | Páginas públicas y gustos del viajero |
| `panel/` | Panel de la administradora e historial de acciones |
| `contenido/` | Banners, campañas, anuncios y términos y condiciones |
| `pagos/` | Planes, cuotas, pago con Mercado Pago, cambios de plan y videos |
| `fichas/` | Lugares, cabañas, actividades, adicionales y panel "Mi emprendimiento" (equipo B) |
| `reservas/` | Reservas y evaluaciones (equipo B) |
| `gestion/` | Sanciones, reincorporación, cupones y avisos (equipo B) |
| `static/` | CSS (temas claro y oscuro), JS, logo y foto de portada |
| `templates/` | Plantilla base (cabecera, pie, menú del celular). El diseño del equipo está en `static/css/diseno.css` y `static/css/panel.css`, explicado en `docs/DESIGN.md` |
| `docs/` | Base de datos (v11 es la vigente), decisiones técnicas, **UNION.md** (cómo se juntaron los dos proyectos) y **DESIGN.md** (el diseño) |

## Cómo ejecutarlo

Ver **GUIA_EJECUCION.md**.

## Tecnologías

Python 3.13, Django 5.2 LTS, MySQL 8.4, mysqlclient, python-dotenv, Pillow (imágenes) y requests (Mercado Pago).

## Equipo

Victor, Fernando y Benjamín.
