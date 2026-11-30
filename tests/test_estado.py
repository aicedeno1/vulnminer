"""Regla de «pendiente de revisión» (Z5, variante B).
Ejecutar:  python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.hallazgos import ESTADO_PENDIENTE, ESTADO_POTENCIAL, estado  # noqa: E402


class EstadoDeVerificacion(unittest.TestCase):
    def test_modelo_seguro_es_potencial_aunque_no_haya_regla(self):
        self.assertEqual(estado(0.95, 0.40, False), ESTADO_POTENCIAL)

    def test_modelo_dudoso_sin_regla_queda_pendiente(self):
        self.assertEqual(estado(0.66, 0.40, False), ESTADO_PENDIENTE)  # compuerta < 0,7
        self.assertEqual(estado(0.95, 0.01, False), ESTADO_PENDIENTE)  # categoría casi en el umbral

    def test_regla_que_coincide_rescata_un_hallazgo_dudoso(self):
        self.assertEqual(estado(0.65, 0.01, True), ESTADO_POTENCIAL)

    def test_sin_compuerta_decide_solo_el_margen(self):
        self.assertEqual(estado(None, 0.40, False), ESTADO_POTENCIAL)
        self.assertEqual(estado(None, 0.05, False), ESTADO_PENDIENTE)


if __name__ == "__main__":
    unittest.main()
