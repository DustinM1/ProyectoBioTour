from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from cuentas.models import Emprendedor
from cuentas.opciones import EstadoPostulacion
from catalogos.models import CodigoPlan

from . import mercado_pago
from .calculos import prorrateo, siguiente_mes
from .models import CambioPlan, ConfiguracionPlanes, CuotaSuscripcion, OrdenPagoMercadoPago
from .opciones import EstadoCambioPlan, TipoCambioPlan, TipoCuota


class ErrorPlan(Exception):
    pass


def precio_del_plan(emprendedor, plan):
    if plan.codigo_plan == CodigoPlan.MEDIDA:
        return emprendedor.precio_plan_acordado_pesos
    return plan.precio_mensual_pesos


def cuotas_pendientes(emprendedor):
    return emprendedor.cuotas.filter(fecha_hora_pago_cuota__isnull=True, cuota_anulada=False)


def cambios_usados_en_el_ciclo(emprendedor):
    if not emprendedor.fecha_hora_fin_ciclo_plan:
        return 0
    fin = emprendedor.fecha_hora_fin_ciclo_plan
    ascensos = emprendedor.cuotas.filter(
        tipo_cuota=TipoCuota.ASCENSO_PLAN, fecha_hora_limite_ciclo=fin,
        fecha_hora_pago_cuota__isnull=False, en_revision=False, cuota_anulada=False,
    ).count()
    descensos = emprendedor.cambios_plan.filter(
        fecha_hora_fin_ciclo_cambio=fin, tipo_cambio_plan=TipoCambioPlan.DESCENSO,
        estado_cambio_plan__in=[EstadoCambioPlan.PROGRAMADO, EstadoCambioPlan.APLICADO],
    ).count()
    return ascensos + descensos + int(bool(emprendedor.plan_suscripcion_siguiente_id) and not descensos)


def _bloquear(emprendedor):
    return Emprendedor.objects.select_for_update().get(pk=emprendedor.pk)


def _exigir_aprobada(emprendedor):
    if emprendedor.estado_postulacion != EstadoPostulacion.APROBADA:
        raise ErrorPlan("Tu postulación aún no está aprobada.")


def _cancelar_descenso_programado(emprendedor):
    if not emprendedor.plan_suscripcion_siguiente_id:
        raise ErrorPlan("No hay un cambio programado.")
    if (
        not emprendedor.fecha_hora_fin_ciclo_plan
        or emprendedor.fecha_hora_fin_ciclo_plan <= timezone.now()
        or cuotas_pendientes(emprendedor).exists()
    ):
        raise ErrorPlan("El ciclo terminó o hay una cuota pendiente. Contacta a BioTour.")
    emprendedor.cambios_plan.filter(
        estado_cambio_plan=EstadoCambioPlan.PROGRAMADO, fecha_hora_fin_ciclo_cambio=emprendedor.fecha_hora_fin_ciclo_plan
    ).update(estado_cambio_plan=EstadoCambioPlan.CANCELADO, fecha_hora_actualizacion_cambio=timezone.now())
    emprendedor.plan_suscripcion_siguiente = None
    emprendedor.save(update_fields=["plan_suscripcion_siguiente"])


@transaction.atomic
def cancelar_cambio_programado(emprendedor):
    emprendedor = _bloquear(emprendedor)
    _exigir_aprobada(emprendedor)
    _cancelar_descenso_programado(emprendedor)


