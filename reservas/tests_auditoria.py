import datetime
import hashlib
import hmac
import json
import time
from unittest import mock

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from catalogos import opciones
from cuentas.models import Usuario
from gestion.models import Cupon, LugarEnCampana

from . import pago_mercado_pago, plazos, reglas, servicios
from .models import Reserva
from .tests_equipo_b_v11 import Base, pdf

E = opciones.EstadoReserva


class DisponibilidadPorNocheTests(Base):

    def setUp(self):
        self.robles.tipo_ocupacion = opciones.TipoOcupacion.POR_CUPOS
        self.robles.capacidad_personas = 4
        self.robles.save()

    def _reserva(self, llegada, salida, adultos):
        return Reserva.objects.create(
            viajero=self.camila.viajero, lugar=self.robles.lugar, unidad_reservable=self.robles,
            fecha_llegada=llegada, fecha_salida=salida, hora_ingreso_reserva=self.robles.hora_ingreso,
            hora_salida_reserva=self.robles.hora_salida, cantidad_adultos=adultos, cantidad_ninos=0,
            precio_total_pesos=10000, estado_reserva=E.ACEPTADA,
            politica_cancelacion_al_reservar=self.robles.lugar.politica_cancelacion)

    def test_reservas_que_no_coinciden_la_misma_noche_no_se_suman(self):
        d1 = self.llegada
        self._reserva(d1, d1 + datetime.timedelta(days=1), 2)
        self._reserva(d1 + datetime.timedelta(days=1), d1 + datetime.timedelta(days=2), 2)
        self.assertTrue(reglas.unidad_disponible(self.robles, d1, d1 + datetime.timedelta(days=2), 2))
        self.assertFalse(reglas.unidad_disponible(self.robles, d1, d1 + datetime.timedelta(days=2), 3))

    def test_una_jornada_existente_ocupa_su_dia(self):
        d1 = self.llegada
        self.robles.tipo_ocupacion = opciones.TipoOcupacion.OCUPACION_COMPLETA
        self.robles.save()
        self._reserva(d1, d1, 2)
        self.assertFalse(reglas.unidad_disponible(self.robles, d1, d1 + datetime.timedelta(days=1), 2))


class AforoDeActividadesTests(Base):

    def setUp(self):
        a = self.trekking
        a.tipo_ocupacion, a.capacidad_personas, a.duracion_minutos = opciones.TipoOcupacion.POR_CUPOS, 10, 120
        a.hora_inicio_operacion, a.hora_fin_operacion = datetime.time(9, 0), datetime.time(18, 0)
        a.save()
        self.dia = self.llegada

    def _grupo(self, hora, personas):
        return Reserva.objects.create(
            viajero=self.camila.viajero, lugar=self.trekking.lugar, servicio_recreativo=self.trekking,
            fecha_actividad=self.dia, hora_inicio_actividad=hora, hora_fin_actividad=self.trekking.hora_termino(hora),
            cantidad_adultos=personas, cantidad_ninos=0, precio_total_pesos=1000, estado_reserva=E.ACEPTADA,
            politica_cancelacion_al_reservar=self.trekking.lugar.politica_cancelacion)

    def test_un_grupo_a_las_9_ocupa_los_cupos_de_las_9_30(self):
        self._grupo(datetime.time(9, 0), 10)
        self.assertEqual(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(9, 30)), 0)
        self.assertEqual(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(11, 0)), 10)

    def test_se_usa_el_pico_de_personas_al_mismo_tiempo(self):
        self._grupo(datetime.time(9, 0), 4)
        self._grupo(datetime.time(10, 0), 4)
        self.assertEqual(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(10, 0)), 2)
        self.assertEqual(reglas.cupos_disponibles_actividad(self.trekking, self.dia, datetime.time(11, 0)), 6)

    def test_el_buscador_no_muestra_una_actividad_llena_todo_el_dia(self):
        for hora in range(9, 17):
            self._grupo(datetime.time(hora, 0), 10)
        self.assertFalse(reglas.algun_horario_libre(self.trekking, [self.dia], 1))
        self.assertTrue(reglas.algun_horario_libre(self.trekking, [self.dia + datetime.timedelta(days=1)], 1))


