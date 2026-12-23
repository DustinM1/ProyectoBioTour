import datetime
from io import StringIO

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogos import opciones
from cuentas.models import Usuario
from fichas.models import CuentaBancaria, ServicioRecreativo, UnidadReservable
from gestion.models import Aviso, SancionDeLugar, SolicitudReincorporacion

from . import plazos, reglas, servicios
from .models import ComprobanteTransferencia, Evaluacion, Reserva

E = opciones.EstadoReserva
_contador = [0]


def pdf(texto=None):
    _contador[0] += 1
    contenido = b'%PDF-1.4 comprobante ' + (texto or str(_contador[0])).encode()
    return SimpleUploadedFile(f'comprobante{_contador[0]}.pdf', contenido, content_type='application/pdf')


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('cargar_datos_ejemplo', verbosity=0)
        call_command('cargar_demo', verbosity=0)
        cls.robles = UnidadReservable.objects.get(nombre_unidad__startswith='Cabaña Los Robles')
        cls.trekking = ServicioRecreativo.objects.get(nombre_servicio_recreativo__startswith='Trekking')
        cls.camila = Usuario.objects.get(correo_usuario='camila@correo.cl')
        cls.pilar = Usuario.objects.get(correo_usuario='pilar@nativo.cl')
        cls.admin = Usuario.objects.filter(rol_usuario='administradora').first()
        cls.llegada = timezone.localdate() + datetime.timedelta(days=40)

    def reservar(self, llegada=None, noches=2):
        llegada = llegada or self.llegada
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:nueva_unidad', args=[self.robles.pk]), {
            'llegada': llegada.isoformat(), 'salida': (llegada + datetime.timedelta(days=noches)).isoformat(), 'adultos': 2, 'ninos': 0})
        if r.url == reverse('reservas:paso_adicionales'):
            self.client.post(reverse('reservas:paso_adicionales'), {})
        self.client.post(reverse('reservas:paso_revisar'), {'acepto': 'on', 'confirmar': '1'})
        return Reserva.objects.filter(viajero__usuario=self.camila).latest('fecha_hora_solicitud_reserva')

    def subir(self, reserva, archivo=None, **extra):
        self.client.force_login(self.camila)
        respuesta = self.client.post(reverse('reservas:comprobante', args=[reserva.codigo_reserva]),
                                     {'comprobante': archivo or pdf(), 'numero_operacion': '00012345', 'titular_transferencia': 'Camila Rojas', **extra},
                                     follow=True)
        reserva.refresh_from_db()
        return respuesta


class PagoObservadoTests(Base):
    def test_no_recibi_el_pago_pide_otro_comprobante_y_luego_se_acepta(self):
        reserva = self.reservar()
        self.subir(reserva)
        self.client.force_login(self.pilar)
        mail.outbox.clear()
        r = self.client.post(reverse('fichas:observar_pago', args=[reserva.codigo_reserva]),
                             {'nota': 'Todavía no me llega la transferencia.', 'accion': 'observar'}, follow=True)
        self.assertContains(r, 'suba otro comprobante')
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.PAGO_OBSERVADO)
        self.assertEqual(reserva.comprobante_actual.estado_comprobante, 'observado')
        self.assertTrue(any('camila@correo.cl' in m.to and 'revisar el pago' in m.subject for m in mail.outbox))
        self.assertFalse(reglas.unidad_disponible(self.robles, reserva.fecha_llegada, reserva.fecha_salida))
        self.client.force_login(self.camila)
        detalle = self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva]))
        self.assertContains(detalle, 'Todavía no me llega la transferencia.')
        self.assertContains(detalle, 'Subir el nuevo comprobante')
        self.subir(reserva)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.PENDIENTE_CONFIRMACION)
        self.assertEqual(reserva.comprobantes.count(), 2)
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:aceptar_reserva', args=[reserva.codigo_reserva]))
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.ACEPTADA)
        self.assertEqual(reserva.comprobante_actual.estado_comprobante, 'aprobado')

    def test_rechazar_el_pago_libera_las_fechas(self):
        reserva = self.reservar()
        self.subir(reserva)
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:observar_pago', args=[reserva.codigo_reserva]), {'nota': 'No llegó nada.', 'accion': 'rechazar'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.PAGO_RECHAZADO)
        self.assertTrue(reglas.unidad_disponible(self.robles, reserva.fecha_llegada, reserva.fecha_salida))
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.camila, tipo_aviso='pago_rechazado').exists())

    def test_observar_exige_explicacion(self):
        reserva = self.reservar()
        self.subir(reserva)
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:observar_pago', args=[reserva.codigo_reserva]), {'nota': '', 'accion': 'observar'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.PENDIENTE_CONFIRMACION)

    def test_el_mismo_archivo_no_sirve_dos_veces(self):
        reserva = self.reservar()
        self.subir(reserva, pdf('mismo'))
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:observar_pago', args=[reserva.codigo_reserva]), {'nota': 'No calza el monto.', 'accion': 'observar'})
        r = self.subir(reserva, pdf('mismo'))
        self.assertContains(r, 'ya se subió antes')
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.PAGO_OBSERVADO)

    def test_un_archivo_que_no_es_foto_ni_pdf_se_rechaza(self):
        reserva = self.reservar()
        r = self.subir(reserva, SimpleUploadedFile('comprobante.pdf', b'<?php system($_GET["c"]); ?>', content_type='application/pdf'))
        self.assertContains(r, 'no parece una foto ni un PDF')
        self.assertFalse(ComprobanteTransferencia.objects.filter(reserva=reserva).exists())

    def test_el_pago_observado_vence_si_no_sube_otro(self):
        reserva = self.reservar()
        self.subir(reserva)
        servicios.observar_pago(reserva, self.pilar, 'No llegó.')
        self.assertGreaterEqual(servicios.expirar_sin_comprobante(timezone.now() + datetime.timedelta(days=3)), 1)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.EXPIRADA)


class DatosV11Tests(Base):
    def test_neto_e_iva_sin_cambiar_el_total(self):
        reserva = self.reservar()
        self.assertEqual(reserva.precio_neto_pesos + reserva.iva_pesos, reserva.precio_total_pesos)
        self.assertEqual(reserva.iva_pesos, reserva.precio_total_pesos - round(reserva.precio_total_pesos / 1.19))
        self.assertContains(self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])), 'Incluye IVA (19 %)')

    def test_la_cuenta_bancaria_queda_congelada_en_la_reserva(self):
        reserva = self.reservar()
        self.assertEqual(reserva.datos_cuenta_bancaria_al_reservar['numero'], '14567890')
        CuentaBancaria.objects.filter(emprendedor=self.robles.lugar.emprendedor).update(numero_cuenta_bancaria='99999999')
        detalle = self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva]))
        self.assertContains(detalle, '14567890')
        self.assertNotContains(detalle, '99999999')

    def test_paso_5_guarda_la_cuenta_de_la_pyme_y_revisa_el_rut(self):
        self.client.force_login(self.pilar)
        lugar = self.robles.lugar
        url = reverse('fichas:politica', args=[lugar.pk])
        datos = {'politica_cancelacion': lugar.politica_cancelacion_id, 'banco_cuenta': 'Banco Santander', 'tipo_cuenta_bancaria': 'Cuenta corriente',
                 'numero_cuenta_bancaria': '0012345678', 'titular_cuenta_bancaria': 'Pilar Meneses Vega', 'rut_titular_cuenta': '17.654.321-3'}
        self.client.post(url, datos)
        cuenta = CuentaBancaria.objects.get(emprendedor=lugar.emprendedor)
        self.assertEqual((cuenta.banco_cuenta, cuenta.rut_titular_cuenta, cuenta.cuenta_validada), ('Banco Santander', '17654321-3', False))
        r = self.client.post(url, {**datos, 'rut_titular_cuenta': '17.654.321-0'})
        self.assertContains(r, 'dígito verificador')
        r = self.client.post(url, {**datos, 'numero_cuenta_bancaria': ''})
        self.assertContains(r, 'la cuenta necesita los cinco datos')

    def test_historial_de_la_reserva(self):
        reserva = self.reservar()
        self.subir(reserva)
        acciones = list(reserva.eventos.values_list('accion_reserva', flat=True))
        self.assertEqual(acciones, ['Reserva creada', 'Comprobante subido'])
        self.assertContains(self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])), 'Comprobante subido')


