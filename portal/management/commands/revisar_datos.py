"""Comando: python manage.py revisar_datos

Revisa que lo guardado en la base cumpla las reglas de negocio que la base sola no puede revisar.
Si todo está bien, dice "Sin problemas". Si no, lista cada problema con la regla que rompe.
Sirve para estudiar las reglas y para revisar después de probar la página.
"""
import datetime

from django.core.management.base import BaseCommand
from django.db.models import Q, Sum
from django.utils import timezone

from catalogos import opciones
from cuentas.models import Emprendedor, Usuario
from fichas.models import FechaBloqueada, LugarTuristico, ServicioComplementario
from gestion.models import SancionDeLugar
from reservas.models import Evaluacion, Reserva
from reservas.reglas import ESTADOS_QUE_OCUPAN

E = opciones.EstadoReserva


class Command(BaseCommand):
    help = "Revisa que los datos de la base cumplan las reglas de negocio."

    def handle(self, *args, **opciones_cmd):
        problemas = []

        def mal(regla, texto):
            problemas.append(f"[{regla}] {texto}")

        # --- Usuarios
        for u in Usuario.objects.all():
            if u.es_viajero and not hasattr(u, "viajero"):
                mal("cuentas", f"{u} es viajero pero no tiene sus datos de viajero")
            if u.rol_usuario == opciones.RolUsuario.EMPRENDEDOR and not Emprendedor.objects.filter(usuario=u).exists():
                mal("cuentas", f"{u} es emprendedor pero no tiene emprendimiento")

        # --- Lugares
        for lugar in LugarTuristico.objects.select_related("emprendedor"):
            if lugar.reservas_habilitadas:
                if not lugar.politica_cancelacion_id:
                    mal("regla 23", f"{lugar} recibe reservas sin política de cancelación")
                if not lugar.datos_bancarios_completos and not lugar.emprendedor.pago_tarjeta_autorizado:
                    mal("regla 23", f"{lugar} recibe reservas sin medio de pago")
                if not lugar.emprendedor.cumple_requisitos_reservas:
                    mal("regla 16", f"{lugar} recibe reservas, pero su pyme no cumple los requisitos")
            sancionado = lugar.estado_lugar in (
                opciones.EstadoLugar.BAJADO_POR_PENALIZACION, opciones.EstadoLugar.SUSPENDIDO_POR_CALIFICACION,
            )
            if sancionado and not lugar.sanciones.filter(Q(fecha_hora_fin_sancion__isnull=True) | Q(fecha_hora_fin_sancion__gt=timezone.now())).exists():
                mal("sanciones", f"{lugar} está {lugar.get_estado_lugar_display()} sin una sanción vigente")
            if lugar.estado_lugar == opciones.EstadoLugar.PUBLICADO and not lugar.fecha_hora_primera_publicacion:
                mal("lugares", f"{lugar} está publicado sin fecha de primera publicación")

        # --- Regla 9: servicios incluidos con precio 0
        for s in ServicioComplementario.objects.all():
            if not s.es_adicional_pagado and (s.precio_servicio_pesos or s.tipo_cobro_servicio != "incluido"):
                mal("regla 9", f"{s} es incluido pero tiene precio o cobro")

        # --- Reservas
        for r in Reserva.objects.select_related("unidad_reservable", "servicio_recreativo", "lugar"):
            modalidad = r.unidad_reservable or r.servicio_recreativo
            if modalidad.lugar_id != r.lugar_id:
                mal("regla 11", f"{r.codigo_reserva}: la opción no es del lugar de la reserva")
            for a in r.adicionales.select_related("servicio_complementario"):
                if a.servicio_complementario.lugar_id != r.lugar_id:
                    mal("regla 11", f"{r.codigo_reserva}: el adicional {a.servicio_complementario} es de otro lugar")
            suma_adicionales = r.adicionales.aggregate(t=Sum("subtotal_pesos"))["t"] or 0
            if r.descuento_aplicado_pesos > r.precio_total_pesos + r.descuento_aplicado_pesos:
                mal("reglas 3", f"{r.codigo_reserva}: el descuento es mayor que el precio")
            if r.precio_total_pesos + r.descuento_aplicado_pesos < suma_adicionales:
                mal("total", f"{r.codigo_reserva}: el total es menor que la suma de los adicionales")
            if r.estado_reserva == E.CANCELADA and r.porcentaje_devolucion_aplicado is None:
                mal("regla 21", f"{r.codigo_reserva}: cancelada sin porcentaje de devolución")
            if r.estado_reserva == E.PENDIENTE_CONFIRMACION and not r.archivo_comprobante_transferencia and r.fecha_hora_subida_comprobante:
                mal("regla 19", f"{r.codigo_reserva}: dice que subió comprobante pero no hay archivo")
            if r.es_de_actividad and r.hora_fin_actividad <= r.hora_inicio_actividad:
                mal("regla 10", f"{r.codigo_reserva}: la actividad termina antes de empezar")
            if r.total_personas > modalidad.capacidad_personas:
                mal("capacidad", f"{r.codigo_reserva}: {r.total_personas} personas en una opción para {modalidad.capacidad_personas}")

        # --- Regla 20: dos reservas de espacio completo que se cruzan
        completas = Reserva.objects.filter(
            estado_reserva__in=ESTADOS_QUE_OCUPAN, unidad_reservable__tipo_ocupacion=opciones.TipoOcupacion.OCUPACION_COMPLETA,
        ).order_by("unidad_reservable_id", "fecha_llegada")
        anterior = None
        for r in completas:
            if anterior and anterior.unidad_reservable_id == r.unidad_reservable_id and r.fecha_llegada < anterior.fecha_salida:
                mal("regla 20", f"{anterior.codigo_reserva} y {r.codigo_reserva} se cruzan en {r.unidad_reservable}")
            anterior = r
        # Reservas sobre fechas cerradas
        for b in FechaBloqueada.objects.filter(unidad_reservable__isnull=False):
            for r in Reserva.objects.filter(unidad_reservable=b.unidad_reservable, estado_reserva__in=ESTADOS_QUE_OCUPAN,
                                            fecha_llegada__lte=b.fecha_fin_bloqueo, fecha_salida__gt=b.fecha_inicio_bloqueo):
                mal("regla 20", f"{r.codigo_reserva} está sobre fechas cerradas de {b.unidad_reservable}")

        # --- Evaluaciones (reglas 13, 14, 22 y 24)
        for ev in Evaluacion.objects.select_related("reserva__viajero__usuario", "reserva__lugar__emprendedor"):
            r = ev.reserva
            if r.estado_reserva != E.ACEPTADA:
                mal("regla 22", f"Evaluación de {r.codigo_reserva}, que está {r.get_estado_reserva_display()}")
            if ev.tipo_evaluacion == "viajero_a_lugar" and ev.usuario_autor_id != r.viajero.usuario_id:
                mal("regla 13", f"Evaluación de {r.codigo_reserva}: el autor no es el viajero")
            if ev.tipo_evaluacion == "emprendedor_a_viajero":
                if ev.usuario_autor_id != r.lugar.emprendedor.usuario_id:
                    mal("regla 13", f"Evaluación de {r.codigo_reserva}: el autor no es la pyme")
                if ev.calificaciones.exists():
                    mal("regla 14", f"Evaluación de {r.codigo_reserva} al viajero con criterios")
            if ev.respuesta_emprendedor and ev.estado_evaluacion != "publicada":
                mal("regla 24", f"Hay una respuesta a una evaluación no publicada ({r.codigo_reserva})")
            if ev.estado_evaluacion == "no_publicada" and not ev.motivo_no_publicacion:
                mal("regla 24", f"Evaluación de {r.codigo_reserva} no publicada sin motivo")

        # --- Sanciones
        for s in SancionDeLugar.objects.all():
            if s.fecha_hora_fin_sancion and s.fecha_hora_fin_sancion < s.fecha_hora_inicio_sancion:
                mal("sanciones", f"{s}: termina antes de empezar")

        if problemas:
            self.stdout.write(self.style.ERROR(f"Se encontraron {len(problemas)} problemas:"))
            for p in problemas:
                self.stdout.write(f"  - {p}")
        else:
            self.stdout.write(self.style.SUCCESS("Sin problemas: los datos cumplen las reglas revisadas."))