class CancelarSinPagoConfirmadoTests(Base):

    def test_la_pyme_confirma_si_el_pago_llego(self):
        reserva = self.reservar()
        self.subir(reserva)
        servicios.cancelar(reserva, opciones.QuienCancelaReserva.VIAJERO, self.camila, 'Cambio de planes')
        reserva.refresh_from_db()
        self.assertTrue(reserva.devolucion_por_confirmar)
        self.assertFalse(reserva.devolucion_pendiente)
        self.client.force_login(self.pilar)
        panel = self.client.get(reverse('fichas:panel'))
        self.assertContains(panel, 'Dinos si te llegó el pago')
        self.assertNotContains(panel, 'Registrar devolución')
        self.client.post(reverse('fichas:confirmar_pago_cancelada', args=[reserva.codigo_reserva]), {'accion': 'llego'})
        reserva.refresh_from_db()
        self.assertTrue(reserva.devolucion_pendiente)
        self.assertEqual(plazos.limite_devolucion(reserva), plazos.sumar_dias_habiles(timezone.localdate(), 3))

    def test_si_no_llego_no_hay_devolucion(self):
        reserva = self.reservar()
        self.subir(reserva)
        servicios.cancelar(reserva, opciones.QuienCancelaReserva.VIAJERO, self.camila, 'Cambio de planes')
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:confirmar_pago_cancelada', args=[reserva.codigo_reserva]),
                         {'accion': 'no_llego', 'nota': 'No llegó ninguna transferencia.'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.monto_devolucion_pesos, 0)
        self.assertFalse(reserva.devolucion_por_confirmar)

    def test_cancelar_dos_veces_no_da_error(self):
        reserva = self.reservar()
        self.client.force_login(self.camila)
        url = reverse('reservas:cancelar', args=[reserva.codigo_reserva])
        self.client.post(url, {'motivo': 'x', 'confirmo': 'on'})
        respuesta = self.client.post(url, {'motivo': 'x', 'confirmo': 'on'})
        self.assertEqual(respuesta.status_code, 302)
        with self.assertRaises(servicios.NoSePuede):
            servicios.cancelar(reserva, opciones.QuienCancelaReserva.VIAJERO, self.camila, 'otra vez')


class CrearReservaRevisaTodoTests(Base):

    def _cupon(self, **extra):
        datos = dict(codigo_cupon='AUDITORIA', tipo_descuento='porcentaje', valor_descuento=10,
                     alcance_cupon='todas_las_cabanas_de_un_emprendedor', emprendedor=self.robles.lugar.emprendedor,
                     fecha_hora_inicio_cupon=timezone.now() - datetime.timedelta(minutes=1),
                     fecha_hora_aceptacion_pyme=timezone.now(), administradora=self.admin)
        datos.update(extra)
        return Cupon.objects.create(**datos)

    def _hasta_el_paso_3(self):
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:nueva_unidad', args=[self.robles.pk]), {
            'llegada': self.llegada.isoformat(), 'salida': (self.llegada + datetime.timedelta(days=2)).isoformat(),
            'adultos': 2, 'ninos': 0})
        if r.url == reverse('reservas:paso_adicionales'):
            self.client.post(reverse('reservas:paso_adicionales'), {})

    def test_una_fecha_que_ya_paso_no_se_reserva(self):
        datos = {'modalidad': self.robles, 'adultos': 2, 'ninos': 0,
                 'llegada': timezone.localdate() - datetime.timedelta(days=1), 'salida': timezone.localdate() + datetime.timedelta(days=1)}
        with self.assertRaises(servicios.NoSePuede):
            servicios.crear_reserva(self.camila.viajero, datos, [])

    def test_mas_personas_que_la_capacidad_no_se_reserva(self):
        datos = {'modalidad': self.robles, 'adultos': self.robles.capacidad_personas + 1, 'ninos': 0,
                 'llegada': self.llegada, 'salida': self.llegada + datetime.timedelta(days=1)}
        with self.assertRaises(servicios.NoSePuede):
            servicios.crear_reserva(self.camila.viajero, datos, [])

    def test_un_cupon_que_se_desactivo_entre_pasos_no_se_aplica(self):
        cupon = self._cupon()
        self._hasta_el_paso_3()
        self.client.post(reverse('reservas:paso_revisar'), {'cupon': 'AUDITORIA', 'aplicar_cupon': '1'})
        Cupon.objects.filter(pk=cupon.pk).update(cupon_activo=False)
        antes = Reserva.objects.count()
        self.client.post(reverse('reservas:paso_revisar'), {'acepto': 'on', 'confirmar': '1', 'cupon': 'AUDITORIA'})
        self.assertEqual(Reserva.objects.count(), antes)

    def test_cupon_escrito_sin_aplicar_se_aplica_y_se_muestra_el_total(self):
        self._cupon()
        self._hasta_el_paso_3()
        antes = Reserva.objects.count()
        r = self.client.post(reverse('reservas:paso_revisar'), {'acepto': 'on', 'confirmar': '1', 'cupon': 'AUDITORIA'}, follow=True)
        self.assertEqual(Reserva.objects.count(), antes)
        self.assertContains(r, 'Aplicamos el cupón AUDITORIA')
        self.client.post(reverse('reservas:paso_revisar'), {'acepto': 'on', 'confirmar': '1', 'cupon': 'AUDITORIA'})
        reserva = Reserva.objects.latest('fecha_hora_solicitud_reserva')
        self.assertEqual(reserva.cupon.codigo_cupon, 'AUDITORIA')

    def test_total_en_cero_queda_confirmada_sin_pago(self):
        self._cupon(codigo_cupon='GRATIS', valor_descuento=100)
        self._hasta_el_paso_3()
        self.client.post(reverse('reservas:paso_revisar'), {'cupon': 'GRATIS', 'aplicar_cupon': '1'})
        self.client.post(reverse('reservas:paso_revisar'), {'acepto': 'on', 'confirmar': '1', 'cupon': 'GRATIS',
                                                            'medio_pago': 'mercado_pago'})
        reserva = Reserva.objects.latest('fecha_hora_solicitud_reserva')
        self.assertEqual((reserva.precio_total_pesos, reserva.estado_reserva), (0, E.ACEPTADA))
        self.assertIsNone(reserva.plazo_subir_comprobante)

    def test_la_base_rechaza_cupones_imposibles(self):
        for malo in ({'usos_maximos_cupon': 0}, {'valor_descuento': 150},
                     {'fecha_hora_fin_cupon': timezone.now() - datetime.timedelta(days=5)}):
            with self.subTest(malo), self.assertRaises(IntegrityError), transaction.atomic():
                self._cupon(codigo_cupon=f'MALO{len(str(malo))}', **malo)