class ReprogramarTests(Base):
    def aceptada(self):
        reserva = self.reservar()
        self.subir(reserva)
        servicios.aceptar(reserva, self.pilar)
        reserva.refresh_from_db()
        return reserva

    def proponer(self, reserva, **datos):
        self.client.force_login(self.pilar)
        return self.client.post(reverse('fichas:proponer_reprogramacion', args=[reserva.codigo_reserva]),
                                {f'rp-{k}': v for k, v in {'motivo': 'Se cortó el camino por la lluvia.', **datos}.items()}, follow=True)

    def test_la_pyme_propone_y_el_viajero_acepta(self):
        reserva = self.aceptada()
        nueva = reserva.fecha_llegada + datetime.timedelta(days=10)
        r = self.proponer(reserva, nueva_fecha_llegada=nueva.isoformat(), nueva_fecha_salida=(nueva + datetime.timedelta(days=2)).isoformat())
        self.assertContains(r, 'Le enviamos tu propuesta')
        self.client.force_login(self.camila)
        self.assertContains(self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])), 'El lugar te propone otra fecha')
        self.client.post(reverse('reservas:responder_reprogramacion', args=[reserva.codigo_reserva]), {'accion': 'aceptar'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.fecha_llegada, nueva)
        self.assertEqual(reserva.estado_reserva, E.ACEPTADA)
        self.assertEqual(reserva.fecha_limite_evaluacion, nueva + datetime.timedelta(days=2 + 30))

    def test_el_viajero_rechaza_y_recibe_el_100(self):
        reserva = self.aceptada()
        nueva = reserva.fecha_llegada + datetime.timedelta(days=10)
        self.proponer(reserva, nueva_fecha_llegada=nueva.isoformat(), nueva_fecha_salida=(nueva + datetime.timedelta(days=2)).isoformat())
        self.client.force_login(self.camila)
        self.client.post(reverse('reservas:responder_reprogramacion', args=[reserva.codigo_reserva]), {'accion': 'rechazar'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.CANCELADA)
        self.assertEqual((reserva.cancelada_por, reserva.porcentaje_devolucion_aplicado, reserva.monto_devolucion_pesos),
                         ('emprendedor', 100, reserva.precio_total_pesos))

    def test_la_nueva_fecha_tiene_que_tener_las_mismas_noches_y_estar_libre(self):
        reserva = self.aceptada()
        nueva = reserva.fecha_llegada + datetime.timedelta(days=10)
        r = self.proponer(reserva, nueva_fecha_llegada=nueva.isoformat(), nueva_fecha_salida=(nueva + datetime.timedelta(days=3)).isoformat())
        self.assertContains(r, 'tiene que ser de 2 noches')
        otra = self.reservar(llegada=nueva)
        self.assertNotEqual(otra.pk, reserva.pk)
        r = self.proponer(reserva, nueva_fecha_llegada=nueva.isoformat(), nueva_fecha_salida=(nueva + datetime.timedelta(days=2)).isoformat())
        self.assertContains(r, 'no están disponibles')
        self.assertIsNone(reserva.reprogramacion_pendiente)

    def test_reprogramar_una_actividad_a_otra_hora(self):
        hora = reglas.horas_de_inicio_validas(self.trekking)[0]
        dia = timezone.localdate() + datetime.timedelta(days=20)
        reserva = Reserva.objects.create(
            servicio_recreativo=self.trekking, viajero=self.camila.viajero, lugar=self.trekking.lugar,
            medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA, cantidad_adultos=2, cantidad_ninos=0, precio_total_pesos=30000,
            politica_cancelacion_al_reservar=self.trekking.lugar.politica_cancelacion, estado_reserva=E.ACEPTADA,
            fecha_actividad=dia, hora_inicio_actividad=hora, hora_fin_actividad=self.trekking.hora_termino(hora))
        otra_hora = reglas.horas_de_inicio_validas(self.trekking)[2]
        self.proponer(reserva, nueva_fecha_actividad=(dia + datetime.timedelta(days=1)).isoformat(), nueva_hora_inicio_actividad=otra_hora.strftime('%H:%M'))
        servicios.aceptar_reprogramacion(reserva, self.camila)
        reserva.refresh_from_db()
        self.assertEqual((reserva.fecha_actividad, reserva.hora_inicio_actividad), (dia + datetime.timedelta(days=1), otra_hora))
        self.assertEqual(reserva.hora_fin_actividad, self.trekking.hora_termino(otra_hora))

    def test_otra_viajera_no_puede_responder(self):
        reserva = self.aceptada()
        nueva = reserva.fecha_llegada + datetime.timedelta(days=10)
        self.proponer(reserva, nueva_fecha_llegada=nueva.isoformat(), nueva_fecha_salida=(nueva + datetime.timedelta(days=2)).isoformat())
        self.client.force_login(Usuario.objects.get(correo_usuario='diego@correo.cl'))
        r = self.client.post(reverse('reservas:responder_reprogramacion', args=[reserva.codigo_reserva]), {'accion': 'aceptar'})
        self.assertEqual(r.status_code, 404)
        self.assertIsNotNone(reserva.reprogramacion_pendiente)


class PlazosTests(Base):
    def test_dias_habiles_sin_fines_de_semana_ni_feriados(self):
        self.assertEqual(plazos.sumar_dias_habiles(datetime.date(2027, 9, 16), 3), datetime.date(2027, 9, 22))
        self.assertEqual(plazos.sumar_dias_habiles(datetime.date(2026, 12, 24), 1), datetime.date(2026, 12, 28))

    def test_el_panel_muestra_el_plazo_de_la_devolucion_y_se_recuerda_una_vez(self):
        reserva = self.reservar()
        self.subir(reserva)
        servicios.aceptar(reserva, self.pilar)
        servicios.cancelar(reserva, opciones.QuienCancelaReserva.EMPRENDEDOR, self.pilar, 'Inundación en el camino')
        self.client.force_login(self.pilar)
        self.assertContains(self.client.get(reverse('fichas:panel')), 'días hábiles')
        Reserva.objects.filter(pk=reserva.pk).update(fecha_hora_solicitud_cancelacion=timezone.now() - datetime.timedelta(days=5))
        reserva.refresh_from_db()
        self.assertIn(plazos.texto_plazo_devolucion(reserva)[1], ('urgente', 'vencido'))
        call_command('recordar_plazos', stdout=StringIO())
        call_command('recordar_plazos', stdout=StringIO())
        self.assertEqual(Aviso.objects.filter(reserva=reserva, tipo_aviso='plazo_devolucion').count(), 1)

    def test_comprobante_sin_revisar_por_mas_de_24_horas(self):
        reserva = self.reservar()
        self.subir(reserva)
        Reserva.objects.filter(pk=reserva.pk).update(fecha_hora_subida_comprobante=timezone.now() - datetime.timedelta(hours=30))
        self.client.force_login(self.pilar)
        self.assertContains(self.client.get(reverse('fichas:panel')), 'hace más de 24 horas')
        call_command('recordar_plazos', stdout=StringIO())
        self.assertTrue(Aviso.objects.filter(reserva=reserva, tipo_aviso='comprobante_sin_revisar').exists())


class ReporteDeEvaluacionTests(Base):
    def test_la_pyme_reporta_y_la_administradora_la_retira(self):
        evaluacion = Evaluacion.objects.filter(reserva__lugar=self.robles.lugar, estado_evaluacion='publicada').first()
        self.client.force_login(self.pilar)
        r = self.client.post(reverse('fichas:reportar_evaluacion', args=[evaluacion.pk]),
                             {'motivo': 'El viajero nunca se alojó, la reseña es de otro lugar.'}, follow=True)
        self.assertContains(r, 'sigue visible mientras la revisan')
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.admin, tipo_aviso='evaluacion_reportada').exists())
        r = self.client.post(reverse('fichas:reportar_evaluacion', args=[evaluacion.pk]), {'motivo': 'Otra vez lo mismo, por favor.'}, follow=True)
        self.assertContains(r, 'Ya pediste revisar')
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('panel:evaluaciones')), 'El viajero nunca se alojó')
        self.client.post(reverse('panel:revisar_reporte', args=[evaluacion.pk]), {'accion': 'retirar', 'motivo': 'No corresponde a una estadía real.'})
        evaluacion.refresh_from_db()
        self.assertEqual(evaluacion.estado_evaluacion, 'retirada_tras_reporte')
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.pilar, tipo_aviso='reporte_resuelto').exists())

    def test_mantener_deja_la_evaluacion_publicada(self):
        evaluacion = Evaluacion.objects.filter(reserva__lugar=self.robles.lugar, estado_evaluacion='publicada').first()
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:reportar_evaluacion', args=[evaluacion.pk]), {'motivo': 'No me gustó lo que dice de la tinaja.'})
        self.client.force_login(self.admin)
        self.client.post(reverse('panel:revisar_reporte', args=[evaluacion.pk]), {'accion': 'mantener', 'motivo': 'Es una opinión real y respetuosa.'})
        evaluacion.refresh_from_db()
        self.assertEqual(evaluacion.estado_evaluacion, 'publicada')
        self.assertNotContains(self.client.get(reverse('panel:evaluaciones')), 'No me gustó lo que dice de la tinaja.')


