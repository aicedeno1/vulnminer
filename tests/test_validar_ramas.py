"""R1 (F2): combinaciones de ramas de la Tabla 3 (E01, E03-E07) y casos límite."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "ci"))
import validar_ramas


def ejecutar(origen, destino, env=None):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return validar_ramas.main(["--origen", origen, "--destino", destino], env or {})


class ValidarRamas(unittest.TestCase):
    def test_flujos_permitidos(self):  # E01, E06, E07
        for origen, destino in (("feature/za-login", "dev"), ("dev", "test"), ("test", "main")):
            with self.subTest(origen=origen, destino=destino):
                self.assertEqual(ejecutar(origen, destino), 0)

    def test_saltos_de_etapa_bloqueados(self):  # E03, E04, E05 y variantes
        for origen, destino in (("feature/x", "test"), ("feature/x", "main"), ("dev", "main"),
                                ("main", "dev"), ("test", "dev"), ("hotfix/x", "main"), ("modelo-v2", "dev")):
            with self.subTest(origen=origen, destino=destino):
                self.assertEqual(ejecutar(origen, destino), 1)

    def test_nombres_parecidos_bloqueados(self):
        for origen, destino in (("feature/", "dev"), ("features/x", "dev"), ("dev-copia", "test"),
                                ("test2", "main"), ("", "dev"), ("feature/x", "")):
            with self.subTest(origen=origen, destino=destino):
                self.assertEqual(ejecutar(origen, destino), 1)

    def test_lee_variables_de_github_y_escribe_resumen(self):
        with tempfile.TemporaryDirectory() as carpeta:
            resumen = Path(carpeta) / "resumen.md"
            env = {"GITHUB_HEAD_REF": "dev", "GITHUB_BASE_REF": "main", "GITHUB_STEP_SUMMARY": str(resumen)}
            with contextlib.redirect_stderr(io.StringIO()) as error:
                self.assertEqual(validar_ramas.main([], env), 1)
            self.assertIn("dev -> main", error.getvalue())
            self.assertIn("❌", resumen.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