class EstadosDeLaReservaTests(Base):

    def test_no_se_sube_comprobante_despues_del_plazo(self):
        reserva = self.reservar()
        Reserva.objects.filter(pk=reserva.pk).update(plazo_subir_comprobante=timezone.now() - datetime.timedelta(minutes=1))
        with self.assertRaises(servicios.NoSePuede):
            servicios.subir_comprobante(reserva, pdf())

    def test_un_error_de_otro_campo_se_muestra_tal_cual(self):
        reserva = self.reservar()
        self.client.force_login(self.camila)
        r = self.client.post(reverse('reservas:comprobante', args=[reserva.codigo_reserva]),
                             {'comprobante': pdf(), 'numero_operacion': 'x' * 200}, follow=True)
        self.assertNotContains(r, 'Elige un archivo.')

    def test_la_devolucion_se_registra_una_sola_vez(self):
        reserva = self.reservar()
        self.subir(reserva)
        servicios.aceptar(reserva, self.pilar)
        servicios.cancelar(reserva, opciones.QuienCancelaReserva.EMPRENDEDOR, self.pilar, 'Corte de camino')
        servicios.registrar_devolucion(reserva, self.pilar, pdf())
        with self.assertRaises(servicios.NoSePuede):
            servicios.registrar_devolucion(reserva, self.pilar, pdf())

    def test_el_viajero_puede_rechazar_otra_fecha_aunque_ya_paso_la_original(self):
        reserva = self.reservar()
        self.subir(reserva)
        servicios.aceptar(reserva, self.pilar)
        nueva = self.llegada + datetime.timedelta(days=10)
        servicios.proponer_reprogramacion(reserva, self.pilar, 'Lluvia', llegada=nueva, salida=nueva + datetime.timedelta(days=2))
        Reserva.objects.filter(pk=reserva.pk).update(fecha_llegada=timezone.localdate() - datetime.timedelta(days=1),
                                                     fecha_salida=timezone.localdate() + datetime.timedelta(days=1))
        reserva.refresh_from_db()
        porcentaje, monto = servicios.rechazar_reprogramacion(reserva, self.camila)
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, porcentaje), (E.CANCELADA, 100))


