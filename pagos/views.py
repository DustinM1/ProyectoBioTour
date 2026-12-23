import json

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from cuentas.models import Emprendedor
from cuentas.permisos import solo_emprendedor
from catalogos.models import CodigoPlan, PlanSuscripcion

from . import mercado_pago, servicios
from .calculos import prorrateo
from .models import ConfiguracionPlanes, CuotaSuscripcion, OrdenPagoMercadoPago


def _cuota_propia(emprendedor, referencia):
    return get_object_or_404(CuotaSuscripcion, referencia_cuota=referencia, emprendedor=emprendedor)


def _tarjetas_de_planes(emprendedor):
    configuracion = ConfiguracionPlanes.obtener()
    tarjetas = []
    for plan in PlanSuscripcion.objects.filter(disponible_al_postular=True):
        tarjeta = {"plan": plan, "precio": servicios.precio_del_plan(emprendedor, plan), "cambio": ""}
        vigente = emprendedor.plan_suscripcion_vigente_id
        if emprendedor.plan_pagado and tarjeta["precio"] and plan.pk != vigente and emprendedor.precio_ciclo_pesos:
            if tarjeta["precio"] > emprendedor.precio_ciclo_pesos:
                try:
                    monto, restantes, total = prorrateo(
                        emprendedor.precio_ciclo_pesos, tarjeta["precio"],
                        timezone.localdate(emprendedor.fecha_hora_inicio_ciclo_plan),
                        timezone.localdate(emprendedor.fecha_hora_fin_ciclo_plan),
                        timezone.localdate(),
                    )
                    if not configuracion.prorratear_ascenso_plan:
                        monto = tarjeta["precio"] - emprendedor.precio_ciclo_pesos
                    tarjeta.update(cambio="ascenso", cobro=monto, restantes=restantes, total_dias=total)
                except ValueError:
                    pass
            else:
                tarjeta["cambio"] = "descenso"
        tarjetas.append(tarjeta)
    return tarjetas


@solo_emprendedor
def mi_plan(request, emprendedor):
    servicios.renovar(emprendedor)
    emprendedor.refresh_from_db()
    contexto = {
        "emprendedor": emprendedor,
        "tarjetas": _tarjetas_de_planes(emprendedor),
        "pendientes": servicios.cuotas_pendientes(emprendedor),
        "pagadas": emprendedor.cuotas.filter(fecha_hora_pago_cuota__isnull=False),
        "cambios": emprendedor.cambios_plan.select_related("plan_suscripcion_origen", "plan_suscripcion_destino"),
        "configuracion": ConfiguracionPlanes.obtener(),
    }
    return render(request, "pagos/mi_plan.html", contexto)


@solo_emprendedor
@require_POST
def elegir_plan(request, emprendedor, codigo):
    plan = get_object_or_404(PlanSuscripcion, codigo_plan=codigo)
    servicios.renovar(emprendedor)
    emprendedor.refresh_from_db()
    if plan.codigo_plan == CodigoPlan.MEDIDA and not emprendedor.precio_plan_acordado_pesos:
        Emprendedor.objects.filter(pk=emprendedor.pk).update(solicita_cotizacion_plan=True)
        messages.success(request, "Solicitud de cotización enviada. BioTour te contactará.")
        return redirect("pagos:mi_plan")
    try:
        cuota = servicios.elegir_plan(emprendedor, plan)
    except servicios.ErrorPlan as error:
        messages.error(request, str(error))
        return redirect("pagos:mi_plan")
    if cuota is None:
        emprendedor.refresh_from_db()
        if emprendedor.plan_suscripcion_siguiente_id:
            messages.success(request, "Cambio programado para la próxima mensualidad.")
        else:
            messages.success(request, "Se mantendrá tu plan actual en la próxima mensualidad.")
        return redirect("pagos:mi_plan")
    return redirect("pagos:cuota", referencia=cuota.referencia_cuota)


@solo_emprendedor
@require_POST
def cancelar_cambio(request, emprendedor):
    try:
        servicios.cancelar_cambio_programado(emprendedor)
        messages.success(request, "Cambio cancelado. Tu plan actual se mantiene.")
    except servicios.ErrorPlan as error:
        messages.error(request, str(error))
    return redirect("pagos:mi_plan")


