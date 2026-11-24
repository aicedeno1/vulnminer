"""La CLI señala la línea del fragmento que más pesó en la predicción y muestra el fragmento."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.__main__ import escanear, parser
from vulnminer.fragmentos import lineas_sin_comentarios, quitar_comentarios
from vulnminer.predictor import Predictor
from vulnminer.reportes import renderizar_html, resumen_consola


class PipelineFalso:
    """Da puntuación alta a A05 solo si el texto contiene «exec(»: así se sabe qué línea debe señalarse."""

    def predict_proba(self, textos):
        return np.array([[0.9 if "exec(" in t else 0.1, 0.0] for t in textos])


class BinarizadorFalso:
    classes_ = np.array(["A05:2025", "A01:2025"])


def predictor_falso(umbral=0.5) -> Predictor:
    predictor = object.__new__(Predictor)  # sin cargar ningún .joblib
    predictor.pipeline, predictor.binarizador = PipelineFalso(), BinarizadorFalso()
    predictor.version, predictor.umbral = "prueba", umbral
    return predictor


JS = """const { exec } = require('child_process');

// comentario que no cuenta
app.get('/ping', (req, res) => {
  const host = req.query.host;
  // otro comentario
  exec("ping -c 1 " + host, (err, out) => res.send(out));
  res.status(200);
});
"""


class Oclusion(unittest.TestCase):
    def test_la_linea_que_mas_pesa_es_la_que_al_quitarla_baja_la_puntuacion(self):
        lineas = ["app.get('/p', (req, res) => {", "  const h = req.query.h;", "  exec('ping ' + h);", "});"]
        pesos = predictor_falso().explicar_lineas(lineas, ["A05:2025"])
        self.assertEqual(max(range(4), key=pesos.__getitem__), 2)

    def test_sin_etiquetas_no_hay_pesos(self):
        self.assertEqual(predictor_falso().explicar_lineas(["a", "b"], []), [0.0, 0.0])


class LimpiezaPorLinea(unittest.TestCase):
    def test_conserva_el_numero_de_lineas_y_equivale_a_quitar_comentarios(self):
        for texto, lenguaje in ((JS, "javascript"), ("def f():\n    # c\n    return 1  # x\n", "python"),
                                ("FROM python:3.11\n# c\nUSER root\n", "dockerfile")):
            lineas = lineas_sin_comentarios(texto, lenguaje)
            self.assertEqual(len(lineas), len(texto.split("\n")))
            self.assertEqual("\n".join(l for l in lineas if l.strip()), quitar_comentarios(texto, lenguaje))


class Cli(unittest.TestCase):
    def test_el_hallazgo_trae_la_linea_exacta_y_el_fragmento(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("vulnminer.__main__.Predictor", lambda ruta, umbral: predictor_falso(umbral)):
            raiz = Path(tmp) / "tienda"
            (raiz / "user-service" / "src").mkdir(parents=True)
            (raiz / "user-service" / "package.json").write_text("{}\n", encoding="utf-8")
            (raiz / "user-service" / "src" / "ping.js").write_text(JS, encoding="utf-8")
            reporte = escanear(parser().parse_args(["scan", str(raiz)]))
        [h] = reporte["hallazgos"]
        self.assertEqual((h["linea_inicio"], h["linea_fin"]), (3, 9))  # incluye el comentario pegado arriba
        self.assertEqual(h["linea"], 7)
        self.assertTrue(h["linea_codigo"].startswith('exec("ping -c 1 "'))
        self.assertIn("7: exec(", h["evidencia"])
        self.assertIn("// otro comentario", h["fragmento"])  # el fragmento se muestra tal como está en el archivo
        texto = resumen_consola(reporte)
        self.assertIn("Linea: 7", texto)
        self.assertIn("Fragmento analizado: lineas 3-9", texto)
        self.assertIn('>    7 |   exec("ping -c 1 " + host', texto)
        html = renderizar_html(reporte)
        self.assertIn("user-service/src/ping.js:7", html)
        self.assertIn("<mark>", html)


if __name__ == "__main__":
    unittest.main()