class CampanaQueMasDescuentaTests(Base):

    def test_un_monto_fijo_mayor_le_gana_a_un_porcentaje_chico(self):
        from contenido.models import CampanaDescuento
        ahora = timezone.now()
        comunes = dict(administradora=self.admin, fecha_hora_inicio_campana=ahora - datetime.timedelta(hours=1),
                       fecha_hora_fin_campana=ahora + datetime.timedelta(days=3))
        cinco = CampanaDescuento.objects.create(nombre_campana='5 %', tipo_descuento='porcentaje', valor_descuento=5, **comunes)
        fijo = CampanaDescuento.objects.create(nombre_campana='$50.000', tipo_descuento='monto_fijo', valor_descuento=50000, **comunes)
        for c in (cinco, fijo):
            LugarEnCampana.objects.create(campana_descuento=c, lugar=self.robles.lugar, estado_participacion='aceptada')
        calculo = reglas.calcular_total(self.robles, 2, 2, [], None, reglas.campanas_vigentes(self.robles.lugar))
        self.assertEqual(calculo['campana'], fijo)


class FeriadosLey20983Tests(TestCase):

    def test_feriados(self):
        self.assertIn(datetime.date(2027, 9, 17), plazos.feriados(2027))
        self.assertIn(datetime.date(2023, 1, 2), plazos.feriados(2023))
        self.assertNotIn(datetime.date(2026, 9, 17), plazos.feriados(2026))
        from panel.views_lugares import sumar_dias_habiles
        self.assertEqual(sumar_dias_habiles(datetime.date(2027, 9, 16), 1), datetime.date(2027, 9, 20))


@override_settings(MP_MODE='test', MP_WEBHOOK_SECRET='secreto')
class MercadoPagoConcurrenciaTests(Base):

    def test_un_rechazo_tardio_no_pisa_un_pago_aprobado(self):
        reserva = self.reservar()
        Reserva.objects.filter(pk=reserva.pk).update(medio_pago_reserva='mercado_pago', estado_pago_mercado_pago='aprobado')
        self.assertFalse(pago_mercado_pago.rechazo(reserva, None))
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado_pago_mercado_pago, 'aprobado')

    def test_un_aviso_con_ts_viejo_se_rechaza(self):
        ts = str(int(time.time()) - 3600)
        firma = hmac.new(b'secreto', f'id:ordviejo;request-id:req;ts:{ts};'.encode(), hashlib.sha256).hexdigest()
        r = self.client.post(reverse('pagos:aviso_mercado_pago') + '?data.id=ORDVIEJO',
                             data=json.dumps({'type': 'order', 'data': {'id': 'ORDVIEJO'}}), content_type='application/json',
                             HTTP_X_SIGNATURE=f'ts={ts},v1={firma}', HTTP_X_REQUEST_ID='req')
        self.assertEqual(r.status_code, 401)
        from pagos import mercado_pago
        self.assertTrue(mercado_pago.aviso_reciente(f'ts={int(time.time() * 1000)},v1=x'))


class ArchivosPrivadosTests(Base):

    def test_el_comprobante_solo_lo_ven_el_viajero_y_la_pyme(self):
        reserva = self.reservar()
        self.subir(reserva)
        comprobante = reserva.comprobante_actual
        self.assertTrue(comprobante.archivo_comprobante.url.startswith('/archivos-privados/'))
        self.assertNotIn('/media/', comprobante.archivo_comprobante.url)
        url = reverse('reservas:archivo_comprobante', args=[reserva.codigo_reserva, comprobante.pk])
        self.client.force_login(self.camila)
        r = self.client.get(url)
        self.assertEqual((r.status_code, r['Content-Type']), (200, 'application/pdf'))
        self.client.force_login(self.pilar)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_no_se_aceptan_archivos_disfrazados(self):
        from config.archivos_privados import revisar_archivo
        html = SimpleUploadedFile('devolucion.pdf', b'<html><script>alert(1)</script></html>', content_type='application/pdf')
        video = SimpleUploadedFile('foto.heic', b'\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00', content_type='image/heic')
        foto_iphone = SimpleUploadedFile('foto.heic', b'\x00\x00\x00\x18ftypheic\x00\x00\x00\x00', content_type='image/heic')
        for malo in (html, video):
            with self.subTest(malo.name), self.assertRaises(ValidationError):
                revisar_archivo(malo)
        self.assertIs(revisar_archivo(foto_iphone), foto_iphone)
        from fichas.forms import DevolucionForm
        self.assertFalse(DevolucionForm({}, {'comprobante': SimpleUploadedFile('x.html', b'<html></html>')}).is_valid())