@transaction.atomic
def elegir_plan(emprendedor, plan):
    emprendedor = _bloquear(emprendedor)
    _exigir_aprobada(emprendedor)
    if emprendedor.cuotas.filter(en_revision=True).exists():
        raise ErrorPlan("Hay un pago en revisión. Contacta a BioTour.")
    precio = precio_del_plan(emprendedor, plan)
    if not precio:
        raise ErrorPlan("Este plan requiere una cotización acordada con BioTour.")

    pendiente = cuotas_pendientes(emprendedor).first()
    if pendiente:
        if pendiente.plan_suscripcion_id != plan.pk:
            raise ErrorPlan("Tienes una cuota pendiente. Resuélvela antes de elegir otro plan.")
        return pendiente

    ahora = timezone.now()
    vigente = emprendedor.plan_suscripcion_vigente_id
    fin_ciclo = emprendedor.fecha_hora_fin_ciclo_plan
    proximo = emprendedor.plan_suscripcion_siguiente_id or vigente
    if vigente and fin_ciclo and fin_ciclo <= ahora and plan.pk != proximo:
        raise ErrorPlan("Regulariza primero la mensualidad vencida.")

    if vigente and fin_ciclo and fin_ciclo > ahora:
        if vigente == plan.pk:
            if emprendedor.plan_suscripcion_siguiente_id:
                _cancelar_descenso_programado(emprendedor)
                return None
            raise ErrorPlan("Este plan ya está contratado.")
        if emprendedor.plan_suscripcion_siguiente_id:
            if emprendedor.plan_suscripcion_siguiente_id == plan.pk:
                return None
            raise ErrorPlan("Cancela primero el cambio programado si quieres elegir otro plan.")
        configuracion = ConfiguracionPlanes.obtener()
        if cambios_usados_en_el_ciclo(emprendedor) >= configuracion.cambios_plan_por_ciclo:
            raise ErrorPlan("Alcanzaste el límite de cambios de este ciclo. Podrás cambiar al renovar.")
        base = emprendedor.precio_ciclo_pesos
        if not base or not emprendedor.fecha_hora_inicio_ciclo_plan:
            raise ErrorPlan("El ciclo actual necesita revisión de BioTour.")

        if precio <= base:
            emprendedor.plan_suscripcion_siguiente = plan
            emprendedor.save(update_fields=["plan_suscripcion_siguiente"])
            CambioPlan.objects.create(
                emprendedor=emprendedor, plan_suscripcion_origen=emprendedor.plan_suscripcion_vigente,
                plan_suscripcion_destino=plan, fecha_hora_fin_ciclo_cambio=fin_ciclo,
                tipo_cambio_plan=TipoCambioPlan.DESCENSO, estado_cambio_plan=EstadoCambioPlan.PROGRAMADO,
            )
            return None

        monto, restantes, total = prorrateo(
            base, precio,
            timezone.localdate(emprendedor.fecha_hora_inicio_ciclo_plan),
            timezone.localdate(fin_ciclo),
            timezone.localdate(ahora),
        )
        if not configuracion.prorratear_ascenso_plan:
            monto = precio - base
        cuota = CuotaSuscripcion.objects.create(
            emprendedor=emprendedor, plan_suscripcion=plan, monto_cuota_pesos=monto,
            concepto_cuota="Cambio a " + plan.nombre_comercial_plan, fecha_hora_vencimiento_cuota=fin_ciclo,
            tipo_cuota=TipoCuota.ASCENSO_PLAN, precio_plan_objetivo_pesos=precio,
            plan_suscripcion_origen=emprendedor.plan_suscripcion_vigente, fecha_hora_limite_ciclo=fin_ciclo,
            dias_restantes_cobro=restantes, dias_ciclo_cobro=total, diferencia_cobro_pesos=precio - base,
        )
        CambioPlan.objects.create(
            emprendedor=emprendedor, plan_suscripcion_origen=emprendedor.plan_suscripcion_vigente,
            plan_suscripcion_destino=plan, fecha_hora_fin_ciclo_cambio=fin_ciclo,
            tipo_cambio_plan=TipoCambioPlan.ASCENSO, estado_cambio_plan=EstadoCambioPlan.PENDIENTE_PAGO, cuota=cuota,
        )
        return cuota

    es_renovacion = bool(vigente and fin_ciclo)
    if es_renovacion:
        vencimiento = fin_ciclo
    else:
        vencimiento = max(ahora, emprendedor.fecha_hora_fin_prueba or ahora)
    return CuotaSuscripcion.objects.create(
        emprendedor=emprendedor, plan_suscripcion=plan, monto_cuota_pesos=precio,
        concepto_cuota="Mensualidad " + plan.nombre_comercial_plan, fecha_hora_vencimiento_cuota=vencimiento,
        precio_plan_objetivo_pesos=precio, es_renovacion=es_renovacion,
    )