class SuspensionPorCalificacionTests(Base):
    def evaluaciones(self, estrellas, desde=None):
        base = timezone.localdate() - datetime.timedelta(days=200)
        for i, e in enumerate(estrellas):
            dia = base + datetime.timedelta(days=3 * i + (_contador[0] % 7) * 30)
            _contador[0] += 1
            reserva = Reserva.objects.create(
                unidad_reservable=self.robles, viajero=self.camila.viajero, lugar=self.robles.lugar,
                medio_pago_reserva=opciones.MedioPagoReserva.TRANSFERENCIA, cantidad_adultos=1, cantidad_ninos=0, precio_total_pesos=1000,
                politica_cancelacion_al_reservar=self.robles.lugar.politica_cancelacion, estado_reserva=E.ACEPTADA,
                fecha_llegada=dia, fecha_salida=dia + datetime.timedelta(days=1), hora_ingreso_reserva=datetime.time(15), hora_salida_reserva=datetime.time(11))
            ev = Evaluacion.objects.create(reserva=reserva, usuario_autor=self.camila, estrellas_generales=e, estado_evaluacion='publicada')
            if desde:
                Evaluacion.objects.filter(pk=ev.pk).update(fecha_hora_evaluacion=desde + datetime.timedelta(minutes=i + 1))

    def limpiar(self):
        Evaluacion.objects.filter(reserva__lugar__emprendedor=self.robles.lugar.emprendedor).update(estado_evaluacion='no_publicada')

    def test_bajo_3_con_5_evaluaciones_suspende_todos_los_lugares_de_la_pyme(self):
        from gestion.calificacion import revisar_todos as suspender_por_calificacion
        self.limpiar()
        self.evaluaciones([3, 2, 3, 2, 3])
        self.assertEqual(suspender_por_calificacion(), 1)
        lugar = self.robles.lugar
        lugar.refresh_from_db()
        self.assertEqual(lugar.estado_lugar, 'suspendido_por_calificacion')
        self.assertTrue(SancionDeLugar.objects.filter(lugar=lugar, tipo_sancion='baja_calificacion').exists())
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.pilar, tipo_aviso='suspension_por_calificacion').exists())
        self.assertEqual(suspender_por_calificacion(), 0)

    def test_con_menos_de_5_o_promedio_3_no_se_suspende(self):
        from gestion.calificacion import revisar_todos as suspender_por_calificacion
        self.limpiar()
        self.evaluaciones([1, 1, 1, 1])
        self.assertEqual(suspender_por_calificacion(), 0)
        self.limpiar()
        self.evaluaciones([3, 3, 3, 3, 3])
        self.assertEqual(suspender_por_calificacion(), 0)

    def test_despues_de_reincorporarse_solo_cuentan_las_nuevas(self):
        from fichas.calidad import calificacion_de
        from gestion.calificacion import revisar_todos as suspender_por_calificacion
        self.limpiar()
        self.evaluaciones([1, 2, 1, 2, 1])
        suspender_por_calificacion()
        lugar = self.robles.lugar
        lugar.refresh_from_db()
        sancion = SancionDeLugar.objects.get(lugar=lugar, tipo_sancion='baja_calificacion')
        aprobada = timezone.now()
        SolicitudReincorporacion.objects.create(
            sancion=sancion, antecedentes_mejora='Cambiamos el personal y renovamos las cabañas.', estado_solicitud='aprobada',
            fecha_limite_respuesta=timezone.localdate(), fecha_hora_respuesta_solicitud=aprobada,
            fecha_fin_seguimiento=timezone.localdate() + datetime.timedelta(days=90), administradora=self.admin)
        sancion.fecha_hora_fin_sancion = aprobada
        sancion.save()
        lugar.estado_lugar = 'publicado'
        lugar.save()
        promedio, total, _ = calificacion_de(lugar.emprendedor)
        self.assertEqual(total, 0)
        self.evaluaciones([5, 4, 5, 4], desde=aprobada)
        self.assertEqual(suspender_por_calificacion(), 0)
        self.evaluaciones([1, 1, 1, 1, 1, 1, 1, 1], desde=aprobada + datetime.timedelta(hours=1))
        self.assertEqual(suspender_por_calificacion(), 1)

    def test_la_pyme_ve_su_calificacion_y_su_estado(self):
        self.limpiar()
        self.evaluaciones([4, 3, 4, 3, 3])
        self.client.force_login(self.pilar)
        r = self.client.get(reverse('fichas:panel'))
        self.assertContains(r, 'Activo en observación')
        self.assertContains(r, '3,4')