class CuentasYSesionesTests(Base):

    def setUp(self):
        cache.clear()

    def test_una_cuenta_suspendida_pierde_su_sesion_abierta(self):
        self.client.force_login(self.camila)
        self.assertEqual(self.client.get(reverse('reservas:mis_reservas')).status_code, 200)
        Usuario.objects.filter(pk=self.camila.pk).update(estado_cuenta=opciones.EstadoCuenta.SUSPENDIDA)
        self.assertEqual(self.client.get(reverse('reservas:mis_reservas')).status_code, 302)

    def _fallar(self, correo, veces, ip='10.0.0.1'):
        for _ in range(veces):
            self.client.post(reverse('cuentas:ingresar'), {'username': correo, 'password': 'mala'}, REMOTE_ADDR=ip)

    def test_un_extrano_no_bloquea_la_cuenta_desde_otra_conexion(self):
        self._fallar('camila@correo.cl', 6, ip='10.0.0.66')
        r = self.client.post(reverse('cuentas:ingresar'), {'username': 'camila@correo.cl', 'password': 'BioTour.Demo2026'},
                             REMOTE_ADDR='10.0.0.1')
        self.assertEqual(r.status_code, 302)
        self.client.logout()
        r = self.client.post(reverse('cuentas:ingresar'), {'username': 'camila@correo.cl', 'password': 'BioTour.Demo2026'},
                             REMOTE_ADDR='10.0.0.66')
        self.assertContains(r, 'Demasiados intentos fallidos')

    def test_muchos_correos_desde_una_conexion_tambien_se_bloquea(self):
        for n in range(20):
            self._fallar(f'persona{n}@correo.cl', 1, ip='10.0.0.77')
        r = self.client.post(reverse('cuentas:ingresar'), {'username': 'camila@correo.cl', 'password': 'BioTour.Demo2026'},
                             REMOTE_ADDR='10.0.0.77')
        self.assertContains(r, 'Demasiados intentos fallidos')

    def test_un_formulario_vacio_no_cuenta_como_intento(self):
        for _ in range(6):
            self.client.post(reverse('cuentas:ingresar'), {'username': 'camila@correo.cl', 'password': ''})
        r = self.client.post(reverse('cuentas:ingresar'), {'username': 'camila@correo.cl', 'password': 'BioTour.Demo2026'})
        self.assertEqual(r.status_code, 302)

    def test_el_enlace_no_revela_si_una_cuenta_existe(self):
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode
        Usuario.objects.filter(pk=self.camila.pk).update(correo_verificado=True)
        uid = urlsafe_base64_encode(force_bytes(self.camila.pk))
        r = self.client.get(reverse('cuentas:verificar_correo', args=[uid, 'codigo-falso']), follow=True)
        self.assertNotContains(r, 'ya estaba confirmado')
        self.assertContains(r, 'El enlace no sirve')

    def test_reenviar_la_verificacion_una_vez_por_minuto(self):
        from django.core import mail
        Usuario.objects.filter(pk=self.camila.pk).update(correo_verificado=False)
        self.client.force_login(self.camila)
        mail.outbox.clear()
        self.client.post(reverse('cuentas:reenviar_verificacion'))
        self.client.post(reverse('cuentas:reenviar_verificacion'))
        self.assertEqual(len(mail.outbox), 1)


class PymeYPanelTests(Base):

    def test_una_accion_rara_no_acepta_la_campana(self):
        from contenido.models import CampanaDescuento
        ahora = timezone.now()
        campana = CampanaDescuento.objects.create(nombre_campana='Prueba', tipo_descuento='porcentaje', valor_descuento=10,
                                                  administradora=self.admin, fecha_hora_inicio_campana=ahora,
                                                  fecha_hora_fin_campana=ahora + datetime.timedelta(days=3))
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:participar_campana', args=[campana.pk, self.robles.lugar.pk]), {'accion': 'cualquier'})
        self.assertFalse(LugarEnCampana.objects.filter(campana_descuento=campana, estado_participacion='aceptada').exists())

    def test_una_respuesta_publicada_no_se_reemplaza(self):
        from .models import Evaluacion
        reserva = self.reservar()
        evaluacion = Evaluacion.objects.create(
            reserva=reserva, usuario_autor=self.camila, tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
            estrellas_generales=5, estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
            respuesta_emprendedor='Gracias', estado_respuesta_emprendedor=opciones.EstadoRespuestaEmprendedor.PUBLICADA)
        self.client.force_login(self.pilar)
        self.client.post(reverse('fichas:responder_evaluacion', args=[evaluacion.pk]), {'respuesta': 'Otro texto'})
        evaluacion.refresh_from_db()
        self.assertEqual(evaluacion.respuesta_emprendedor, 'Gracias')

    def test_la_semana_siguiente_igual_muestra_las_llegadas_de_hoy(self):
        hoy = timezone.localdate()
        Reserva.objects.create(
            viajero=self.camila.viajero, lugar=self.robles.lugar, unidad_reservable=self.robles,
            fecha_llegada=hoy, fecha_salida=hoy + datetime.timedelta(days=2), hora_ingreso_reserva=self.robles.hora_ingreso,
            hora_salida_reserva=self.robles.hora_salida, cantidad_adultos=2, cantidad_ninos=0, precio_total_pesos=1,
            estado_reserva=E.ACEPTADA, codigo_reserva='BT-HOY001',
            politica_cancelacion_al_reservar=self.robles.lugar.politica_cancelacion)
        self.client.force_login(self.pilar)
        otra_semana = (hoy + datetime.timedelta(days=21)).isoformat()
        r = self.client.get(reverse('fichas:calendario') + f'?vista=semana&semana={otra_semana}')
        self.assertContains(r, 'BT-HOY001')

    def test_un_enlace_javascript_no_se_guarda(self):
        from config.enlaces import validar_enlace
        with self.assertRaises(ValidationError):
            validar_enlace('javascript:alert(1)')
        self.assertEqual(validar_enlace('/ofertas/'), '/ofertas/')
        self.assertEqual(validar_enlace('https://www.instagram.com/p/1'), 'https://www.instagram.com/p/1')


