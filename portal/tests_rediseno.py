"""Pruebas de los cambios pedidos el 22-12 (rediseño del portal y del panel)."""
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from catalogos.models import Categoria
from cuentas.models import Emprendedor, Usuario
from fichas.models import LugarTuristico


class PruebasRediseno(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("cargar_datos_ejemplo", verbosity=0)
        call_command("cargar_demo", verbosity=0)
        cls.admin = Usuario.objects.get(correo_usuario="administradora@ejemplo.cl")

    def test_barra_sin_postula_y_con_botones_de_vista(self):
        html = self.client.get(reverse("portal:inicio")).content.decode()
        barra = html.split('<div class="barra-der">')[1].split("</header>")[0]
        self.assertNotIn("Postula tu pyme", barra)
        self.assertIn("data-letra-nivel", barra)
        self.assertIn("data-tema-btn", barra)
        self.assertIn("Postular mi pyme", html)  # sigue en el cuerpo de la portada

    def test_destacados_trae_cada_tipo(self):
        from portal.views import _con_plan_vigente, _datos_tarjeta, _lugares_visibles
        existentes = {_datos_tarjeta(l).tipo_tarjeta for l in _con_plan_vigente(_lugares_visibles())}
        respuesta = self.client.get(reverse("portal:inicio"))
        tipos = {l.tipo_tarjeta for l in respuesta.context["lugares"]}
        self.assertEqual(tipos, existentes)  # cada pestaña tiene sus lugares, aunque no estén entre los 8 más nuevos
        self.assertLessEqual(sum(1 for l in respuesta.context["lugares"] if l.en_todos), 8)

    def test_ficha_sin_sesion_no_difumina_y_explica(self):
        lugar = LugarTuristico.objects.visibles_en_portal().first()
        html = self.client.get(reverse("portal:ficha_lugar", args=[lugar.pk])).content.decode()
        self.assertNotIn('class="blur"', html)
        self.assertIn("ingresa con tu cuenta", html)

    def test_administradora_no_ve_boton_reservar(self):
        lugar = next(l for l in LugarTuristico.objects.visibles_en_portal() if l.reservas_habilitadas)
        self.client.force_login(self.admin)
        html = self.client.get(reverse("portal:ficha_lugar", args=[lugar.pk])).content.decode()
        self.assertNotIn('id="toStep2"', html)
        self.assertIn("Las reservas las hacen los viajeros", html)

    def test_solo_publicidad_no_tiene_reservar(self):
        lugar = LugarTuristico.objects.filter(reservas_habilitadas=False).first()
        if lugar is None:
            self.skipTest("Los datos de ejemplo no traen lugares de solo publicidad")
        html = self.client.get(reverse("portal:ficha_lugar", args=[lugar.pk])).content.decode()
        self.assertNotIn('id="toStep2"', html)
        self.assertIn("Lo que ofrece este lugar", html)

    def test_categoria_guarda_su_simbolo(self):
        self.client.force_login(self.admin)
        categoria = Categoria.objects.first()
        self.client.post(reverse("panel:contenido_editar", args=["categorias", categoria.pk]), {
            "nombre_categoria": categoria.nombre_categoria, "icono_categoria": "fish", "categoria_activa": "on",
        })
        categoria.refresh_from_db()
        self.assertEqual(categoria.icono_categoria, "fish")
        html = self.client.get(reverse("portal:buscar")).content.decode()
        self.assertIn('data-i="fish"', html)

    def test_datos_comerciales_segun_formalizacion(self):
        from panel.forms import FormularioDatosComerciales
        sin_formalizar = Emprendedor.objects.filter(situacion_tributaria="no_formalizado").first()
        formalizada = Emprendedor.objects.exclude(situacion_tributaria="no_formalizado").first()
        campos_sf = set(FormularioDatosComerciales(instance=sin_formalizar).fields)
        campos_f = set(FormularioDatosComerciales(instance=formalizada).fields)
        self.assertNotIn("categoria_tributaria", campos_sf)
        self.assertNotIn("tratamiento_iva", campos_sf)
        self.assertIn("publicidad_autorizada", campos_sf)
        self.assertIn("categoria_tributaria", campos_f)
        self.assertNotIn("publicidad_autorizada", campos_f)

    def test_postulaciones_filtra_por_texto_y_fase(self):
        self.client.force_login(self.admin)
        pyme = Emprendedor.objects.first()
        respuesta = self.client.get(reverse("panel:lista_postulaciones"), {"q": pyme.nombre_emprendimiento[:8]})
        self.assertIn(pyme, list(respuesta.context["postulaciones"]))
        self.assertEqual(respuesta.context["fases"][0]["n"], Emprendedor.objects.count())
        respuesta = self.client.get(reverse("panel:lista_suscripciones"), {"filtro": "gracia"})
        self.assertEqual(respuesta.status_code, 200)


class PruebasFechasYConfirmacion(TestCase):
    """Pedido del 22-12 (23:24): ningún calendario acepta días u horas pasadas, y se pide confirmación."""

    @classmethod
    def setUpTestData(cls):
        call_command("cargar_datos_ejemplo", verbosity=0)
        cls.admin = Usuario.objects.get(correo_usuario="administradora@ejemplo.cl")

    def test_banner_no_puede_empezar_ni_terminar_en_el_pasado(self):
        from datetime import timedelta
        from django.utils import timezone
        from contenido.forms import FormularioBanner
        ayer = (timezone.localtime() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        formulario = FormularioBanner(data={
            "titulo_banner": "Prueba", "fecha_hora_inicio_banner": ayer, "fecha_hora_fin_banner": ayer,
            "orden_en_carrusel": 1, "banner_activo": "on",
        })
        self.assertFalse(formulario.is_valid())
        self.assertIn("fecha_hora_inicio_banner", formulario.errors)
        self.assertIn("fecha_hora_fin_banner", formulario.errors)
        self.assertIn("data-no-pasado", str(formulario["fecha_hora_fin_banner"]))

    def test_visita_y_bloqueos_marcan_el_limite(self):
        from panel.forms import FormularioAgendarVisita, FormularioVisitaRealizada
        self.assertIn("data-no-pasado", str(FormularioAgendarVisita()["fecha_hora_visita"]))
        self.assertIn("data-no-futuro", str(FormularioVisitaRealizada()["fecha_visita_realizada"]))

    def test_paginas_cargan_la_confirmacion(self):
        self.assertContains(self.client.get(reverse("portal:inicio")), "js/comun.js")
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("panel:inicio")), "js/comun.js")

    def test_datos_biotour_sin_pagina_web_y_banner_coherente(self):
        from contenido.models import Banner
        self.client.force_login(self.admin)
        self.assertNotContains(self.client.get(reverse("panel:datos_biotour")), "Página web")
        self.assertFalse(Banner.objects.exists())
        self.assertContains(self.client.get(reverse("panel:contenido_lista", args=["banners"])), "fondo verde liso")
        self.client.logout()
        html = self.client.get(reverse("portal:inicio")).content.decode()
        self.assertNotIn("portada_biotur", html)
        self.assertIn("sin-banner", html)