class ConfiguracionReservasTests(Base):

    def test_cambiar_el_iva_vale_para_las_reservas_nuevas(self):
        antigua = self.reservar()
        self.assertEqual(antigua.tasa_iva_aplicada, 19)
        self.client.force_login(self.admin)
        r = self.client.post(reverse('panel:configuracion_reservas'), {'tasa_iva_porcentaje': '20', 'plazo_pago_minutos': '120', 'cargo_tarjeta_porcentaje': '2'}, follow=True)
        self.assertContains(r, 'Vale para las reservas nuevas')
        nueva = self.reservar(llegada=self.llegada + datetime.timedelta(days=10))
        self.assertEqual(nueva.tasa_iva_aplicada, 20)
        self.assertEqual(nueva.precio_neto_pesos, round(nueva.precio_total_pesos * 100 / 120))
        self.assertEqual(nueva.precio_neto_pesos + nueva.iva_pesos, nueva.precio_total_pesos)
        espera = nueva.plazo_subir_comprobante - nueva.fecha_hora_solicitud_reserva
        self.assertAlmostEqual(espera.total_seconds(), 2 * 3600, delta=60)
        antigua.refresh_from_db()
        self.assertEqual((antigua.tasa_iva_aplicada, antigua.iva_pesos), (19, antigua.precio_total_pesos - round(antigua.precio_total_pesos / 1.19)))
        self.assertContains(self.client.get(reverse('reservas:detalle', args=[nueva.codigo_reserva])), 'Incluye IVA (20 %)')
        self.assertContains(self.client.get(reverse('reservas:detalle', args=[antigua.codigo_reserva])), 'Incluye IVA (19 %)')

    def test_el_iva_no_acepta_valores_fuera_de_rango_y_solo_lo_cambia_la_administradora(self):
        from reservas.models import ConfiguracionReservas
        self.client.force_login(self.admin)
        r = self.client.post(reverse('panel:configuracion_reservas'), {'tasa_iva_porcentaje': '-1', 'plazo_pago_minutos': '1440', 'cargo_tarjeta_porcentaje': '2'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ConfiguracionReservas.obtener().tasa_iva_porcentaje, 19)
        self.client.force_login(self.pilar)
        r = self.client.post(reverse('panel:configuracion_reservas'), {'tasa_iva_porcentaje': '5', 'plazo_pago_minutos': '1440', 'cargo_tarjeta_porcentaje': '2'})
        self.assertNotEqual(r.status_code, 200)
        self.assertEqual(ConfiguracionReservas.obtener().tasa_iva_porcentaje, 19)


class SoloPublicidadTests(Base):

    def test_pyme_no_formalizada_se_ve_sin_reservas_y_se_puede_apagar_desde_el_panel(self):
        from fichas.models import LugarTuristico
        rosa = LugarTuristico.objects.get(nombre_lugar__startswith='Quesos y Mermeladas')
        self.assertIn(rosa, LugarTuristico.objects.visibles_en_portal())
        ficha = self.client.get(reverse('portal:ficha_lugar', args=[rosa.pk]))
        self.assertContains(ficha, 'Solo publicidad · Contacto directo')
        self.assertFalse(ficha.context['puede_reservar'])
        rosa.emprendedor.publicidad_autorizada = False
        rosa.emprendedor.save()
        self.assertNotIn(rosa, LugarTuristico.objects.visibles_en_portal())
        rosa.emprendedor.publicidad_autorizada = True
        rosa.emprendedor.save()
        self.client.force_login(self.admin)
        self.client.post(reverse('panel:configuracion_reservas'), {'tasa_iva_porcentaje': '19', 'plazo_pago_minutos': '1440', 'cargo_tarjeta_porcentaje': '2'})
        visibles = LugarTuristico.objects.visibles_en_portal()
        self.assertNotIn(rosa, visibles)
        self.assertIn(self.robles.lugar, visibles)

    def test_sin_telefono_ni_whatsapp_una_pyme_de_solo_publicidad_no_puede_publicar(self):
        from fichas.models import LugarTuristico
        from fichas.views import requisitos_publicar
        rosa = LugarTuristico.objects.get(nombre_lugar__startswith='Quesos y Mermeladas')
        self.assertEqual(requisitos_publicar(rosa), [])
        self.client.force_login(Usuario.objects.get(correo_usuario='rosa@quesos.cl'))
        self.assertContains(self.client.get(reverse('portal:ficha_lugar', args=[rosa.pk])), 'https://wa.me/56965432109')
        rosa.whatsapp_lugar = rosa.telefono_lugar = ''
        self.assertTrue(any('teléfono o el WhatsApp' in f for f in requisitos_publicar(rosa)))


class CampanasYCuponesTests(Base):

    def campana(self, valor=5, **extra):
        from contenido.models import CampanaDescuento
        ahora = timezone.now()
        return CampanaDescuento.objects.create(
            nombre_campana='Black Friday', tipo_descuento='porcentaje', valor_descuento=valor, administradora=self.admin,
            fecha_hora_inicio_campana=ahora - datetime.timedelta(hours=1), fecha_hora_fin_campana=ahora + datetime.timedelta(days=4), **extra)

    def test_la_pyme_se_suma_sola_y_el_descuento_se_aplica(self):
        from contenido.models import CampanaDescuento
        campana = self.campana()
        lugar = self.robles.lugar
        self.assertIsNone(CampanaDescuento.vigente_para(lugar))
        self.client.force_login(self.pilar)
        pagina = self.client.get(reverse('fichas:campanas_y_cupones'))
        self.assertContains(pagina, 'Black Friday')
        self.assertContains(pagina, 'Sumar mi lugar')
        self.assertContains(pagina, 'que es lo que recibirías')
        self.client.post(reverse('fichas:participar_campana', args=[campana.pk, lugar.pk]), {'accion': 'sumar'})
        self.assertEqual(CampanaDescuento.vigente_para(lugar), campana)
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.admin, tipo_aviso='respuesta_promocion').exists())
        self.assertContains(self.client.get(reverse('portal:ofertas')), lugar.nombre_lugar)
        reserva = self.reservar()
        self.assertEqual(reserva.campana_descuento, campana)
        total = reserva.precio_total_pesos
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:participar_campana', args=[campana.pk, lugar.pk]), {'accion': 'salir'})
        self.assertIsNone(CampanaDescuento.vigente_para(lugar))
        reserva.refresh_from_db()
        self.assertEqual(reserva.precio_total_pesos, total)

    def test_la_administradora_invita_y_no_hay_descuento_hasta_que_la_pyme_acepta(self):
        from contenido.models import CampanaDescuento
        from gestion.models import LugarEnCampana
        lugar = self.robles.lugar
        ahora = timezone.localtime()
        self.client.force_login(self.admin)
        self.client.post(reverse('panel:contenido_crear', args=['campanas']), {
            'nombre_campana': 'Black Friday', 'tipo_descuento': 'porcentaje', 'valor_descuento': 5, 'campana_activa': 'on',
            'fecha_hora_inicio_campana': (ahora - datetime.timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'),
            'fecha_hora_fin_campana': (ahora + datetime.timedelta(days=4)).strftime('%Y-%m-%dT%H:%M'), 'lugares': [lugar.pk]})
        entrada = LugarEnCampana.objects.get(lugar=lugar)
        self.assertEqual(entrada.estado_participacion, 'invitada')
        self.assertIsNone(CampanaDescuento.vigente_para(lugar))
        self.assertNotContains(self.client.get(reverse('portal:ofertas')), lugar.nombre_lugar)
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.pilar, tipo_aviso='invitacion_campana').exists())
        self.client.force_login(self.pilar)
        self.assertContains(self.client.get(reverse('fichas:panel')), 'espera tu respuesta')
        self.client.post(reverse('fichas:participar_campana', args=[entrada.campana_descuento_id, lugar.pk]), {'accion': 'sumar'})
        self.assertIsNotNone(CampanaDescuento.vigente_para(lugar))
        campana = entrada.campana_descuento
        self.client.force_login(self.admin)
        self.client.post(reverse('panel:contenido_editar', args=['campanas', campana.pk]), {
            'nombre_campana': 'Black Friday', 'tipo_descuento': 'porcentaje', 'valor_descuento': 15, 'campana_activa': 'on',
            'fecha_hora_inicio_campana': timezone.localtime(campana.fecha_hora_inicio_campana).strftime('%Y-%m-%dT%H:%M'),
            'fecha_hora_fin_campana': timezone.localtime(campana.fecha_hora_fin_campana).strftime('%Y-%m-%dT%H:%M'), 'lugares': [lugar.pk]})
        self.assertIsNone(CampanaDescuento.vigente_para(lugar))

    def test_un_lugar_de_solo_publicidad_no_se_puede_sumar(self):
        from fichas.models import LugarTuristico
        campana = self.campana()
        rosa = LugarTuristico.objects.get(nombre_lugar__startswith='Quesos y Mermeladas')
        self.client.force_login(Usuario.objects.get(correo_usuario='rosa@quesos.cl'))
        self.assertContains(self.client.get(reverse('fichas:campanas_y_cupones')), 'necesitas un lugar publicado que reciba reservas')
        r = self.client.post(reverse('fichas:participar_campana', args=[campana.pk, rosa.pk]), {'accion': 'sumar'})
        self.assertEqual(r.status_code, 404)

    def test_otra_pyme_no_puede_sumar_un_lugar_ajeno(self):
        campana = self.campana()
        self.client.force_login(Usuario.objects.get(correo_usuario='claudia@huicalafquen.cl'))
        r = self.client.post(reverse('fichas:participar_campana', args=[campana.pk, self.robles.lugar.pk]), {'accion': 'sumar'})
        self.assertEqual(r.status_code, 404)

    def test_el_cupon_funciona_solo_cuando_la_pyme_lo_acepta(self):
        from gestion.models import Cupon
        from reservas.forms import buscar_cupon
        self.client.force_login(self.admin)
        self.client.post(reverse('panel:contenido_crear', args=['cupones']), {
            'codigo_cupon': 'GRUPOLAJA', 'tipo_descuento': 'porcentaje', 'valor_descuento': 10,
            'alcance_cupon': 'todas_las_cabanas_de_un_emprendedor', 'emprendedor': self.robles.lugar.emprendedor_id,
            'fecha_hora_inicio_cupon': timezone.localtime().strftime('%Y-%m-%dT%H:%M'), 'cupon_activo': 'on'})
        cupon = Cupon.objects.get(codigo_cupon='GRUPOLAJA')
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.pilar, tipo_aviso='cupon_por_aceptar').exists())
        self.assertEqual(buscar_cupon('GRUPOLAJA', self.robles)[1], 'Ese cupón todavía no está activo.')
        self.client.force_login(self.pilar)
        self.assertContains(self.client.get(reverse('fichas:campanas_y_cupones')), 'Falta tu respuesta')
        self.client.post(reverse('fichas:responder_cupon', args=[cupon.pk]), {'accion': 'aceptar'})
        self.assertEqual(buscar_cupon('GRUPOLAJA', self.robles), (cupon, None))
        self.client.force_login(self.admin)
        self.client.post(reverse('panel:contenido_editar', args=['cupones', cupon.pk]), {
            'codigo_cupon': 'GRUPOLAJA', 'tipo_descuento': 'porcentaje', 'valor_descuento': 30,
            'alcance_cupon': 'todas_las_cabanas_de_un_emprendedor', 'emprendedor': self.robles.lugar.emprendedor_id,
            'fecha_hora_inicio_cupon': timezone.localtime(cupon.fecha_hora_inicio_cupon).strftime('%Y-%m-%dT%H:%M'), 'cupon_activo': 'on'})
        cupon.refresh_from_db()
        self.assertEqual(cupon.valor_descuento, 30)
        self.assertIsNone(cupon.fecha_hora_aceptacion_pyme)
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:responder_cupon', args=[cupon.pk]), {'accion': 'rechazar'})
        cupon.refresh_from_db()
        self.assertFalse(cupon.cupon_activo)
        self.assertEqual(buscar_cupon('GRUPOLAJA', self.robles)[1], 'Ese cupón no existe o ya no está vigente.')

    def test_el_panel_ya_no_ofrece_cupones_para_todas_las_cabanas_de_biotour(self):
        self.client.force_login(self.admin)
        self.assertNotContains(self.client.get(reverse('panel:contenido_crear', args=['cupones'])), 'value="todas_las_cabanas_de_biotour"')


