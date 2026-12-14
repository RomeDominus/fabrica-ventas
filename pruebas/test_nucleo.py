"""Pruebas offline de la fábrica de ventas. Sin red, sin claves, sin GPU.

Ejecutar:  cd fabrica_ventas && python3 -m unittest discover -s pruebas -v
"""
import os
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from nucleo import catalogo, cotizador, flujo          # noqa: E402
from nucleo.flujo import Estado, Lead                   # noqa: E402
from canales import adaptadores                         # noqa: E402
from nucleo import router_llm                            # noqa: E402


class TestCatalogo(unittest.TestCase):
    def test_carga(self):
        s = catalogo.todos()
        self.assertGreaterEqual(len(s), 8)
        self.assertTrue(all(x.base_usd > 0 for x in s))

    def test_busqueda_tolerante(self):
        self.assertEqual(catalogo.buscar("REEL").id, "reel_vertical")
        self.assertEqual(catalogo.buscar("reel vertical").id, "reel_vertical")
        self.assertEqual(catalogo.buscar("pódcast").id, "podcast_audio")
        self.assertEqual(catalogo.buscar("lip sync").id, "lip_sync_avatar")
        self.assertIsNone(catalogo.buscar("xyz"))


class TestCotizador(unittest.TestCase):
    def setUp(self):
        self.spot = catalogo.buscar("spot")

    def test_precio_lineal(self):
        c = cotizador.cotizar(self.spot, cantidad=1, duracion_s=30, plazo_dias=30)
        self.assertAlmostEqual(c.subtotal, 320 + 18 * 30, places=2)

    def test_urgencia_encarece(self):
        normal = cotizador.cotizador if False else cotizador.cotizar(self.spot, duracion_s=30, plazo_dias=30)
        urgente = cotizador.cotizar(self.spot, duracion_s=30, plazo_dias=2)
        self.assertGreater(urgente.total_usd, normal.total_usd)
        self.assertIn("urgencia 2d", urgente.recargos)

    def test_volumen_descuenta(self):
        c = cotizador.cotizar(self.spot, cantidad=6, duracion_s=30, plazo_dias=30)
        self.assertTrue(any("volumen" in k for k in c.descuentos))

    def test_rango_rodea_total(self):
        c = cotizador.cotizar(self.spot, duracion_s=30)
        self.assertLess(c.rango_usd[0], c.total_usd)
        self.assertGreater(c.rango_usd[1], c.total_usd)

    def test_avisa_plazo_imposible(self):
        c = cotizador.cotizar(self.spot, duracion_s=30, plazo_dias=1)
        self.assertTrue(any("plazo pedido" in a for a in c.avisos))

    def test_extras_desconocidos(self):
        c = cotizador.cotizar(self.spot, duracion_s=10, extras=["holograma"])
        self.assertTrue(any("no reconocidos" in a for a in c.avisos))


class TestFlujo(unittest.TestCase):
    def test_score_y_falta(self):
        l = Lead(id="x", canal="telegram")
        self.assertEqual(set(l.falta()), {"servicio", "duracion", "plazo"})
        l.servicio, l.duracion_s, l.plazo_dias, l.presupuesto_usd = "spot_publicitario", 30, 10, 900
        self.assertEqual(l.falta(), [])
        self.assertGreaterEqual(l.score(), 60)

    def test_transicion_invalida(self):
        l = Lead(id="x", canal="telegram")
        with self.assertRaises(ValueError):
            l.mover(Estado.GANADO)

    def test_extrae_presupuesto_y_plazo(self):
        l = flujo.extraer_datos("tengo 500 dolares y lo necesito en 10 dias", Lead(id="x", canal="web"))
        self.assertEqual(l.presupuesto_usd, 500)
        self.assertEqual(l.plazo_dias, 10)

    def test_extrae_duracion(self):
        l = flujo.extraer_datos("un video de 45 segundos", Lead(id="x", canal="web"))
        self.assertEqual(l.duracion_s, 45)

    def test_intencion_precio(self):
        self.assertIn("precio", flujo.detectar_intencion("cuanto cuesta un reel"))

    def test_queja_escala(self):
        l = Lead(id="x", canal="telegram")
        _, _, accion = flujo.aplicar_mensaje(l, "esto no funciona, estoy molesto")
        self.assertEqual(accion.tipo, "escalar")
        self.assertEqual(accion.urgencia, 1)

    def test_ganado_cierra(self):
        l = Lead(id="x", canal="web", estado=Estado.GANADO)
        self.assertEqual(flujo.siguiente_accion(l).tipo, "cerrar")


