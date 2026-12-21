"""Modelos de la app portal (base de datos v6).

lugares_favoritos queda para después, porque apunta a lugares_turisticos,
que es del equipo aliado.
"""
from django.db import models


class CategoriaDelViajero(models.Model):
    """Gustos del viajero, para mostrarle primero lo que calza con ellos."""

    id_categoria_del_viajero = models.AutoField(primary_key=True)
    viajero = models.ForeignKey(
        "cuentas.Viajero",
        on_delete=models.CASCADE,
        db_column="id_viajero",
        related_name="categorias_preferidas",
    )
    categoria = models.ForeignKey(
        "catalogos.Categoria", on_delete=models.PROTECT, db_column="id_categoria"
    )

    class Meta:
        db_table = "categorias_del_viajero"
        verbose_name = "categoría del viajero"
        verbose_name_plural = "categorías del viajero"
        constraints = [
            models.UniqueConstraint(
                fields=["viajero", "categoria"], name="categoria_unica_por_viajero"
            ),
        ]

    def __str__(self):
        return f"{self.viajero} · {self.categoria}"
