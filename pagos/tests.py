from datetime import date, timedelta
from unittest import mock

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from config.datos_pruebas import crear_listas, crear_pyme_aprobada
from cuentas.models import Usuario

from . import mercado_pago, servicios
from .calculos import prorrateo, siguiente_mes
from .models import CambioPlan, ConfiguracionPlanes, CuotaSuscripcion
from .opciones import EstadoCambioPlan, TipoCuota


class PruebasCalculos(TestCase):
    def test_ejemplo_de_la_guia_del_profesor(self):
        # 15 días restantes de 31 para subir de $24.990 a $119.990 = $45.968
        monto, restantes, total = prorrateo(24990, 119990, date(2027, 1, 1), date(2027, 2, 1), date(2027, 1, 17))
        self.assertEqual((monto, restantes, total), (45968, 15, 31))

    def test_bajar_de_plan_no_cobra(self):
        monto, _, _ = prorrateo(119990, 24990, date(2027, 1, 1), date(2027, 2, 1), date(2027, 1, 17))
        self.assertEqual(monto, 0)

    def test_siguiente_mes_respeta_el_dia_ancla(self):
        self.assertEqual(siguiente_mes(date(2027, 1, 31)), date(2027, 2, 28))
        self.assertEqual(siguiente_mes(date(2027, 2, 28), dia_ancla=31), date(2027, 3, 31))
        self.assertEqual(siguiente_mes(date(2027, 12, 15)), date(2028, 1, 15))


class PruebasMercadoPago(TestCase):
    def test_solo_se_acredita_si_todo_coincide(self):
        datos = {
            "id": "ORDTST1", "external_reference": "ref", "currency": "CLP", "status": "processed",
            "status_detail": "accredited", "total_amount": "24990", "total_paid_amount": "24990",
        }
        self.assertTrue(mercado_pago.esta_pagada(datos, "ORDTST1", "ref", 24990))
        self.assertFalse(mercado_pago.esta_pagada({**datos, "total_paid_amount": "100"}, "ORDTST1", "ref", 24990))
        self.assertFalse(mercado_pago.esta_pagada({**datos, "status": "action_required"}, "ORDTST1", "ref", 24990))

    def test_firma_del_aviso(self):
        import hashlib
        import hmac

        mensaje = "id:ordtst1;request-id:req;ts:123;"
        v1 = hmac.new(b"secreto", mensaje.encode(), hashlib.sha256).hexdigest()
        self.assertTrue(mercado_pago.firma_valida("secreto", f"ts=123,v1={v1}", "req", "ORDTST1"))
        self.assertFalse(mercado_pago.firma_valida("secreto", "ts=123,v1=malo", "req", "ORDTST1"))