@solo_emprendedor
def cuota(request, emprendedor, referencia):
    cuota = _cuota_propia(emprendedor, referencia)
    orden = cuota.ordenes.filter(modo_pago_mercado_pago=settings.MP_MODE).last()
    return render(request, "pagos/cuota.html", {"cuota": cuota, "orden": orden, "modo": settings.MP_MODE})


@solo_emprendedor
@require_POST
def pagar(request, emprendedor, referencia):
    cuota = _cuota_propia(emprendedor, referencia)
    if not cuota.puede_iniciar_pago:
        return redirect("pagos:cuota", referencia=referencia)
    try:
        with transaction.atomic():
            cuota = CuotaSuscripcion.objects.select_for_update().get(pk=cuota.pk)
            if not cuota.puede_iniciar_pago:
                return redirect("pagos:cuota", referencia=referencia)
            orden = cuota.ordenes.filter(modo_pago_mercado_pago=settings.MP_MODE).last()
            if orden and orden.estado_orden_mercado_pago in ("canceled", "expired", "failed"):
                orden = None
            if not orden:
                retorno = (
                    settings.PUBLIC_BASE_URL + reverse("pagos:retorno_pago", args=[referencia])
                    if settings.PUBLIC_BASE_URL else ""
                )
                orden = OrdenPagoMercadoPago.objects.create(
                    cuota=cuota,
                    modo_pago_mercado_pago=settings.MP_MODE,
                    datos_solicitud_orden=mercado_pago.datos_orden(
                        cuota.monto_cuota_pesos, cuota.referencia_cuota, cuota.concepto_cuota, retorno
                    ),
                )
        if settings.MP_MODE == "demo":
            return redirect("pagos:pago_simulado", referencia=referencia)
        if not orden.id_orden_mercado_pago:
            datos = mercado_pago.crear_orden(
                settings.MP_ACCESS_TOKEN, settings.MP_TEST_USER_ID, orden.datos_solicitud_orden, orden.clave_idempotencia
            )
            with transaction.atomic():
                orden = OrdenPagoMercadoPago.objects.select_for_update().get(pk=orden.pk)
                if not orden.id_orden_mercado_pago:
                    orden.id_orden_mercado_pago = datos["id"]
                    orden.url_checkout = datos["checkout_url"]
                    orden.estado_orden_mercado_pago = datos.get("status", "created")
                    orden.save(update_fields=["id_orden_mercado_pago", "url_checkout", "estado_orden_mercado_pago",
                                              "fecha_hora_actualizacion_orden"])
        else:
            cuota = servicios.conciliar_orden(orden)
            orden.refresh_from_db()
            if cuota.fecha_hora_pago_cuota:
                return redirect("pagos:cuota", referencia=referencia)
            if orden.estado_orden_mercado_pago in ("canceled", "expired", "failed"):
                messages.info(request, "La orden anterior se cerró. Presiona pagar para crear otra.")
                return redirect("pagos:cuota", referencia=referencia)
            if orden.estado_orden_mercado_pago != "created":
                messages.info(request, "Orden en estado " + orden.estado_orden_mercado_pago + ". Consulta antes de volver a pagar.")
                return redirect("pagos:cuota", referencia=referencia)
        return redirect(orden.url_checkout)
    except mercado_pago.ErrorMercadoPago as error:
        messages.error(request, str(error))
        return redirect("pagos:cuota", referencia=referencia)


@solo_emprendedor
@require_POST
def consultar_pago(request, emprendedor, referencia):
    cuota = _cuota_propia(emprendedor, referencia)
    orden = cuota.ordenes.filter(modo_pago_mercado_pago="test", id_orden_mercado_pago__isnull=False).last()
    if settings.MP_MODE != "test" or not orden:
        messages.info(request, "No hay una orden de Mercado Pago para consultar.")
        return redirect("pagos:cuota", referencia=referencia)
    try:
        cuota = servicios.conciliar_orden(orden)
        if cuota.en_revision:
            messages.warning(request, "El pago quedó en revisión de BioTour.")
        elif cuota.fecha_hora_pago_cuota:
            messages.success(request, "Pago confirmado por Mercado Pago.")
        else:
            messages.info(request, "El pago todavía no está acreditado. Puedes consultar de nuevo.")
    except mercado_pago.ErrorMercadoPago as error:
        messages.error(request, str(error))
    return redirect("pagos:cuota", referencia=referencia)