class TestCanales(unittest.TestCase):
    def setUp(self):
        adaptadores.SESIONES.clear()

    def test_telegram_conversacion_completa(self):
        # 1. saludo sin datos
        r1 = adaptadores.telegram({"message": {"chat": {"id": 7, "first_name": "Ana"},
                                              "text": "hola"}})
        self.assertEqual(r1["meta"]["accion"], "pedir_dato")
        # 2. concreta servicio + duración + plazo + presupuesto
        r2 = adaptadores.telegram({"message": {"chat": {"id": 7, "first_name": "Ana"},
                                              "text": "quiero un reel de 30 segundos, "
                                                      "para 10 dias, tengo 400 dolares"}})
        self.assertIn(r2["meta"]["accion"],
                      {"cotizar", "agendar_demo", "enviar_portafolio", "ajustar_alcance"})
        self.assertTrue(r2["texto"])
        # 3. el lead quedó registrado y con score
        lead = adaptadores.SESIONES["telegram:7"]
        self.assertEqual(lead.servicio, "reel_vertical")
        self.assertGreater(lead.score(), 0)

    def test_whatsapp_payload_real(self):
        payload = {"entry": [{"changes": [{"value": {
            "messages": [{"from": "50212345678", "text": {"body": "precio de un spot de 20 segundos"}}],
            "contacts": [{"profile": {"name": "Luis"}}]}}]}]}
        r = adaptadores.whatsapp(payload)
        self.assertEqual(r["to"], "50212345678")
        self.assertEqual(r["consumo_servicio"], 1)
        self.assertIn("precio", r["meta"]["intenciones"])

    def test_whatsapp_payload_invalido(self):
        self.assertIn("error", adaptadores.whatsapp({}))

    def test_presupuesto_bajo_ajusta_alcance(self):
        """400 USD no llegan a un reel de 800: el bot debe ofrecer menos metraje."""
        adaptadores.telegram({"message": {"chat": {"id": 55},
                                          "text": "quiero un reel de 30 segundos, "
                                                  "para 10 dias, tengo 400 dolares"}})
        salida = adaptadores.telegram({"message": {"chat": {"id": 55},
                                                   "text": "tengo 400 dolares"}})
        self.assertEqual(salida["meta"]["accion"], "ajustar_alcance")
        self.assertIsNotNone(salida["meta"]["cotizacion_ajustada"])
        self.assertLess(salida["meta"]["cotizacion_ajustada"]["total"],
                        salida["meta"]["cotizacion"]["total"])
        self.assertIn("no llegamos a esa versión", salida["texto"])

    def test_web_formulario(self):
        r = adaptadores.web({"email": "a@b.c", "nombre": "Carla", "empresa": "ACME",
                             "mensaje": "necesito podcast de 40 minutos", "plazo_dias": 5,
                             "presupuesto_usd": 300})
        self.assertEqual(r["email"], "a@b.c")
        lead = adaptadores.SESIONES["web:a@b.c"]
        self.assertEqual(lead.empresa, "ACME")
        self.assertEqual(lead.presupuesto_usd, 300)

    def test_email_entrante(self):
        r = adaptadores.email({"from": "x@y.z", "subject": "consulta video institucional",
                               "body": "para dentro de 3 semanas"})
        self.assertTrue(r["asunto"].startswith("Re: "))


class TestRouterLLM(unittest.TestCase):
    def setUp(self):
        router_llm.ESTADO_CUPO = os.path.join(RAIZ, "pruebas", "_cupo_test.json")
        if os.path.exists(router_llm.ESTADO_CUPO):
            os.remove(router_llm.ESTADO_CUPO)

    def test_sin_claves_no_falla(self):
        r = router_llm.responder([{"role": "user", "content": "hola"}])
        self.assertEqual(r.proveedor, "plantilla")
        self.assertTrue(r.texto)

    def test_cascada_429(self):
        import urllib.error
        router_llm.CF_TOKEN = "x"
        router_llm.NIM_KEY = "y"

        llamadas = []

        def transporte(url, clave, cuerpo):
            llamadas.append(clave)
            if clave == "x":
                raise urllib.error.HTTPError(url, 429, "rate", {}, None)
            return {"choices": [{"message": {"content": "respuesta de nim"}}]}

        r = router_llm.responder([{"role": "user", "content": "hola"}], transporte=transporte)
        self.assertEqual(r.proveedor, "nim")
        self.assertTrue(r.degradado)
        self.assertEqual(len(llamadas), 2)
        router_llm.CF_TOKEN = router_llm.NIM_KEY = ""

    def test_respeta_cupo_agotado(self):
        est = {"fecha": router_llm._hoy(), "uso": {"cloudflare": 10000}}
        router_llm.guardar_cupo(est)
        disp = router_llm.elegir(router_llm.cargar_cupo())
        self.assertNotIn("cloudflare", [p.nombre for p in disp])


if __name__ == "__main__":
    unittest.main(verbosity=2)
