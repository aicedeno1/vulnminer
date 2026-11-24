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
            self.assertEqual(reporte["modelo"], "0.2.0-evaluado")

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