class PruebasPlanes(TestCase):
    def setUp(self):
        self.listas = crear_listas()
        self.digital, self.impulso = self.listas["digital"], self.listas["impulso"]

    def pyme_con_plan_pagado(self, plan=None):
        """Pyme sin prueba gratis que ya pagó su primera mensualidad."""
        pyme = crear_pyme_aprobada(self.listas, fecha_hora_inicio_prueba=None)
        cuota = servicios.elegir_plan(pyme, plan or self.digital)
        servicios.acreditar_cuota(cuota.pk)
        pyme.refresh_from_db()
        return pyme

    def test_primera_mensualidad_vence_al_terminar_la_prueba(self):
        pyme = crear_pyme_aprobada(self.listas)
        cuota = servicios.elegir_plan(pyme, self.digital)
        self.assertEqual(cuota.monto_cuota_pesos, 24990)
        self.assertEqual(cuota.fecha_hora_vencimiento_cuota, pyme.fecha_hora_fin_prueba)

    def test_pagar_activa_el_plan_por_un_mes(self):
        pyme = self.pyme_con_plan_pagado()
        self.assertEqual(pyme.plan_suscripcion_vigente, self.digital)
        self.assertTrue(pyme.plan_pagado)
        self.assertEqual(pyme.precio_ciclo_pesos, 24990)
        self.assertEqual(pyme.plan_efectivo, "Presencia Digital")
        # El ciclo dura un mes
        dias = (pyme.fecha_hora_fin_ciclo_plan - pyme.fecha_hora_inicio_ciclo_plan).days
        self.assertIn(dias, (28, 29, 30, 31))

    def test_pagar_dos_veces_no_acredita_dos_veces(self):
        pyme = crear_pyme_aprobada(self.listas, fecha_hora_inicio_prueba=None)
        cuota = servicios.elegir_plan(pyme, self.digital)
        servicios.acreditar_cuota(cuota.pk)
        pyme.refresh_from_db()
        fin = pyme.fecha_hora_fin_ciclo_plan
        servicios.acreditar_cuota(cuota.pk)
        pyme.refresh_from_db()
        self.assertEqual(pyme.fecha_hora_fin_ciclo_plan, fin)

    def test_con_cuota_pendiente_no_se_elige_otro_plan(self):
        pyme = crear_pyme_aprobada(self.listas)
        servicios.elegir_plan(pyme, self.digital)
        with self.assertRaises(servicios.ErrorPlan):
            servicios.elegir_plan(pyme, self.impulso)

    def test_subir_de_plan_cobra_proporcional_y_no_reinicia_el_ciclo(self):
        pyme = self.pyme_con_plan_pagado()
        fin = pyme.fecha_hora_fin_ciclo_plan
        cuota = servicios.elegir_plan(pyme, self.impulso)
        self.assertEqual(cuota.tipo_cuota, TipoCuota.ASCENSO_PLAN)
        self.assertGreater(cuota.monto_cuota_pesos, 0)
        self.assertLessEqual(cuota.monto_cuota_pesos, 119990 - 24990)
        servicios.acreditar_cuota(cuota.pk)
        pyme.refresh_from_db()
        self.assertEqual(pyme.plan_suscripcion_vigente, self.impulso)
        self.assertEqual(pyme.fecha_hora_fin_ciclo_plan, fin)  # El ciclo no se reinicia
        self.assertEqual(CambioPlan.objects.get().estado_cambio_plan, EstadoCambioPlan.APLICADO)

    def test_bajar_de_plan_queda_programado_hasta_la_siguiente_mensualidad(self):
        pyme = self.pyme_con_plan_pagado(self.impulso)
        self.assertIsNone(servicios.elegir_plan(pyme, self.digital))
        pyme.refresh_from_db()
        self.assertEqual(pyme.plan_suscripcion_vigente, self.impulso)  # Sigue con el suyo
        self.assertEqual(pyme.plan_suscripcion_siguiente, self.digital)
        # Al vencer el ciclo, la mensualidad siguiente es del plan nuevo
        pyme.fecha_hora_fin_ciclo_plan = timezone.now() - timedelta(hours=1)
        pyme.save()
        cuota = servicios.renovar(pyme)
        self.assertEqual(cuota.plan_suscripcion, self.digital)
        servicios.acreditar_cuota(cuota.pk)
        pyme.refresh_from_db()
        self.assertEqual(pyme.plan_suscripcion_vigente, self.digital)
        self.assertIsNone(pyme.plan_suscripcion_siguiente)

    def test_un_solo_cambio_por_ciclo(self):
        pyme = self.pyme_con_plan_pagado(self.digital)
        cuota = servicios.elegir_plan(pyme, self.impulso)  # Ascenso pagado: 1 cambio en este ciclo
        servicios.acreditar_cuota(cuota.pk)
        pyme.refresh_from_db()
        with self.assertRaises(servicios.ErrorPlan):
            servicios.elegir_plan(pyme, self.digital)

    def test_un_descenso_cancelado_no_cuenta_para_el_limite(self):
        pyme = self.pyme_con_plan_pagado(self.impulso)
        servicios.elegir_plan(pyme, self.digital)
        servicios.cancelar_cambio_programado(pyme)
        pyme.refresh_from_db()
        self.assertIsNone(servicios.elegir_plan(pyme, self.digital))  # Se puede volver a programar

    def test_dias_de_gracia(self):
        pyme = self.pyme_con_plan_pagado()
        pyme.fecha_hora_fin_ciclo_plan = timezone.now() - timedelta(days=2)
        pyme.save()
        self.assertTrue(pyme.en_gracia)  # 2 de 5 días de gracia
        self.assertTrue(pyme.acceso_vigente)
        pyme.fecha_hora_fin_ciclo_plan = timezone.now() - timedelta(days=6)
        pyme.save()
        self.assertFalse(pyme.en_gracia)
        self.assertFalse(pyme.acceso_vigente)
        self.assertEqual(ConfiguracionPlanes.obtener().dias_gracia_pago, 5)

    def test_pagar_dentro_de_la_gracia_conserva_el_ciclo(self):
        pyme = self.pyme_con_plan_pagado()
        vencio = timezone.now() - timedelta(days=2)
        pyme.fecha_hora_fin_ciclo_plan = vencio
        pyme.save()
        cuota = servicios.renovar(pyme)
        self.assertTrue(cuota.es_renovacion)
        servicios.acreditar_cuota(cuota.pk)
        pyme.refresh_from_db()
        self.assertEqual(pyme.fecha_hora_inicio_ciclo_plan, vencio)  # No se le regalan días

    def test_cuota_en_revision_bloquea_reservas_y_cambios(self):
        pyme = crear_pyme_aprobada(self.listas)
        cuota = servicios.elegir_plan(pyme, self.digital)
        cuota.en_revision = True
        cuota.save()
        self.assertFalse(pyme.puede_recibir_reservas)
        with self.assertRaises(servicios.ErrorPlan):
            servicios.elegir_plan(pyme, self.impulso)

    def test_a_tu_medida_necesita_cotizacion(self):
        pyme = crear_pyme_aprobada(self.listas)
        with self.assertRaises(servicios.ErrorPlan):
            servicios.elegir_plan(pyme, self.listas["medida"])
        pyme.precio_plan_acordado_pesos = 300000
        pyme.save()
        self.assertEqual(servicios.elegir_plan(pyme, self.listas["medida"]).monto_cuota_pesos, 300000)

    def test_aviso_de_renovacion_se_envia_una_vez(self):
        pyme = self.pyme_con_plan_pagado()
        pyme.fecha_hora_fin_ciclo_plan = timezone.now() + timedelta(days=3)
        pyme.save()
        self.assertTrue(servicios.enviar_aviso_renovacion(pyme))
        pyme.refresh_from_db()
        self.assertFalse(servicios.enviar_aviso_renovacion(pyme))
        self.assertEqual(len(mail.outbox), 1)

    def test_anular_cuota_pendiente(self):
        pyme = crear_pyme_aprobada(self.listas)
        cuota = servicios.elegir_plan(pyme, self.digital)
        servicios.anular_cuota(pyme, cuota.referencia_cuota)
        cuota.refresh_from_db()
        self.assertTrue(cuota.cuota_anulada)
        self.assertEqual(cuota.estado_cuota, "Anulada")