class CorreccionesRevisionTests(Base):

    def test_al_cancelar_se_anula_la_propuesta_de_otra_fecha_y_ya_no_se_puede_aceptar(self):
        from .models import ReprogramacionReserva
        reserva = self.reservar()
        self.subir(reserva)
        servicios.aceptar(reserva, self.pilar)
        reserva.refresh_from_db()
        nueva = reserva.fecha_llegada + datetime.timedelta(days=10)
        servicios.proponer_reprogramacion(reserva, self.pilar, 'Lluvia', llegada=nueva, salida=nueva + datetime.timedelta(days=2))
        servicios.cancelar(reserva, opciones.QuienCancelaReserva.VIAJERO, self.camila, 'Cambio de planes')
        reserva.refresh_from_db()
        self.assertEqual(ReprogramacionReserva.objects.get(reserva=reserva).estado_reprogramacion, 'anulada')
        self.assertIsNone(reserva.reprogramacion_pendiente)
        with self.assertRaises(servicios.NoSePuede):
            servicios.aceptar_reprogramacion(reserva, self.camila)
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, reserva.fecha_llegada), (E.CANCELADA, self.llegada))

    def test_aceptar_exige_una_reserva_vigente_aunque_quede_una_propuesta_abierta(self):
        from .models import ReprogramacionReserva
        reserva = self.reservar()
        self.subir(reserva)
        servicios.aceptar(reserva, self.pilar)
        reserva.refresh_from_db()
        nueva = reserva.fecha_llegada + datetime.timedelta(days=10)
        servicios.proponer_reprogramacion(reserva, self.pilar, 'Lluvia', llegada=nueva, salida=nueva + datetime.timedelta(days=2))
        Reserva.objects.filter(pk=reserva.pk).update(estado_reserva=E.EXPIRADA)
        reserva.refresh_from_db()
        for responder in (servicios.aceptar_reprogramacion, servicios.rechazar_reprogramacion):
            with self.assertRaises(servicios.NoSePuede):
                responder(reserva, self.camila)
        self.assertEqual(ReprogramacionReserva.objects.get(reserva=reserva).estado_reprogramacion, 'pendiente')

    def test_las_reservas_expiradas_o_con_pago_rechazado_no_gastan_usos_del_cupon(self):
        from gestion.models import Cupon
        from .forms import buscar_cupon
        cupon = Cupon.objects.create(
            codigo_cupon='UNAVEZ', tipo_descuento='porcentaje', valor_descuento=10, usos_maximos_cupon=1,
            alcance_cupon='todas_las_cabanas_de_un_emprendedor', emprendedor=self.robles.lugar.emprendedor,
            fecha_hora_inicio_cupon=timezone.now(), fecha_hora_aceptacion_pyme=timezone.now(), administradora=self.admin)
        reserva = self.reservar()
        Reserva.objects.filter(pk=reserva.pk).update(cupon=cupon, estado_reserva=E.EXPIRADA)
        self.assertEqual(buscar_cupon('UNAVEZ', self.robles), (cupon, None))
        Reserva.objects.filter(pk=reserva.pk).update(estado_reserva=E.PAGO_RECHAZADO)
        self.assertEqual(buscar_cupon('UNAVEZ', self.robles), (cupon, None))
        Reserva.objects.filter(pk=reserva.pk).update(estado_reserva=E.ACEPTADA)
        self.assertEqual(buscar_cupon('UNAVEZ', self.robles)[1], 'Ese cupón ya se usó todas las veces que permitía.')

    def test_feriados_moviles_de_chile(self):
        f = plazos.feriados
        self.assertIn(datetime.date(2023, 6, 26), f(2023))
        self.assertNotIn(datetime.date(2023, 6, 29), f(2023))
        self.assertIn(datetime.date(2023, 10, 9), f(2023))
        self.assertIn(datetime.date(2023, 10, 27), f(2023))
        self.assertIn(datetime.date(2024, 9, 20), f(2024))
        self.assertIn(datetime.date(2024, 6, 20), f(2024))
        self.assertIn(datetime.date(2025, 6, 20), f(2025))
        self.assertIn(datetime.date(2027, 6, 28), f(2027))
        self.assertIn(datetime.date(2030, 11, 1), f(2030))
        self.assertIn(datetime.date(2028, 10, 27), f(2028))
        self.assertIn(datetime.date(2029, 11, 2), f(2029))


