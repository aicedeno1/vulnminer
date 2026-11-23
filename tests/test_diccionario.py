"""El diccionario de datos debe describir exactamente las columnas de dataset_v0.csv.
Ejecutar:  python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import generar_diccionario_datos as gd  # noqa: E402


@unittest.skipUnless(gd.CSV.exists(), "falta data/processed/dataset_v0.csv (python scripts/construir_dataset_v0.py)")
class DiccionarioDeDatos(unittest.TestCase):
    def test_columnas_y_valores_coinciden_con_el_csv(self):
        self.assertEqual(gd.verificar(gd.leer(gd.CSV)), [])

    def test_columnas_dudosos_tambien_coinciden(self):
        if not gd.DUDOSOS.exists():
            self.skipTest("falta dataset_v0_dudosos.csv")
        self.assertEqual(list(gd.leer(gd.DUDOSOS).columns), list(gd.D))


if __name__ == "__main__":
    unittest.main()
