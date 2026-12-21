from datetime import timedelta
from io import StringIO

from django.core import mail
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from config.datos_pruebas import crear_listas, crear_pyme_aprobada, datos_empresa

from panel.models import HistorialDeAccion

from .models import Emprendedor, SuspensionCuenta, Usuario, Viajero
from .opciones import (
    CategoriaTributaria,
    EstadoCuenta,
    EstadoPermisos,
    EstadoPostulacion,
    EstadoRevisionTributaria,
    RolUsuario,
    SituacionTributaria,
    TipoMedidaCuenta,
    TratamientoIva,
)
from .servicios import reactivar_cuenta, suspender_cuenta, suspensiones_vigentes
from .validadores import normalizar_rut


class PruebasUsuario(TestCase):
    def test_crear_usuario_guarda_correo_en_minusculas_y_contrasena_cifrada(self):
        usuario = Usuario.objects.create_user("Ana@Ejemplo.CL", "Clave.segura1")
        self.assertEqual(usuario.correo_usuario, "ana@ejemplo.cl")
        self.assertNotEqual(usuario.password, "Clave.segura1")  # No se guarda el texto
        self.assertTrue(usuario.check_password("Clave.segura1"))
        self.assertEqual(usuario.rol_usuario, RolUsuario.VIAJERO)

    def test_create_superuser_crea_una_administradora(self):
        usuario = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")
        self.assertEqual(usuario.rol_usuario, RolUsuario.ADMINISTRADORA)
        self.assertTrue(usuario.is_staff)
        self.assertTrue(usuario.has_perm("cualquier.permiso"))

    def test_un_viajero_no_entra_al_administrador(self):
        usuario = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        self.assertFalse(usuario.is_staff)
        self.assertFalse(usuario.has_perm("cualquier.permiso"))

    def test_cuenta_suspendida_no_esta_activa(self):
        usuario = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")
        usuario.estado_cuenta = EstadoCuenta.SUSPENDIDA
        self.assertFalse(usuario.is_active)
        self.assertFalse(usuario.es_administradora)

    def test_sin_contrasena_la_cuenta_no_puede_iniciar_sesion(self):
        usuario = Usuario.objects.create_user("nuevo@ejemplo.cl")
        self.assertFalse(usuario.has_usable_password())

    def test_un_viajero_esta_conectado_a_su_usuario(self):
        usuario = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")
        Viajero.objects.create(
            usuario=usuario,
            nombre_viajero="Ana",
            apellido_paterno_viajero="Pérez",
            apellido_materno_viajero="Soto",
        )
        self.assertEqual(usuario.viajero.nombre_viajero, "Ana")


class PruebasRut(TestCase):
    def test_rut_valido_se_normaliza(self):
        self.assertEqual(normalizar_rut("11.111.111-1"), "11111111-1")
        self.assertEqual(normalizar_rut("22222222-2"), "22222222-2")

    def test_rut_con_digito_incorrecto_es_rechazado(self):
        with self.assertRaises(ValidationError):
            normalizar_rut("11.111.111-2")