class SegundaAuditoriaArchivosTests(Base):

    def _solicitud_con_archivo(self):
        from gestion.models import ArchivoSolicitudReincorporacion, SancionDeLugar, SolicitudReincorporacion
        sancion = SancionDeLugar.objects.create(lugar=self.robles.lugar, tipo_sancion='penalizacion', motivo_sancion='x',
                                                fecha_hora_inicio_sancion=timezone.now(), administradora=self.admin)
        solicitud = SolicitudReincorporacion.objects.create(sancion=sancion, antecedentes_mejora='x',
                                                            fecha_limite_respuesta=timezone.localdate())
        adjunto = ArchivoSolicitudReincorporacion.objects.create(
            solicitud_reincorporacion=solicitud, archivo_adjunto=SimpleUploadedFile('mejoras.pdf', b'%PDF-1.4 mejoras'))
        return solicitud, adjunto

    def test_el_administrador_de_django_abre_registros_con_archivos_privados(self):
        from postulaciones.models import DocumentoDelEmprendedor
        solicitud, adjunto = self._solicitud_con_archivo()
        emprendedor = self.robles.lugar.emprendedor
        documento = DocumentoDelEmprendedor.objects.create(
            emprendedor=emprendedor, tipo_documento='Inicio de actividades',
            archivo_documento=SimpleUploadedFile('sii.pdf', b'%PDF-1.4 sii'))
        self.client.force_login(self.admin)
        for url in (reverse('admin:gestion_solicitudreincorporacion_change', args=[solicitud.pk]),
                    reverse('admin:cuentas_emprendedor_change', args=[emprendedor.pk]),
                    reverse('admin:postulaciones_documentodelemprendedor_change', args=[documento.pk])):
            with self.subTest(url):
                self.assertEqual(self.client.get(url).status_code, 200)
        r = self.client.get(adjunto.archivo_adjunto.url)
        self.assertEqual((r.status_code, r['Content-Type']), (200, 'application/pdf'))
        self.client.force_login(self.camila)
        self.assertEqual(self.client.get(adjunto.archivo_adjunto.url).status_code, 404)
        self.assertEqual(self.client.get('/archivos-privados/../../config/settings.py').status_code, 404)

    def test_la_descarga_lleva_la_extension_del_archivo(self):
        reserva = self.reservar()
        self.subir(reserva)
        self.client.force_login(self.camila)
        r = self.client.get(reverse('reservas:archivo_comprobante', args=[reserva.codigo_reserva, reserva.comprobante_actual.pk]))
        self.assertIn('.pdf', r['Content-Disposition'])

    def test_la_extension_tiene_que_calzar_con_el_contenido(self):
        import io
        from PIL import Image
        from config.archivos_privados import revisar_archivo
        foto = io.BytesIO()
        Image.new('RGB', (4, 4), 'green').save(foto, 'PNG')
        with self.assertRaises(ValidationError):
            revisar_archivo(SimpleUploadedFile('comprobante.pdf', foto.getvalue()))
        self.assertTrue(revisar_archivo(SimpleUploadedFile('comprobante.png', foto.getvalue())))
        with self.assertRaises(ValidationError):
            revisar_archivo(SimpleUploadedFile('foto.jpg', b'\xff\xd8\xff\xe0' + b'basura' * 20))


