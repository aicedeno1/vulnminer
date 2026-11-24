import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.__main__ import escanear, parser


class CliBase(unittest.TestCase):
    def test_descubre_y_emite_los_13_campos(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "servicio_a"
            root.mkdir()
            (root / "app.py").write_text("def health():\n    return 'ok'\n", encoding="utf-8")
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


if __name__ == "__main__":
    unittest.main()