@solo_emprendedor
def pago_simulado(request, emprendedor, referencia):
    if settings.MP_MODE != "demo":
        raise Http404
    cuota = _cuota_propia(emprendedor, referencia)
    orden = cuota.ordenes.filter(modo_pago_mercado_pago="demo").last()
    if not orden or cuota.cuota_anulada:
        raise Http404
    if not cuota.puede_iniciar_pago:
        return redirect("pagos:cuota", referencia=referencia)
    if request.method == "POST":
        if request.POST.get("resultado") == "aprobado":
            with transaction.atomic():
                OrdenPagoMercadoPago.objects.filter(pk=orden.pk).update(estado_orden_mercado_pago="demo_aprobado")
                servicios.acreditar_cuota(cuota.pk)
            messages.success(request, "Pago simulado registrado. No se movió dinero.")
        else:
            messages.info(request, "Simulaste un pago rechazado. La cuota sigue pendiente.")
        return redirect("pagos:cuota", referencia=referencia)
    return render(request, "pagos/pago_simulado.html", {"cuota": cuota})


@solo_emprendedor
@require_POST
def anular_cuota(request, emprendedor, referencia):
    try:
        servicios.anular_cuota(emprendedor, referencia)
        messages.success(request, "Cuota anulada. Puedes elegir otro plan.")
    except servicios.ErrorPlan as error:
        messages.error(request, str(error))
    except CuotaSuscripcion.DoesNotExist:
        messages.error(request, "La cuota ya no está pendiente.")
    return redirect("pagos:mi_plan")


@solo_emprendedor
def retorno_pago(request, emprendedor, referencia):
    cuota = _cuota_propia(emprendedor, referencia)
    orden = cuota.ordenes.filter(modo_pago_mercado_pago="test", id_orden_mercado_pago__isnull=False).last()
    if settings.MP_MODE == "test" and orden:
        try:
            servicios.conciliar_orden(orden)
        except mercado_pago.ErrorMercadoPago:
            messages.warning(request, "Todavía no se pudo confirmar el pago. Consulta su estado.")
    return redirect("pagos:cuota", referencia=referencia)


@csrf_exempt
@require_POST
def aviso_mercado_pago(request):
    id_orden = request.GET.get("data.id", "")
    firma_ok = mercado_pago.firma_valida(
        settings.MP_WEBHOOK_SECRET,
        request.headers.get("x-signature", ""),
        request.headers.get("x-request-id", ""),
        id_orden,
    )
    if settings.MP_MODE != "test" or not firma_ok or not mercado_pago.aviso_reciente(request.headers.get("x-signature", "")):
        return HttpResponse(status=401)
    try:
        datos = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return HttpResponse(status=400)
    if (
        not isinstance(datos, dict)
        or datos.get("type") not in ("order", "orders")
        or not isinstance(datos.get("data"), dict)
        or str(datos["data"].get("id", "")).lower() != id_orden.lower()
    ):
        return HttpResponse(status=400)
    orden = OrdenPagoMercadoPago.objects.filter(
        modo_pago_mercado_pago="test", id_orden_mercado_pago__iexact=id_orden
    ).first()
    if not orden:
        from reservas import pago_mercado_pago
        from reservas.models import OrdenPagoReserva
        orden_reserva = OrdenPagoReserva.objects.filter(modo_pago_mercado_pago="test", id_orden_mercado_pago__iexact=id_orden).first()
        if orden_reserva:
            try:
                pago_mercado_pago.conciliar(orden_reserva)
            except mercado_pago.ErrorMercadoPago:
                return HttpResponse(status=503)
            return HttpResponse(status=200)
        return HttpResponse(status=503)
    try:
        servicios.conciliar_orden(orden)
    except mercado_pago.ErrorMercadoPago:
        return HttpResponse(status=503)
    return HttpResponse(status=200)