class SegundaRevisionTests(Base):
    def test_una_invitacion_sin_aceptar_no_cuenta_como_cruce(self):
        from contenido.models import CampanaDescuento
        from gestion.cruces import cruces_de_la_campana, cruces_del_cupon
        from gestion.models import Cupon, LugarEnCampana
        ahora = timezone.now()
        campana = CampanaDescuento.objects.create(
            nombre_campana='Verano', tipo_descuento='porcentaje', valor_descuento=15, administradora=self.admin,
            fecha_hora_inicio_campana=ahora, fecha_hora_fin_campana=ahora + datetime.timedelta(days=30))
        entrada = LugarEnCampana.objects.create(campana_descuento=campana, lugar=self.robles.lugar, estado_participacion='invitada')
        cupon = Cupon.objects.create(codigo_cupon='CRUCE', tipo_descuento='porcentaje', valor_descuento=10,
                                     alcance_cupon='todas_las_cabanas_de_un_emprendedor', emprendedor=self.robles.lugar.emprendedor,
                                     fecha_hora_inicio_cupon=ahora, administradora=self.admin)
        self.assertEqual(cruces_del_cupon(cupon), [])
        self.assertEqual(cruces_de_la_campana(campana), [])
        entrada.estado_participacion = 'aceptada'
        entrada.save()
        self.assertTrue(cruces_del_cupon(cupon))
        self.assertTrue(cruces_de_la_campana(campana))

    def test_revisar_reporte_con_una_accion_desconocida_no_hace_nada(self):
        evaluacion = Evaluacion.objects.filter(reserva__lugar=self.robles.lugar, estado_evaluacion='publicada').first()
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:reportar_evaluacion', args=[evaluacion.pk]), {'motivo': 'No corresponde a una estadía real.'})
        self.client.force_login(self.admin)
        self.client.post(reverse('panel:revisar_reporte', args=[evaluacion.pk]), {'accion': 'cualquier_cosa', 'motivo': 'x'})
        evaluacion.refresh_from_db()
        self.assertEqual(evaluacion.estado_evaluacion, 'publicada')
        self.assertFalse(Aviso.objects.filter(usuario_destinatario=self.pilar, tipo_aviso='reporte_resuelto').exists())
        self.assertContains(self.client.get(reverse('panel:evaluaciones')), 'No corresponde a una estadía real.')


from unittest import mock

from django.test import override_settings