@override_settings(MP_MODE="demo")
class PruebasPaginasMiPlan(TestCase):
    def setUp(self):
        self.listas = crear_listas()
        self.pyme = crear_pyme_aprobada(self.listas)
        self.client.force_login(self.pyme.usuario)

    def test_un_viajero_no_entra_a_mi_plan(self):
        viajero = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        self.client.force_login(viajero)
        self.assertEqual(self.client.get(reverse("pagos:mi_plan")).status_code, 403)

    def test_mi_plan_muestra_los_tres_planes(self):
        respuesta = self.client.get(reverse("pagos:mi_plan"))
        self.assertContains(respuesta, "Presencia Digital (prueba gratis)")
        self.assertContains(respuesta, "Impulso BioTour")
        self.assertContains(respuesta, "Conversemos")

    def test_contratar_y_pagar_en_modo_demo(self):
        respuesta = self.client.post(reverse("pagos:elegir_plan", args=["digital"]))
        cuota = CuotaSuscripcion.objects.get()
        self.assertRedirects(respuesta, reverse("pagos:cuota", args=[cuota.referencia_cuota]))
        respuesta = self.client.post(reverse("pagos:pagar", args=[cuota.referencia_cuota]))
        self.assertRedirects(respuesta, reverse("pagos:pago_simulado", args=[cuota.referencia_cuota]))
        respuesta = self.client.post(
            reverse("pagos:pago_simulado", args=[cuota.referencia_cuota]), {"resultado": "aprobado"}, follow=True
        )
        self.assertContains(respuesta, "Pago simulado registrado")
        self.pyme.refresh_from_db()
        self.assertEqual(self.pyme.plan_suscripcion_vigente, self.listas["digital"])

    def test_pago_rechazado_deja_la_cuota_pendiente(self):
        self.client.post(reverse("pagos:elegir_plan", args=["digital"]))
        cuota = CuotaSuscripcion.objects.get()
        self.client.post(reverse("pagos:pagar", args=[cuota.referencia_cuota]))
        self.client.post(reverse("pagos:pago_simulado", args=[cuota.referencia_cuota]), {"resultado": "rechazado"})
        cuota.refresh_from_db()
        self.assertIsNone(cuota.fecha_hora_pago_cuota)

    def test_otra_pyme_no_ve_la_cuota(self):
        cuota = servicios.elegir_plan(self.pyme, self.listas["digital"])
        otra = crear_pyme_aprobada(self.listas, correo="otra@ejemplo.cl", nombre_emprendimiento="Otra pyme")
        self.client.force_login(otra.usuario)
        self.assertEqual(self.client.get(reverse("pagos:cuota", args=[cuota.referencia_cuota])).status_code, 404)

    def test_pedir_cotizacion_de_a_tu_medida(self):
        respuesta = self.client.post(reverse("pagos:elegir_plan", args=["medida"]), follow=True)
        self.assertContains(respuesta, "Solicitud de cotización enviada")
        self.pyme.refresh_from_db()
        self.assertTrue(self.pyme.solicita_cotizacion_plan)