class SegundaAuditoriaCuentasTests(Base):

    def test_la_pyme_aprobada_sin_contrasena_la_crea_con_olvide_mi_contrasena(self):
        from django.core import mail
        from config.datos_pruebas import crear_listas, crear_pyme_aprobada
        pyme = crear_pyme_aprobada(crear_listas(), correo='sinclave@ejemplo.cl')
        pyme.usuario.set_unusable_password()
        pyme.usuario.save()
        mail.outbox.clear()
        self.client.post(reverse('cuentas:olvide_contrasena'), {'email': 'sinclave@ejemplo.cl'})
        self.assertEqual(len(mail.outbox), 1)

    def test_una_cuenta_suspendida_no_tiene_rol(self):
        Usuario.objects.filter(pk=self.camila.pk).update(estado_cuenta=opciones.EstadoCuenta.SUSPENDIDA)
        self.camila.refresh_from_db()
        self.assertFalse(self.camila.es_viajero)

    @override_settings(BIOTOUR_ENCABEZADO_IP='HTTP_X_FORWARDED_FOR')
    def test_con_x_forwarded_for_se_usa_la_ip_que_agrego_el_proxy(self):
        from django.test import RequestFactory
        from cuentas.views import _ip
        pedido = RequestFactory().get('/', HTTP_X_FORWARDED_FOR='1.2.3.4, 200.1.1.9', REMOTE_ADDR='127.0.0.1')
        self.assertEqual(_ip(pedido), '200.1.1.9')

    def test_los_envios_con_errores_tambien_cuentan_para_el_limite(self):
        cache.clear()
        for _ in range(31):
            r = self.client.post(reverse('postulaciones:postular'), {})
        self.assertRedirects(r, reverse('postulaciones:postular'), fetch_redirect_response=False)

    def test_aceptar_los_terminos_dos_veces_no_da_error(self):
        from contenido.models import VersionTerminos
        version = VersionTerminos.objects.filter(publico_de_terminos='viajeros').order_by('-numero_version').first()
        if version is None:
            self.skipTest('sin términos de viajeros en los datos de ejemplo')
        self.client.force_login(self.camila)
        for _ in range(2):
            self.assertLess(self.client.post(reverse('portal:aceptar_terminos'), {'acepto': 'on'}).status_code, 500)


