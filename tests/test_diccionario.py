"""El diccionario de datos debe describir exactamente las columnas de dataset_v0.csv y dataset_v1.csv.
Ejecutar:  python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import generar_diccionario_datos as gd  # noqa: E402
import generar_diccionario_datos_v1 as gd1  # noqa: E402


@unittest.skipUnless(gd.CSV.exists(), "falta data/processed/dataset_v0.csv (python scripts/construir_dataset_v0.py)")
class DiccionarioDeDatos(unittest.TestCase):
    def test_columnas_y_valores_coinciden_con_el_csv(self):
        self.assertEqual(gd.verificar(gd.leer(gd.CSV)), [])

    def test_columnas_dudosos_tambien_coinciden(self):
        if not gd.DUDOSOS.exists():
            self.skipTest("falta dataset_v0_dudosos.csv")
        self.assertEqual(list(gd.leer(gd.DUDOSOS).columns), list(gd.D))


@unittest.skipUnless(gd1.CSV.exists(), "falta data/processed/dataset_v1.csv (python scripts/construir_dataset_v1.py)")
class DiccionarioDeDatosV1(unittest.TestCase):
    def test_columnas_y_valores_coinciden_con_el_csv(self):
        self.assertEqual(gd1.gd0.verificar(gd1.leer(gd1.CSV), gd1.D, gd1.TEMAS), [])

    def test_columnas_v1_incluye_particion_y_cve_id(self):
        """El v1 tiene 'particion' y 'cve_id' en lugar de 'particion_v0'."""
        self.assertIn("particion", gd1.D)
        self.assertIn("cve_id", gd1.D)
        self.assertNotIn("particion_v0", gd1.D)

    def test_columnas_v1_coinciden_con_el_csv(self):
        df = gd1.leer(gd1.CSV)
        self.assertEqual(list(df.columns), list(gd1.D))

    def test_fuentes_v1(self):
        """El v1 tiene fuentes adicionales: cvefixes, crossvul, libreria, controlado."""
        for fuente in ("cvefixes", "crossvul", "libreria", "controlado"):
            self.assertIn(fuente, gd1.D["fuente"]["valores"])

    def test_confianzas_v1(self):
        """El v1 tiene los cinco niveles de confianza."""
        for c in ("alta", "media", "corregida", "comun", "controlado"):
            self.assertIn(c, gd1.D["confianza_etiqueta"]["valores"])

    def test_api3_no_esta_en_v1(self):
        """API3:2023 se quitó del v1 (sin datos suficientes)."""
        self.assertNotIn("API3:2023", gd1.D["api_2023"]["valores"])


if __name__ == "__main__":
    unittest.main()