class MercadoPagoReservasTests(Base):

    def reservar_con_tarjeta(self, llegada=None):
        llegada = llegada or self.llegada
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:nueva_unidad', args=[self.robles.pk]), {
            'llegada': llegada.isoformat(), 'salida': (llegada + datetime.timedelta(days=2)).isoformat(), 'adultos': 2, 'ninos': 0})
        if r.url == reverse('reservas:paso_adicionales'):
            self.client.post(reverse('reservas:paso_adicionales'), {})
        pagina = self.client.get(reverse('reservas:paso_revisar'))
        self.assertContains(pagina, 'Mercado Pago (tarjeta)')
        self.client.post(reverse('reservas:paso_revisar'), {'acepto': 'on', 'confirmar': '1', 'medio_pago': 'mercado_pago'})
        return Reserva.objects.filter(viajero__usuario=self.camila).latest('fecha_hora_solicitud_reserva')

    def test_demo_pago_aprobado_confirma_la_reserva_y_manda_el_voucher(self):
        reserva = self.reservar_con_tarjeta()
        self.assertEqual((reserva.medio_pago_reserva, reserva.estado_reserva, reserva.estado_pago_mercado_pago),
                         ('mercado_pago', E.ESPERANDO_PAGO, 'pendiente'))
        base = 2 * self.robles.precio_base_pesos
        self.assertEqual(reserva.cargo_procesamiento_pesos, round(base * 0.02))
        self.assertEqual(reserva.precio_total_pesos, base + reserva.cargo_procesamiento_pesos)
        self.assertEqual(reserva.precio_neto_pesos + reserva.iva_pesos, base)
        self.assertFalse(reserva.espera_comprobante)
        detalle = self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva]))
        self.assertContains(detalle, 'Pagar con Mercado Pago')
        self.assertNotContains(detalle, 'Ahora, haz la transferencia')
        r = self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        self.assertRedirects(r, reverse('reservas:pago_simulado', args=[reserva.codigo_reserva]))
        self.assertContains(self.client.get(r.url), 'No se mueve dinero')
        mail.outbox.clear()
        self.client.post(r.url, {'resultado': 'aprobado'})
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, reserva.estado_pago_mercado_pago), (E.ACEPTADA, 'aprobado'))
        self.assertTrue(reserva.id_pago_mercado_pago.startswith('DEMO-'))
        with self.settings(MP_MODE='test', MP_ACCESS_TOKEN='TEST-token', MP_TEST_USER_ID='123'):
            pagina = self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])).content.decode()
        self.assertIn('(simulado)', pagina)
        self.assertNotIn('(ambiente de prueba)', pagina)
        self.assertIsNotNone(reserva.fecha_limite_evaluacion)
        self.assertTrue(any('camila@correo.cl' in m.to for m in mail.outbox))
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.pilar, tipo_aviso='reserva_nueva', reserva=reserva).exists())
        self.assertContains(self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])), 'pagado el')

    def test_demo_pago_rechazado_permite_reintentar_y_luego_vence(self):
        reserva = self.reservar_con_tarjeta()
        self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        self.client.post(reverse('reservas:pago_simulado', args=[reserva.codigo_reserva]), {'resultado': 'rechazado'})
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, reserva.estado_pago_mercado_pago), (E.ESPERANDO_PAGO, 'rechazado'))
        self.assertContains(self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])), 'no se aprobó')
        self.assertGreaterEqual(servicios.expirar_sin_comprobante(timezone.now() + datetime.timedelta(days=3)), 1)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.EXPIRADA)
        self.assertIn('Mercado Pago', reserva.motivo_cancelacion)

    def test_no_se_puede_subir_un_comprobante_a_una_reserva_de_mercado_pago(self):
        reserva = self.reservar_con_tarjeta()
        r = self.subir(reserva)
        self.assertContains(r, 'ya no espera un comprobante')
        self.assertEqual(reserva.estado_reserva, E.ESPERANDO_PAGO)

    def test_cancelar_una_reserva_pagada_registra_la_devolucion_por_mercado_pago(self):
        reserva = self.reservar_con_tarjeta()
        self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        self.client.post(reverse('reservas:pago_simulado', args=[reserva.codigo_reserva]), {'resultado': 'aprobado'})
        reserva.refresh_from_db()
        servicios.cancelar(reserva, opciones.QuienCancelaReserva.EMPRENDEDOR, self.pilar, 'Corte de camino')
        reserva.refresh_from_db()
        self.assertEqual((reserva.monto_devolucion_pesos, reserva.estado_pago_mercado_pago), (reserva.precio_total_pesos, 'reembolsado'))
        self.assertIsNotNone(reserva.fecha_hora_devolucion)
        self.client.force_login(self.pilar)
        self.assertNotIn(reserva, list(self.client.get(reverse('fichas:panel')).context['devoluciones']))

    def test_una_pyme_sin_tarjeta_autorizada_no_ofrece_mercado_pago(self):
        emprendedor = self.robles.lugar.emprendedor
        emprendedor.pago_tarjeta_autorizado = False
        emprendedor.save()
        self.client.force_login(self.camila)
        self.client.post(reverse('reservas:nueva_unidad', args=[self.robles.pk]), {
            'llegada': self.llegada.isoformat(), 'salida': (self.llegada + datetime.timedelta(days=2)).isoformat(), 'adultos': 2, 'ninos': 0})
        self.client.post(reverse('reservas:paso_adicionales'), {})
        self.assertNotContains(self.client.get(reverse('reservas:paso_revisar')), 'Mercado Pago (tarjeta)')
        self.client.post(reverse('reservas:paso_revisar'), {'acepto': 'on', 'confirmar': '1', 'medio_pago': 'mercado_pago'})
        self.assertFalse(Reserva.objects.filter(viajero__usuario=self.camila, medio_pago_reserva='mercado_pago').exists())

    def test_otra_persona_no_puede_pagar_ni_simular(self):
        reserva = self.reservar_con_tarjeta()
        self.client.force_login(Usuario.objects.get(correo_usuario='diego@correo.cl'))
        self.assertEqual(self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva])).status_code, 404)
        self.assertEqual(self.client.post(reverse('reservas:pago_simulado', args=[reserva.codigo_reserva]), {'resultado': 'aprobado'}).status_code, 404)

    @override_settings(MP_MODE='test', MP_ACCESS_TOKEN='TEST-token', MP_TEST_USER_ID='123')
    def test_modo_prueba_crea_la_orden_y_solo_acredita_lo_que_confirma_mercado_pago(self):
        reserva = self.reservar_con_tarjeta()
        orden_mp = {'id': 'ORDTST01ABC', 'checkout_url': 'https://www.mercadopago.cl/checkout/v1/redirect?pref=x', 'status': 'created'}
        with mock.patch('pagos.mercado_pago.crear_orden', return_value=orden_mp) as crear:
            r = self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.url, orden_mp['checkout_url'])
        enviado = crear.call_args[0][2]
        self.assertEqual((enviado['total_amount'], enviado['external_reference']), (str(reserva.precio_total_pesos), reserva.codigo_reserva))
        pendiente = {'id': 'ORDTST01ABC', 'external_reference': reserva.codigo_reserva, 'currency': 'CLP', 'status': 'action_required',
                     'status_detail': 'waiting_payment', 'total_amount': str(reserva.precio_total_pesos), 'total_paid_amount': '0'}
        with mock.patch('pagos.mercado_pago.consultar_orden', return_value=pendiente):
            self.client.get(reverse('reservas:retorno_mercado_pago', args=[reserva.codigo_reserva]))
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.ESPERANDO_PAGO)
        raro = dict(pendiente, status='processed', status_detail='accredited', total_paid_amount='1000')
        with mock.patch('pagos.mercado_pago.consultar_orden', return_value=raro):
            self.client.post(reverse('reservas:consultar_mercado_pago', args=[reserva.codigo_reserva]))
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.ESPERANDO_PAGO)
        pagado = dict(raro, total_paid_amount=str(reserva.precio_total_pesos))
        with mock.patch('pagos.mercado_pago.consultar_orden', return_value=pagado):
            self.client.post(reverse('reservas:consultar_mercado_pago', args=[reserva.codigo_reserva]))
            self.client.post(reverse('reservas:consultar_mercado_pago', args=[reserva.codigo_reserva]))
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, reserva.id_pago_mercado_pago), (E.ACEPTADA, 'ORDTST01ABC'))
        self.assertEqual(reserva.eventos.filter(accion_reserva='Pagada con Mercado Pago y confirmada').count(), 1)

    @override_settings(MP_MODE='test', MP_ACCESS_TOKEN='TEST-token', MP_TEST_USER_ID='123')
    def test_modo_prueba_la_pagina_simulada_no_existe(self):
        reserva = self.reservar_con_tarjeta()
        detalle = reverse('reservas:detalle', args=[reserva.codigo_reserva])
        self.assertRedirects(self.client.get(reverse('reservas:pago_simulado', args=[reserva.codigo_reserva])), detalle)
        self.assertRedirects(self.client.post(reverse('reservas:pago_simulado', args=[reserva.codigo_reserva]),
                                              {'resultado': 'aprobado'}), detalle)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.ESPERANDO_PAGO)

    @override_settings(MP_MODE='test', MP_ACCESS_TOKEN='TEST-token', MP_TEST_USER_ID='123')
    def test_modo_prueba_abre_el_pago_en_otra_pestana_y_deja_ya_pague(self):
        reserva = self.reservar_con_tarjeta()
        pagina = self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])).content.decode()
        self.assertIn('target="_blank" rel="noopener"', pagina)
        self.assertIn('Ya pagué, revisar el pago', pagina)
        with self.settings(MP_MODE='demo'):
            pagina = self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])).content.decode()
        self.assertNotIn('target="_blank" rel="noopener"', pagina)

    def test_la_administradora_cambia_el_cargo_por_tarjeta(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('panel:configuracion_reservas'), {
            'tasa_iva_porcentaje': '19', 'plazo_pago_minutos': '1440', 'cargo_tarjeta_porcentaje': '3.5',
            'publicaciones_informativas_habilitadas': 'on'})
        reserva = self.reservar_con_tarjeta()
        self.assertEqual(reserva.cargo_procesamiento_pesos, round(2 * self.robles.precio_base_pesos * 0.035))

    @override_settings(MP_MODE='test', MP_ACCESS_TOKEN='TEST-token', MP_TEST_USER_ID='123', MP_WEBHOOK_SECRET='secreto')
    def test_el_aviso_de_mercado_pago_tambien_confirma_reservas(self):
        import hashlib
        import hmac
        import json
        reserva = self.reservar_con_tarjeta()
        orden_mp = {'id': 'ORDTST02XYZ', 'checkout_url': 'https://www.mercadopago.cl/checkout/v1/redirect?pref=y', 'status': 'created'}
        with mock.patch('pagos.mercado_pago.crear_orden', return_value=orden_mp):
            self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        import time
        ts = str(int(time.time()))
        firma = hmac.new(b'secreto', f'id:ordtst02xyz;request-id:req-1;ts:{ts};'.encode(), hashlib.sha256).hexdigest()
        pagado = {'id': 'ORDTST02XYZ', 'external_reference': reserva.codigo_reserva, 'currency': 'CLP', 'status': 'processed',
                  'status_detail': 'accredited', 'total_amount': str(reserva.precio_total_pesos),
                  'total_paid_amount': str(reserva.precio_total_pesos)}
        with mock.patch('pagos.mercado_pago.consultar_orden', return_value=pagado):
            r = self.client.post(reverse('pagos:aviso_mercado_pago') + '?data.id=ORDTST02XYZ',
                                 data=json.dumps({'type': 'order', 'data': {'id': 'ORDTST02XYZ'}}), content_type='application/json',
                                 HTTP_X_SIGNATURE=f'ts={ts},v1={firma}', HTTP_X_REQUEST_ID='req-1')
        self.assertEqual(r.status_code, 200)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.ACEPTADA)