class SegundaAuditoriaReservasTests(Base):

    def test_si_la_pyme_pausa_la_cabana_antes_de_confirmar_no_se_reserva(self):
        datos = {'modalidad': self.robles, 'adultos': 2, 'ninos': 0,
                 'llegada': self.llegada, 'salida': self.llegada + datetime.timedelta(days=1)}
        type(self.robles).objects.filter(pk=self.robles.pk).update(unidad_activa=False)
        with self.assertRaises(servicios.NoSePuede):
            servicios.crear_reserva(self.camila.viajero, datos, [])

    def _jornada(self, dia):
        return Reserva.objects.create(
            viajero=self.camila.viajero, lugar=self.robles.lugar, unidad_reservable=self.robles,
            fecha_llegada=dia, fecha_salida=dia, hora_ingreso_reserva=self.robles.hora_ingreso,
            hora_salida_reserva=self.robles.hora_salida, cantidad_adultos=2, cantidad_ninos=0, precio_total_pesos=1000,
            estado_reserva=E.ACEPTADA, politica_cancelacion_al_reservar=self.robles.lugar.politica_cancelacion)

    def test_una_jornada_se_puede_reprogramar_y_no_se_puede_cerrar_encima(self):
        dia = self.llegada
        jornada = self._jornada(dia)
        nueva = dia + datetime.timedelta(days=5)
        servicios.proponer_reprogramacion(jornada, self.pilar, 'Mantención', llegada=nueva, salida=nueva)
        self.client.force_login(self.pilar)
        r = self.client.post(reverse('fichas:bloqueos'), {'que': f'u{self.robles.pk}', 'fecha_inicio_bloqueo': dia.isoformat(),
                                                          'fecha_fin_bloqueo': dia.isoformat(), 'motivo_bloqueo': 'Pintura'})
        self.assertContains(r, 'ya tienen reservas')
        self.assertTrue(reglas.ocupa_el_dia(jornada, dia))

    def test_un_rechazo_simulado_no_pisa_un_pago_aprobado(self):
        from .tests_equipo_b_v11 import MercadoPagoReservasTests
        reserva = MercadoPagoReservasTests.reservar_con_tarjeta(self)
        self.client.post(reverse('reservas:pagar_mercado_pago', args=[reserva.codigo_reserva]))
        self.assertTrue(pago_mercado_pago.pago_simulado(reserva, True))
        with self.assertRaises(pago_mercado_pago.NoSePuedePagar):
            pago_mercado_pago.pago_simulado(reserva, False)
        reserva.refresh_from_db()
        self.assertEqual((reserva.estado_reserva, reserva.estado_pago_mercado_pago), (E.ACEPTADA, 'aprobado'))
        self.assertNotEqual(reserva.ordenes_pago.last().estado_orden_mercado_pago, 'demo_rechazado')

    def test_el_panel_no_consulta_el_historial_por_cada_devolucion(self):
        for _ in range(3):
            reserva = self.reservar(llegada=self.llegada + datetime.timedelta(days=_ * 5))
            self.subir(reserva)
            servicios.aceptar(reserva, self.pilar)
            servicios.cancelar(reserva, opciones.QuienCancelaReserva.EMPRENDEDOR, self.pilar, 'Corte de camino')
        canceladas = plazos.precargar_confirmaciones(Reserva.objects.filter(estado_reserva=E.CANCELADA))
        lista = list(canceladas)
        with self.assertNumQueries(0):
            for r in lista:
                plazos.texto_plazo_devolucion(r)

    def test_una_respuesta_publicada_ya_no_muestra_el_boton_editar(self):
        from .models import Evaluacion
        reserva = self.reservar()
        Evaluacion.objects.create(
            reserva=reserva, usuario_autor=self.camila, tipo_evaluacion=opciones.TipoEvaluacion.VIAJERO_A_LUGAR,
            estrellas_generales=5, estado_evaluacion=opciones.EstadoEvaluacion.PUBLICADA,
            respuesta_emprendedor='Gracias por venir', estado_respuesta_emprendedor=opciones.EstadoRespuestaEmprendedor.PUBLICADA)
        self.client.force_login(self.pilar)
        r = self.client.get(reverse('fichas:evaluaciones'))
        self.assertContains(r, 'Gracias por venir')
        self.assertNotContains(r, 'Editar mi respuesta')

    def test_pedir_volver_dos_veces_crea_una_sola_solicitud(self):
        from gestion.models import SancionDeLugar, SolicitudReincorporacion
        SancionDeLugar.objects.create(lugar=self.robles.lugar, tipo_sancion='penalizacion', motivo_sancion='x',
                                      fecha_hora_inicio_sancion=timezone.now(), administradora=self.admin)
        self.client.force_login(self.pilar)
        for _ in range(2):
            self.client.post(reverse('fichas:pedir_volver', args=[self.robles.lugar.pk]), {'antecedentes': 'Mejoramos', 'es_error': 'on'})
        self.assertEqual(SolicitudReincorporacion.objects.filter(sancion__lugar=self.robles.lugar).count(), 1)

    def test_el_precio_de_ejemplo_no_usa_opciones_pausadas(self):
        from fichas.promociones import precio_de_ejemplo
        lugar = self.robles.lugar
        for u in lugar.unidades.all():
            u.unidad_activa = False
            u.save()
        ejemplo = precio_de_ejemplo(type(lugar).objects.prefetch_related('unidades', 'actividades').get(pk=lugar.pk))
        self.assertTrue(ejemplo is None or ejemplo[0] not in [u.nombre_unidad for u in lugar.unidades.all()])


class AuditoriaFinalTests(Base):

    def test_olvide_mi_contrasena_no_manda_mas_de_3_correos_por_hora(self):
        from django.core import mail
        cache.clear()
        mail.outbox.clear()
        for _ in range(5):
            r = self.client.post(reverse('cuentas:olvide_contrasena'), {'email': 'camila@correo.cl'})
            self.assertEqual(r.status_code, 302)
        self.assertEqual(len(mail.outbox), 3)

    def test_una_foto_de_mas_de_8_mb_no_se_acepta(self):
        from fichas.forms import FotoForm
        foto = SimpleUploadedFile('grande.jpg', b'x', content_type='image/jpeg')
        foto.size = 9 * 1024 * 1024
        form = FotoForm(files={'archivo_foto': foto})
        form.cleaned_data = {'archivo_foto': foto}
        with self.assertRaises(ValidationError):
            form.clean_archivo_foto()
