from .models import HistorialDeAccion


def registrar_accion(usuario, accion, fila, seccion="", motivo=""):
    return HistorialDeAccion.objects.create(
        usuario_que_actuo=usuario,
        accion_realizada=accion,
        seccion_panel=seccion,
        tabla_afectada=fila._meta.db_table,
        id_fila_afectada=fila.pk,
        detalle_motivo=motivo,
    )