@transaction.atomic
def acreditar_cuota(id_cuota):
    id_emprendedor = CuotaSuscripcion.objects.values_list("emprendedor_id", flat=True).get(pk=id_cuota)
    emprendedor = Emprendedor.objects.select_for_update().get(pk=id_emprendedor)
    cuota = CuotaSuscripcion.objects.select_for_update().get(pk=id_cuota)
    if cuota.fecha_hora_pago_cuota:
        return cuota

    ahora = timezone.now()
    cuota.fecha_hora_pago_cuota = ahora
    ascenso_fuera_de_lugar = cuota.tipo_cuota == TipoCuota.ASCENSO_PLAN and (
        emprendedor.plan_suscripcion_vigente_id != cuota.plan_suscripcion_origen_id
        or emprendedor.fecha_hora_fin_ciclo_plan != cuota.fecha_hora_limite_ciclo
        or not cuota.fecha_hora_limite_ciclo
        or cuota.fecha_hora_limite_ciclo <= ahora
    )
    if cuota.cuota_anulada or emprendedor.estado_postulacion != EstadoPostulacion.APROBADA or ascenso_fuera_de_lugar:
        cuota.en_revision = True
        cuota.save()
        return cuota

    if cuota.tipo_cuota == TipoCuota.ASCENSO_PLAN:
        cuota.fecha_hora_inicio_periodo = max(ahora, emprendedor.fecha_hora_inicio_ciclo_plan or ahora)
        cuota.fecha_hora_fin_periodo = emprendedor.fecha_hora_fin_ciclo_plan
        CambioPlan.objects.filter(cuota=cuota).update(
            estado_cambio_plan=EstadoCambioPlan.APLICADO, fecha_hora_aplicacion_cambio=ahora,
            fecha_hora_actualizacion_cambio=ahora,
        )
    else:
        anterior = emprendedor.fecha_hora_fin_ciclo_plan
        fin_gracia = emprendedor.fecha_hora_fin_gracia
        dentro_de_gracia = bool(anterior and fin_gracia and anterior <= ahora <= fin_gracia)
        if dentro_de_gracia:
            inicio = anterior
            dia_ancla = emprendedor.dia_facturacion or timezone.localtime(
                emprendedor.fecha_hora_inicio_ciclo_plan or anterior
            ).day
        else:
            inicio = max(ahora, emprendedor.fecha_hora_fin_prueba or ahora, anterior or ahora)
            dia_ancla = timezone.localtime(inicio).day
        cuota.fecha_hora_inicio_periodo = inicio
        cuota.fecha_hora_fin_periodo = siguiente_mes(timezone.localtime(inicio), dia_ancla)
        emprendedor.fecha_hora_inicio_ciclo_plan = inicio
        emprendedor.dia_facturacion = dia_ancla
        if emprendedor.plan_suscripcion_siguiente_id == cuota.plan_suscripcion_id and anterior:
            programados = emprendedor.cambios_plan.filter(
                estado_cambio_plan=EstadoCambioPlan.PROGRAMADO, fecha_hora_fin_ciclo_cambio=anterior,
                plan_suscripcion_destino=cuota.plan_suscripcion,
            )
            programados.update(
                estado_cambio_plan=EstadoCambioPlan.APLICADO, fecha_hora_aplicacion_cambio=ahora,
                fecha_hora_actualizacion_cambio=ahora,
            )
        emprendedor.fecha_hora_aviso_renovacion = None
    cuota.save()

    emprendedor.plan_suscripcion_vigente = cuota.plan_suscripcion
    emprendedor.fecha_hora_fin_ciclo_plan = cuota.fecha_hora_fin_periodo
    emprendedor.precio_ciclo_pesos = cuota.precio_plan_objetivo_pesos or cuota.monto_cuota_pesos
    emprendedor.plan_suscripcion_siguiente = None
    emprendedor.save(
        update_fields=[
            "plan_suscripcion_vigente", "fecha_hora_fin_ciclo_plan", "precio_ciclo_pesos",
            "fecha_hora_inicio_ciclo_plan", "plan_suscripcion_siguiente", "dia_facturacion",
            "fecha_hora_aviso_renovacion",
        ]
    )
    return cuota


def _anular(cuota):
    cuota.cuota_anulada = True
    cuota.save(update_fields=["cuota_anulada"])
    CambioPlan.objects.filter(cuota=cuota, estado_cambio_plan=EstadoCambioPlan.PENDIENTE_PAGO).update(
        estado_cambio_plan=EstadoCambioPlan.CANCELADO, fecha_hora_actualizacion_cambio=timezone.now()
    )


@transaction.atomic
def anular_cuota(emprendedor, referencia):
    emprendedor = _bloquear(emprendedor)
    cuota = cuotas_pendientes(emprendedor).get(referencia_cuota=referencia)
    if not cuota.puede_anular:
        raise ErrorPlan("La cuota no se puede anular: hay un pago abierto en Mercado Pago.")
    _anular(cuota)


