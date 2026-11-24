import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.evaluacion import (clases_evaluables, f1_macro, metricas_deteccion, metricas_por_clase,
                                  resumen_multietiqueta)

CLASES = ["A", "B", "C"]
Y = np.array([[1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 0], [0, 0, 0], [0, 0, 1]])


class Metricas(unittest.TestCase):
    def test_prediccion_perfecta(self):
        tabla = metricas_por_clase(Y, Y, CLASES)
        self.assertTrue((tabla["f1"] == 1.0).all())
        self.assertEqual(tabla["soporte"].tolist(), [2, 2, 1])
        self.assertEqual(resumen_multietiqueta(Y, Y), {"f1_micro": 1.0, "hamming": 0.0, "subconjunto": 1.0})

    def test_f1_macro_solo_promedia_las_categorias_indicadas(self):
        pred = np.array([[1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]])  # C nunca se predice
        tabla = metricas_por_clase(Y, pred, CLASES)
        self.assertEqual(tabla.loc["C", "f1"], 0.0)
        self.assertEqual(f1_macro(tabla, ["A", "B"]), 1.0)
        self.assertAlmostEqual(f1_macro(tabla, CLASES), 2 / 3)

    def test_categoria_nunca_predicha_no_da_error(self):
        tabla = metricas_por_clase(Y, np.zeros_like(Y), CLASES)
        self.assertTrue((tabla[["precision", "recall", "f1"]] == 0).all().all())

    def test_clases_evaluables_usa_el_total_del_dataset(self):
        self.assertEqual(clases_evaluables(Y, CLASES, minimo=2), ["A", "B"])
        self.assertEqual(clases_evaluables(Y, CLASES, minimo=1), CLASES)

    def test_deteccion_se_deduce_de_tener_alguna_categoria(self):
        pred = np.array([[1, 0, 0], [0, 0, 1], [0, 0, 0], [1, 0, 0], [0, 0, 0], [0, 0, 0]])
        t = metricas_deteccion(Y, pred)
        self.assertEqual(t["soporte"].tolist(), [2, 4])
        # No vulnerable: reales = filas 3 y 4; predichas como tal = filas 2, 4 y 5; acierta solo la 4.
        self.assertAlmostEqual(t.loc["no vulnerable", "precision"], 1 / 3)
        self.assertAlmostEqual(t.loc["no vulnerable", "recall"], 1 / 2)
        # Vulnerable: reales = filas 0, 1, 2 y 5; predichas = filas 0, 1 y 3; aciertan la 0 y la 1.
        self.assertAlmostEqual(t.loc["vulnerable", "precision"], 2 / 3)
        self.assertAlmostEqual(t.loc["vulnerable", "recall"], 2 / 4)

    def test_deteccion_sin_ningun_no_vulnerable_en_los_datos(self):
        t = metricas_deteccion(np.ones((3, 2), dtype=int), np.ones((3, 2), dtype=int))
        self.assertEqual(t["soporte"].tolist(), [0, 3])
        self.assertEqual(t.loc["vulnerable", "f1"], 1.0)


if __name__ == "__main__":
    unittest.main()