@override_settings(MP_MODE="test", MP_ACCESS_TOKEN="token-de-prueba", MP_TEST_USER_ID="123")
class PruebasPagoEnAmbienteDePrueba(TestCase):
    """Flujo con Mercado Pago en modo test. La respuesta de Mercado Pago se simula: no se conecta a internet."""

    def setUp(self):
        self.listas = crear_listas()
        self.pyme = crear_pyme_aprobada(self.listas)
        self.client.force_login(self.pyme.usuario)
        self.cuota = servicios.elegir_plan(self.pyme, self.listas["digital"])

    def respuesta_mercado_pago(self, **cambios):
        datos = {
            "id": "ORDTST01", "user_id": "123", "currency": "CLP", "status": "created",
            "checkout_url": "https://www.mercadopago.cl/checkout/v1/redirect?pref=prueba",
            "external_reference": self.cuota.referencia_cuota,
            "total_amount": "24990", "total_paid_amount": "0",
        }
        datos.update(cambios)
        simulada = mock.Mock(status_code=201)
        simulada.json.return_value = datos
        return simulada

    def test_pagar_manda_a_mercado_pago_y_consultar_acredita(self):
        with mock.patch("pagos.mercado_pago.requests.request", return_value=self.respuesta_mercado_pago()) as pedido:
            respuesta = self.client.post(reverse("pagos:pagar", args=[self.cuota.referencia_cuota]))
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(respuesta.url.startswith("https://www.mercadopago.cl/"))
        self.assertIn("X-Idempotency-Key", pedido.call_args.kwargs["headers"])
        self.cuota.refresh_from_db()
        self.assertIsNone(self.cuota.fecha_hora_pago_cuota)  # Abrir el pago no acredita

        pagada = self.respuesta_mercado_pago(status="processed", status_detail="accredited", total_paid_amount="24990")
        with mock.patch("pagos.mercado_pago.requests.request", return_value=pagada):
            respuesta = self.client.post(reverse("pagos:consultar_pago", args=[self.cuota.referencia_cuota]), follow=True)
        self.assertContains(respuesta, "Pago confirmado por Mercado Pago")
        self.pyme.refresh_from_db()
        self.assertEqual(self.pyme.plan_suscripcion_vigente, self.listas["digital"])

    def test_monto_distinto_no_acredita(self):
        with mock.patch("pagos.mercado_pago.requests.request", return_value=self.respuesta_mercado_pago()):
            self.client.post(reverse("pagos:pagar", args=[self.cuota.referencia_cuota]))
        rara = self.respuesta_mercado_pago(status="processed", status_detail="accredited", total_paid_amount="100")
        with mock.patch("pagos.mercado_pago.requests.request", return_value=rara):
            self.client.post(reverse("pagos:consultar_pago", args=[self.cuota.referencia_cuota]))
        self.cuota.refresh_from_db()
        self.assertIsNone(self.cuota.fecha_hora_pago_cuota)

    def test_respuesta_de_otra_cuenta_no_abre_el_pago(self):
        ajena = self.respuesta_mercado_pago(user_id="999")
        with mock.patch("pagos.mercado_pago.requests.request", return_value=ajena):
            respuesta = self.client.post(reverse("pagos:pagar", args=[self.cuota.referencia_cuota]), follow=True)
        self.assertContains(respuesta, "no corresponde a la cuenta de prueba")