@transaction.atomic
def renovar(emprendedor):
    emprendedor = _bloquear(emprendedor)
    for cuota in cuotas_pendientes(emprendedor).filter(
        tipo_cuota=TipoCuota.ASCENSO_PLAN, fecha_hora_limite_ciclo__lte=timezone.now()
    ):
        if cuota.puede_anular:
            _anular(cuota)
    if (
        emprendedor.estado_postulacion == EstadoPostulacion.APROBADA
        and emprendedor.renovacion_suscripcion_activa
        and emprendedor.plan_suscripcion_vigente_id
        and emprendedor.fecha_hora_fin_ciclo_plan
        and emprendedor.fecha_hora_fin_ciclo_plan <= timezone.now()
        and not cuotas_pendientes(emprendedor).exists()
        and not emprendedor.cuotas.filter(en_revision=True).exists()
    ):
        plan = emprendedor.plan_suscripcion_siguiente or emprendedor.plan_suscripcion_vigente
        if precio_del_plan(emprendedor, plan):
            return elegir_plan(emprendedor, plan)
    return None


def enviar_aviso_renovacion(emprendedor):
    configuracion = ConfiguracionPlanes.obtener()
    ahora = timezone.now()
    fin = emprendedor.fecha_hora_fin_ciclo_plan
    if (
        not configuracion.dias_aviso_renovacion
        or not emprendedor.plan_suscripcion_vigente_id
        or not fin
        or not emprendedor.usuario_id
        or emprendedor.estado_postulacion != EstadoPostulacion.APROBADA
    ):
        return False
    if not ahora < fin <= ahora + timedelta(days=configuracion.dias_aviso_renovacion):
        return False
    if emprendedor.fecha_hora_aviso_renovacion == fin:
        return False
    enlace = settings.PORTAL_BASE_URL.rstrip("/") + reverse("pagos:mi_plan")
    try:
        send_mail(
            "BioTour · Próxima renovación",
            f"Hola, {emprendedor.nombre_contacto}. Tu plan vence el {timezone.localtime(fin):%d-%m-%Y %H:%M}. "
            f"Revisa tu suscripción: {enlace}",
            None,
            [emprendedor.usuario.correo_usuario],
        )
    except Exception:
        import logging
        logging.getLogger(__name__).warning("No se pudo enviar el aviso de renovación a %s", emprendedor, exc_info=True)
        return False
    Emprendedor.objects.filter(pk=emprendedor.pk, fecha_hora_fin_ciclo_plan=fin).update(fecha_hora_aviso_renovacion=fin)
    return True


def conciliar_orden(orden):
    if settings.MP_MODE != "test" or orden.modo_pago_mercado_pago != "test" or not orden.id_orden_mercado_pago:
        raise mercado_pago.ErrorMercadoPago("No existe una orden de prueba de Mercado Pago para consultar.")
    datos = mercado_pago.consultar_orden(
        settings.MP_ACCESS_TOKEN, settings.MP_TEST_USER_ID, orden.id_orden_mercado_pago
    )
    with transaction.atomic():
        id_emprendedor = CuotaSuscripcion.objects.values_list("emprendedor_id", flat=True).get(pk=orden.cuota_id)
        Emprendedor.objects.select_for_update().get(pk=id_emprendedor)
        cuota = CuotaSuscripcion.objects.select_for_update().get(pk=orden.cuota_id)
        orden = OrdenPagoMercadoPago.objects.select_for_update().get(pk=orden.pk)
        orden.estado_orden_mercado_pago = datos.get("status", "unknown")
        orden.save(update_fields=["estado_orden_mercado_pago", "fecha_hora_actualizacion_orden"])
        if mercado_pago.esta_pagada(datos, orden.id_orden_mercado_pago, cuota.referencia_cuota, cuota.monto_cuota_pesos):
            return acreditar_cuota(cuota.pk)
        devuelto = orden.estado_orden_mercado_pago in ("refunded", "charged_back", "canceled") or datos.get(
            "status_detail"
        ) in ("partially_refunded", "refunded", "charged_back")
        if cuota.fecha_hora_pago_cuota and datos.get("external_reference") == cuota.referencia_cuota and devuelto:
            cuota.en_revision = True
            cuota.save(update_fields=["en_revision"])
        return cuota
