"""Función para dejar una acción en el historial."""
from .models import HistorialDeAccion


def registrar_accion(usuario, accion, fila, seccion="", motivo=""):
    """Guarda quién hizo qué, sobre qué fila de qué tabla, y por qué.

    Ejemplo:
        registrar_accion(request.user, "aprobó la postulación", emprendedor,
                         seccion="Postulaciones de pymes")
    """
    return HistorialDeAccion.objects.create(
        usuario_que_actuo=usuario,
        accion_realizada=accion,
        seccion_panel=seccion,
        tabla_afectada=fila._meta.db_table,  # Ej.: "emprendedores"
        id_fila_afectada=fila.pk,
        detalle_motivo=motivo,
    )