class PruebasEmprendedor(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.listas = crear_listas()

    def nuevo_emprendedor(self, **cambios):
        return Emprendedor(**datos_empresa(self.listas, **cambios))

    def test_postulacion_nace_recibida_y_sin_cuenta(self):
        emprendedor = self.nuevo_emprendedor()
        emprendedor.full_clean()
        emprendedor.save()
        self.assertEqual(emprendedor.estado_postulacion, EstadoPostulacion.RECIBIDA)
        self.assertIsNone(emprendedor.usuario)
        self.assertEqual(emprendedor.rut_emprendimiento, "11111111-1")

    def test_formalizado_sin_rut_es_rechazado(self):
        emprendedor = self.nuevo_emprendedor(rut_emprendimiento="")
        with self.assertRaises(ValidationError) as error:
            emprendedor.full_clean()
        self.assertIn("rut_emprendimiento", error.exception.message_dict)

    def test_empresa_necesita_representante_legal(self):
        emprendedor = self.nuevo_emprendedor(representante_legal="")
        with self.assertRaises(ValidationError) as error:
            emprendedor.full_clean()
        self.assertIn("representante_legal", error.exception.message_dict)

    def test_empresa_no_puede_ser_de_segunda_categoria(self):
        emprendedor = self.nuevo_emprendedor(categoria_tributaria=CategoriaTributaria.SEGUNDA)
        with self.assertRaises(ValidationError) as error:
            emprendedor.full_clean()
        self.assertIn("categoria_tributaria", error.exception.message_dict)

    def test_segunda_categoria_no_puede_ser_afecta_a_iva(self):
        emprendedor = self.nuevo_emprendedor(
            situacion_tributaria=SituacionTributaria.PERSONA_CON_INICIO_ACTIVIDADES,
            categoria_tributaria=CategoriaTributaria.SEGUNDA,
            tratamiento_iva=TratamientoIva.AFECTO,
        )
        with self.assertRaises(ValidationError) as error:
            emprendedor.full_clean()
        self.assertIn("tratamiento_iva", error.exception.message_dict)

    def test_no_formalizado_puede_elegir_cualquier_plan_si_acepta_el_aviso(self):
        emprendedor = self.nuevo_emprendedor(
            situacion_tributaria=SituacionTributaria.NO_FORMALIZADO,
            rut_emprendimiento="",
            estado_revision_tributaria=EstadoRevisionTributaria.NO_APLICA,
            plan_suscripcion_postulacion=self.listas["impulso"],
            fecha_hora_aceptacion_aviso_sin_formalizar=timezone.now(),
        )
        emprendedor.full_clean()  # No debe lanzar error
        self.assertFalse(emprendedor.puede_recibir_reservas)

    def test_no_formalizado_sin_aceptar_el_aviso_es_rechazado(self):
        emprendedor = self.nuevo_emprendedor(
            situacion_tributaria=SituacionTributaria.NO_FORMALIZADO,
            estado_revision_tributaria=EstadoRevisionTributaria.NO_APLICA,
        )
        with self.assertRaises(ValidationError) as error:
            emprendedor.full_clean()
        self.assertIn("fecha_hora_aceptacion_aviso_sin_formalizar", error.exception.message_dict)

    def test_requisitos_para_reservar(self):
        emprendedor = self.nuevo_emprendedor(
            estado_revision_tributaria=EstadoRevisionTributaria.APROBADA,
            estado_permisos=EstadoPermisos.VALIDADO,
        )
        self.assertTrue(emprendedor.cumple_requisitos_reservas)
        emprendedor.tratamiento_iva = TratamientoIva.EXENTO  # Exento: no puede reservar
        self.assertFalse(emprendedor.cumple_requisitos_reservas)

    def test_sin_plan_vigente_ni_prueba_no_puede_recibir_reservas(self):
        emprendedor = crear_pyme_aprobada(self.listas, fecha_hora_inicio_prueba=None)
        self.assertTrue(emprendedor.cumple_requisitos_reservas)
        self.assertFalse(emprendedor.acceso_vigente)
        self.assertFalse(emprendedor.puede_recibir_reservas)

    def test_en_prueba_gratis_si_puede_recibir_reservas(self):
        emprendedor = crear_pyme_aprobada(self.listas)
        self.assertTrue(emprendedor.en_prueba)
        self.assertTrue(emprendedor.puede_recibir_reservas)
        self.assertEqual(emprendedor.plan_efectivo, "Presencia Digital (prueba gratis)")

    def test_rechazar_exige_motivo(self):
        emprendedor = self.nuevo_emprendedor(estado_postulacion=EstadoPostulacion.RECHAZADA)
        with self.assertRaises(ValidationError) as error:
            emprendedor.full_clean()
        self.assertIn("motivo_rechazo_postulacion", error.exception.message_dict)


class PruebasSuspension(TestCase):
    def setUp(self):
        self.administradora = Usuario.objects.create_superuser("admin@ejemplo.cl", "Clave.segura1")
        self.viajero = Usuario.objects.create_user("viajero@ejemplo.cl", "Clave.segura1")

    def test_suspender_bloquea_el_inicio_de_sesion_y_avisa(self):
        suspender_cuenta(self.viajero, self.administradora, TipoMedidaCuenta.SUSPENSION_TEMPORAL, "Motivo de prueba")
        self.viajero.refresh_from_db()
        self.assertEqual(self.viajero.estado_cuenta, EstadoCuenta.SUSPENDIDA)
        self.assertFalse(self.client.login(username="viajero@ejemplo.cl", password="Clave.segura1"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(HistorialDeAccion.objects.get().detalle_motivo, "Motivo de prueba")

    def test_reglas_de_la_suspension(self):
        with self.assertRaises(ValidationError):  # Sin motivo
            suspender_cuenta(self.viajero, self.administradora, TipoMedidaCuenta.SUSPENSION_TEMPORAL, " ")
        with self.assertRaises(ValidationError):  # Desvinculación con fecha de fin
            suspender_cuenta(
                self.viajero,
                self.administradora,
                TipoMedidaCuenta.DESVINCULACION_DEFINITIVA,
                "Motivo",
                timezone.now() + timedelta(days=5),
            )
        with self.assertRaises(ValidationError):  # A sí misma
            suspender_cuenta(
                self.administradora, self.administradora, TipoMedidaCuenta.SUSPENSION_TEMPORAL, "Motivo"
            )

    def test_reactivar_cierra_la_suspension(self):
        suspender_cuenta(self.viajero, self.administradora, TipoMedidaCuenta.SUSPENSION_PREVENTIVA, "Motivo")
        reactivar_cuenta(self.viajero, self.administradora, "Se aclaró el caso")
        self.viajero.refresh_from_db()
        self.assertEqual(self.viajero.estado_cuenta, EstadoCuenta.ACTIVA)
        self.assertFalse(suspensiones_vigentes(self.viajero).exists())

    def test_el_comando_reactiva_suspensiones_terminadas(self):
        hace_dos_dias = timezone.now() - timedelta(days=2)
        SuspensionCuenta.objects.create(
            usuario=self.viajero,
            tipo_medida_cuenta=TipoMedidaCuenta.SUSPENSION_TEMPORAL,
            motivo_suspension="Prueba",
            fecha_hora_inicio_suspension=hace_dos_dias,
            fecha_hora_fin_suspension=hace_dos_dias + timedelta(days=1),  # Terminó ayer
            administradora=self.administradora,
        )
        self.viajero.estado_cuenta = EstadoCuenta.SUSPENDIDA
        self.viajero.save()

        call_command("actualizar_programados", stdout=StringIO())
        self.viajero.refresh_from_db()
        self.assertEqual(self.viajero.estado_cuenta, EstadoCuenta.ACTIVA)