class MercadoPagoRevisionTests(MercadoPagoReservasTests.__bases__[0]):
    reservar_con_tarjeta = MercadoPagoReservasTests.reservar_con_tarjeta

    def pagar_demo(self, reserva):
        self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        self.client.post(reverse('reservas:pago_simulado', args=[reserva.codigo_reserva]), {'resultado': 'aprobado'})
        reserva.refresh_from_db()

    def test_los_mensajes_de_cancelacion_hablan_de_la_tarjeta(self):
        reserva = self.reservar_con_tarjeta()
        self.pagar_demo(reserva)
        self.assertContains(self.client.get(reverse('reservas:cancelar', args=[reserva.codigo_reserva])), 'se devuelve a tu tarjeta')
        r = self.client.post(reverse('reservas:cancelar', args=[reserva.codigo_reserva]), {'motivo': 'Cambio de planes', 'confirmo': 'on'}, follow=True)
        self.assertContains(r, 'a la tarjeta con que pagaste en Mercado Pago')
        self.assertNotContains(r, 'El lugar te devolverá')

    def test_la_pyme_no_recibe_la_instruccion_de_transferir(self):
        reserva = self.reservar_con_tarjeta()
        self.pagar_demo(reserva)
        self.client.force_login(self.pilar)
        r = self.client.post(reverse('fichas:cancelar_reserva', args=[reserva.codigo_reserva]), {'motivo': 'Corte de luz'}, follow=True)
        self.assertContains(r, 'no tienes que transferir nada')

    def test_la_pagina_simulada_respeta_el_plazo_y_no_acepta_valores_raros(self):
        reserva = self.reservar_con_tarjeta()
        self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        self.client.post(reverse('reservas:pago_simulado', args=[reserva.codigo_reserva]), {'resultado': 'cualquier_cosa'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_pago_mercado_pago, 'pendiente')
        Reserva.objects.filter(pk=reserva.pk).update(plazo_subir_comprobante=timezone.now() - datetime.timedelta(minutes=1))
        self.client.post(reverse('reservas:pago_simulado', args=[reserva.codigo_reserva]), {'resultado': 'aprobado'})
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, reserva.estado_pago_mercado_pago), (E.ESPERANDO_PAGO, 'pendiente'))

    @override_settings(MP_MODE='test', MP_ACCESS_TOKEN='TEST-token', MP_TEST_USER_ID='123')
    def test_un_pago_que_llega_despues_de_expirar_se_detecta_y_se_avisa(self):
        reserva = self.reservar_con_tarjeta()
        orden_mp = {'id': 'ORDTST03LATE', 'checkout_url': 'https://www.mercadopago.cl/checkout/v1/redirect?pref=z', 'status': 'created'}
        with mock.patch('pagos.mercado_pago.crear_orden', return_value=orden_mp):
            self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        servicios.expirar_sin_comprobante(timezone.now() + datetime.timedelta(days=3))
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.EXPIRADA)
        pagado = {'id': 'ORDTST03LATE', 'external_reference': reserva.codigo_reserva, 'currency': 'CLP', 'status': 'processed',
                  'status_detail': 'accredited', 'total_amount': str(reserva.precio_total_pesos),
                  'total_paid_amount': str(reserva.precio_total_pesos)}
        salida = StringIO()
        with mock.patch('pagos.mercado_pago.consultar_orden', return_value=pagado):
            call_command('conciliar_pagos', stdout=salida)
        self.assertIn('Reservas confirmadas: 0.', salida.getvalue())
        self.assertIn('hay que devolverlos): 1.', salida.getvalue())
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, reserva.estado_pago_mercado_pago), (E.EXPIRADA, 'aprobado'))
        self.assertTrue(Aviso.objects.filter(usuario_destinatario=self.admin, tipo_aviso='pago_fuera_de_plazo').exists())

    def test_rechazar_otra_fecha_de_una_reserva_pagada_con_tarjeta(self):
        reserva = self.reservar_con_tarjeta()
        self.pagar_demo(reserva)
        nueva = reserva.fecha_llegada + datetime.timedelta(days=10)
        servicios.proponer_reprogramacion(reserva, self.pilar, 'Lluvia', llegada=nueva, salida=nueva + datetime.timedelta(days=2))
        self.assertContains(self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva])), 'se devuelve a tu tarjeta (Mercado Pago)')
        self.client.post(reverse('reservas:responder_reprogramacion', args=[reserva.codigo_reserva]), {'accion': 'otra_cosa'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.ACEPTADA)
        r = self.client.post(reverse('reservas:responder_reprogramacion', args=[reserva.codigo_reserva]), {'accion': 'rechazar'}, follow=True)
        self.assertContains(r, 'a la tarjeta con que pagaste en Mercado Pago')
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, reserva.estado_pago_mercado_pago), (E.CANCELADA, 'reembolsado'))

    def _pagar_en_prueba(self, id_orden):
        reserva = self.reservar_con_tarjeta()
        orden_mp = {'id': id_orden, 'checkout_url': 'https://www.mercadopago.cl/checkout/v1/redirect?pref=w', 'status': 'created'}
        with mock.patch('pagos.mercado_pago.crear_orden', return_value=orden_mp):
            self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        reserva.refresh_from_db()
        pagado = {'id': id_orden, 'external_reference': reserva.codigo_reserva, 'currency': 'CLP', 'status': 'processed',
                  'status_detail': 'accredited', 'total_amount': str(reserva.precio_total_pesos),
                  'total_paid_amount': str(reserva.precio_total_pesos)}
        with mock.patch('pagos.mercado_pago.consultar_orden', return_value=pagado):
            self.client.post(reverse('reservas:consultar_mercado_pago', args=[reserva.codigo_reserva]))
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_reserva, E.ACEPTADA)
        return reserva, pagado

    @override_settings(MP_MODE='test', MP_ACCESS_TOKEN='TEST-token', MP_TEST_USER_ID='123')
    def test_una_consulta_repetida_no_deshace_el_reembolso_ni_avisa_en_falso(self):
        reserva, pagado = self._pagar_en_prueba('ORDTST04REEMB')
        servicios.cancelar(reserva, opciones.QuienCancelaReserva.EMPRENDEDOR, self.pilar, 'Corte de camino')
        reserva.refresh_from_db()
        fecha_pago = reserva.fecha_hora_pago_mercado_pago
        self.assertEqual(reserva.estado_pago_mercado_pago, 'reembolsado')
        with mock.patch('pagos.mercado_pago.consultar_orden', return_value=pagado):
            self.client.get(reverse('reservas:retorno_mercado_pago', args=[reserva.codigo_reserva]))
            r = self.client.post(reverse('reservas:consultar_mercado_pago', args=[reserva.codigo_reserva]), follow=True)
        self.assertContains(r, 'ya estaba registrado')
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, reserva.estado_pago_mercado_pago), (E.CANCELADA, 'reembolsado'))
        self.assertEqual(reserva.fecha_hora_pago_mercado_pago, fecha_pago)
        self.assertFalse(Aviso.objects.filter(tipo_aviso='pago_fuera_de_plazo').exists())

    @override_settings(MP_MODE='test', MP_ACCESS_TOKEN='TEST-token', MP_TEST_USER_ID='123')
    def test_consultar_una_reserva_pagada_que_termino_no_promete_una_devolucion(self):
        reserva, pagado = self._pagar_en_prueba('ORDTST05NOSHOW')
        Reserva.objects.filter(pk=reserva.pk).update(estado_reserva=E.NO_SE_PRESENTO)
        with mock.patch('pagos.mercado_pago.consultar_orden', return_value=pagado):
            r = self.client.post(reverse('reservas:consultar_mercado_pago', args=[reserva.codigo_reserva]), follow=True)
        self.assertNotContains(r, 'te va a devolver el dinero')
        self.assertContains(r, 'ya estaba registrado')
        self.assertFalse(Aviso.objects.filter(tipo_aviso='pago_fuera_de_plazo').exists())


class PlazoDeLaDemoTests(Base):
    def test_la_reserva_de_diego_de_la_demo_tiene_plazo_y_la_frase_sale_completa(self):
        reserva = Reserva.objects.get(viajero__usuario__correo_usuario='diego@correo.cl', estado_reserva=E.ESPERANDO_PAGO)
        self.assertIsNotNone(reserva.plazo_subir_comprobante)
        self.client.force_login(Usuario.objects.get(correo_usuario='diego@correo.cl'))
        r = self.client.get(reverse('reservas:detalle', args=[reserva.codigo_reserva]))
        self.assertContains(r, 'y sube el comprobante antes del <strong>')
        self.assertNotContains(r, 'antes del <strong></strong>')
