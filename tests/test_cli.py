import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.__main__ import SinMicroservicios, escanear, main, parser
from vulnminer.reportes import renderizar_html


class CliBase(unittest.TestCase):
    def test_descubre_y_emite_los_13_campos(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "proyecto"
            (root / "servicio_a").mkdir(parents=True)
            (root / "servicio_a" / "requirements.txt").write_text("flask\n", encoding="utf-8")
            (root / "servicio_a" / "app.py").write_text("def health():\n    return 'ok'\n", encoding="utf-8")
            args = parser().parse_args(["scan", str(root), "--standards", "owasp2025,api2023"])
            reporte = escanear(args)
            self.assertEqual(reporte["archivos_analizados"], 1)
            self.assertEqual(reporte["fragmentos_analizados"], 1)
            self.assertIn("modelo", reporte)
            for hallazgo in reporte["hallazgos"]:
                self.assertGreaterEqual(len(hallazgo), 13)
                self.assertIn(hallazgo["severidad"], {"alta", "media", "baja"})
                self.assertTrue(hallazgo["justificacion_severidad"])
                self.assertTrue(hallazgo["recomendacion"])
                self.assertTrue(hallazgo["cwe"])

    def test_excluye_ruido_y_lo_cuenta_salvo_con_no_exclude(self):
        peligroso = "def run(request):\n    return subprocess.check_output(request.args['c'], shell=True)\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "proyecto"
            servicio = root / "servicio_a"
            for ruta in ("app.py", "tests/test_app.py", "vendor/lib.py", "migrations/0001.py"):
                (servicio / ruta).parent.mkdir(parents=True, exist_ok=True)
                (servicio / ruta).write_text(peligroso, encoding="utf-8")
            (servicio / "requirements.txt").write_text("flask\n", encoding="utf-8")
            por_defecto = escanear(parser().parse_args(["scan", str(root)]))
            self.assertEqual(por_defecto["archivos_analizados"], 1)
            self.assertEqual(por_defecto["archivos_excluidos"], 3)
            self.assertEqual(por_defecto["excluidos_por_motivo"], {"pruebas": 1, "vendor": 1, "migraciones": 1})
            self.assertEqual({h["archivo"] for h in por_defecto["hallazgos"]}, {"servicio_a/app.py"})
            todo = escanear(parser().parse_args(["scan", str(root), "--no-exclude"]))
            self.assertEqual((todo["archivos_analizados"], todo["archivos_excluidos"]), (4, 0))
            salida = io.StringIO()
            with contextlib.redirect_stdout(salida), mock.patch.object(sys, "argv", [
                    "vulnminer", "scan", str(root), "--output", str(Path(tmp) / "r"), "--format", "json,html"]):
                self.assertEqual(main(), 0)
            self.assertIn("Archivos excluidos (1 migraciones, 1 pruebas, 1 vendor): 3", salida.getvalue())
            self.assertIn("se excluyeron del análisis", (Path(tmp) / "r" / "reporte.html").read_text(encoding="utf-8"))

    def test_analyze_all_analiza_un_monolito_sin_servicios(self):
        peligroso = "def run(request):\n    return subprocess.check_output(request.args['c'], shell=True)\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "monolito"
            (root / "app").mkdir(parents=True)
            (root / "requirements.txt").write_text("flask\n", encoding="utf-8")
            (root / "app" / "views.py").write_text(peligroso, encoding="utf-8")
            with self.assertRaises(SinMicroservicios):  # por defecto la raíz no es un microservicio
                escanear(parser().parse_args(["scan", str(root)]))
            reporte = escanear(parser().parse_args(["scan", str(root), "--analyze-all"]))
            self.assertEqual(reporte["microservicios"], ["(sin servicio)"])
            self.assertEqual(reporte["archivos_analizados"], 1)
            self.assertEqual({h["microservicio"] for h in reporte["hallazgos"]}, {"(sin servicio)"})

    def test_reporte_html_agrupa_por_microservicio_y_escapa_html(self):
        reporte = {"modelo": "test", "raiz": "/tmp/<proyecto>", "archivos_analizados": 1,
                   "fragmentos_analizados": 1, "hallazgos": [{
                       "microservicio": "api<1", "archivo": "app.py", "linea_inicio": 1, "linea_fin": 2,
                       "categorias_owasp_2025": ["A05:2025"], "categorias_api_2023": [], "cwe": ["CWE-89"],
                       "severidad": "alta", "confianza_modelo": 0.9,
                       "estado_verificacion": "potencial", "recomendacion": "Usar consultas parametrizadas.",
                   }]}
        html = renderizar_html(reporte)
        self.assertIn("Microservicio: api&lt;1", html)
        self.assertIn("A05:2025", html)
        self.assertNotIn("<proyecto>", html)

    def test_modelo_seleccionado_por_evaluacion_sigue_funcionando(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "proyecto"
            (root / "services" / "servicio_a").mkdir(parents=True)
            (root / "services" / "servicio_a" / "app.py").write_text("def login(user, password):\n    return password\n",
                                                                     encoding="utf-8")
            args = parser().parse_args(["scan", str(root)])
            reporte = escanear(args)
            self.assertGreaterEqual(reporte["fragmentos_analizados"], 1)
            self.assertEqual(reporte["modelo"], "0.3.0")

    def test_demo_cwe_del_fragmento_y_resumen_por_categoria(self):
        demo = Path(__file__).resolve().parents[1] / "samples" / "demo_microservices"
        reporte = escanear(parser().parse_args(["scan", str(demo)]))
        orders = next(h for h in reporte["hallazgos"] if h["microservicio"] == "orders")
        self.assertEqual(orders["cwe"][0], "CWE-78")  # inyección de comandos, no los CWE genéricos de A05
        self.assertIn({"regla": "ejecucion_de_comandos", "coincide_con_modelo": True},
                      [{k: i[k] for k in ("regla", "coincide_con_modelo")} for i in orders["indicadores_estaticos"]])
        resumen = {fila["categoria"]: fila for fila in reporte["resumen_por_categoria"]}
        self.assertEqual(len(resumen), 20)  # las 20 del catálogo, también las no evaluadas
        self.assertEqual(resumen["A05:2025"]["por_microservicio"].get("orders"), 1)
        self.assertEqual(resumen["API1:2023"]["total"], 0)
        # Evidencia para la demo (§6 del enunciado): cada categoría evaluada tiene al menos un hallazgo.
        sin_hallazgos = [c for c, fila in resumen.items() if fila["estado"] == "evaluada" and not fila["total"]]
        self.assertEqual(sin_hallazgos, [])
        # Regla Z5 (variante B): el caso real con regla que coincide queda «potencial»; el hallazgo de las líneas
        # `import` de files (modelo dudoso y sin regla) queda pendiente de revisión.
        self.assertEqual(orders["estado_verificacion"], "potencial (requiere verificación)")
        imports = next(h for h in reporte["hallazgos"] if h["archivo"] == "files/app.py" and h["linea"] == 2)
        self.assertEqual(imports["estado_verificacion"], "pendiente de revisión (evidencia insuficiente)")
        html = renderizar_html(reporte)
        self.assertIn("Resumen por categoría", html)
        self.assertIn('href="#orders/app.py%3A', html)

    def test_sin_microservicios_no_analiza_y_lo_dice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "herramienta"
            (root / "scripts").mkdir(parents=True)
            (root / "requirements.txt").write_text("pandas\n", encoding="utf-8")
            (root / "scripts" / "x.py").write_text("import os\nos.system('ls ' + x)\n", encoding="utf-8")
            with self.assertRaises(SinMicroservicios):
                escanear(parser().parse_args(["scan", str(root)]))
            error = io.StringIO()
            with mock.patch.object(sys, "argv", ["vulnminer", "scan", str(root), "--output", str(Path(tmp) / "r")]), \
                    contextlib.redirect_stderr(error):
                self.assertEqual(main(), 2)
            self.assertIn("no se encontraron microservicios", error.getvalue())
            self.assertFalse((Path(tmp) / "r").exists())


if __name__ == "__main__":
    unittest.main()
