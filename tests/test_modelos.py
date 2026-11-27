import sys
import tempfile
import unittest
import warnings
from pathlib import Path

import joblib
import numpy as np
from sklearn.preprocessing import MultiLabelBinarizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.modelos import (HIPERPARAMETROS, RAIZ, cargar_dataset, construir_artefacto, construir_pipeline,
                               puntuar)
from vulnminer.predictor import Predictor

TEXTOS = [
    "cursor.execute('SELECT * FROM t WHERE id=' + request.args['id'])",
    "os.system('ping ' + host)",
    "requests.get(url, verify=False)",
    "subprocess.call(cmd, shell=True)",
    "cursor.execute('SELECT * FROM t WHERE id=%s', (uid,))",
    "subprocess.run(['ls', '-l'], check=True)",
    "eval(request.form['x'])",
    "def __init__(self): return jsonify(ok=True)",
] * 4
# Columnas en el mismo orden alfabético que `MultiLabelBinarizer.classes_`. La cuarta («API3») no tiene ningún
# ejemplo positivo, como pasa con API3 al entrenar solo con `train` en el dataset v0.
CLASES = ["A02:2025", "A04:2025", "A05:2025", "API3:2023"]
Y = np.array([[0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 1, 0, 0],
              [0, 0, 0, 0], [0, 0, 0, 0], [0, 1, 1, 0], [0, 0, 0, 0]] * 4)
# Variante donde las cuatro categorías sí tienen positivos (sin predictores constantes).
Y_COMPLETA = Y.copy()
Y_COMPLETA[7::8, 3] = 1

BINARIZADOR = MultiLabelBinarizer().fit([[c] for c in CLASES])


def entrenar(algoritmo, y=Y):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return construir_pipeline(algoritmo).fit(TEXTOS, y)


class Pipelines(unittest.TestCase):
    def test_los_algoritmos_entrenan_y_dan_una_puntuacion_por_categoria(self):
        for algoritmo in HIPERPARAMETROS:
            with self.subTest(algoritmo=algoritmo):
                puntos = puntuar(entrenar(algoritmo), ["os.system(cmd)", "return 1"])
                self.assertEqual(puntos.shape, (2, len(CLASES)))
                self.assertTrue(((puntos >= 0) & (puntos <= 1)).all())

    def test_categoria_sin_ejemplos_nunca_se_asigna(self):
        """Regresión: con LinearSVC, API3 sin positivos se predecía en TODOS los fragmentos (margen 0 -> 0,5)."""
        for algoritmo in HIPERPARAMETROS:
            with self.subTest(algoritmo=algoritmo):
                self.assertTrue((puntuar(entrenar(algoritmo), TEXTOS)[:, 3] == 0).all())

    def test_la_causa_es_el_margen_cero_del_predictor_constante(self):
        """Documenta por qué existe el parche de `puntuar`: sin él, sigmoide(0) = 0,5 pasa el umbral."""
        margen = entrenar("linearsvc").decision_function(TEXTOS)
        self.assertTrue((margen[:, 3] == 0).all())

    def test_hiperparametros_se_pueden_cambiar_sin_tocar_los_de_referencia(self):
        pipeline = construir_pipeline("rf", n_estimators=5)
        self.assertEqual(pipeline.named_steps["clasificador"].estimator.n_estimators, 5)
        self.assertEqual(HIPERPARAMETROS["rf"]["n_estimators"], 300)
        self.assertEqual(construir_pipeline("lr", tfidf={"min_df": 2}).named_steps["tfidf"].min_df, 2)

    def test_algoritmo_desconocido(self):
        with self.assertRaises(ValueError):
            construir_pipeline("knn")


class ContratoConLaCli(unittest.TestCase):
    def test_el_predictor_no_asigna_una_categoria_sin_positivos(self):
        """Regresión del fallo de API3: con LinearSVC el Predictor la asignaba a TODOS los fragmentos."""
        with tempfile.TemporaryDirectory() as tmp:
            pipeline = entrenar("linearsvc")                       # en Y, la columna API3 no tiene positivos
            ruta = Path(tmp) / "modelo.joblib"
            joblib.dump(construir_artefacto(pipeline, BINARIZADOR, "prueba", len(TEXTOS), "linearsvc"), ruta)
            predictor = Predictor(ruta, umbral=0.5)
            for fragmento in set(TEXTOS):
                etiquetas, _ = predictor.predecir(fragmento)
                self.assertNotIn("API3:2023", etiquetas)

    def test_el_predictor_usa_la_misma_regla_que_puntuar(self):
        """Con categorías no constantes, `puntuar >= umbral` y `Predictor.predecir` dan las mismas etiquetas."""
        fragmentos = ["os.system('ping ' + host)", "return jsonify(ok=True)", "eval(request.form['x'])"]
        for algoritmo in HIPERPARAMETROS:
            with self.subTest(algoritmo=algoritmo), tempfile.TemporaryDirectory() as tmp:
                pipeline = entrenar(algoritmo, Y_COMPLETA)
                ruta = Path(tmp) / "modelo.joblib"
                joblib.dump(construir_artefacto(pipeline, BINARIZADOR, "prueba", len(TEXTOS), algoritmo), ruta)
                predictor = Predictor(ruta, umbral=0.5)
                for fragmento in fragmentos:
                    puntos = puntuar(pipeline, [fragmento])[0]
                    esperadas = [c for c, p in zip(CLASES, puntos) if p >= 0.5]
                    etiquetas, confianza = predictor.predecir(fragmento)
                    self.assertEqual(etiquetas, esperadas)
                    self.assertAlmostEqual(confianza, float(puntos.max()), places=6)

    def test_umbrales_por_categoria_y_desplazamiento_de_la_cli(self):
        """v0.3.0: cada categoría tiene su umbral; `--threshold` lo desplaza (0,5 = sin cambio)."""
        pipeline = entrenar("lr", Y_COMPLETA)
        fragmento = "os.system('ping ' + host)"
        puntos = puntuar(pipeline, [fragmento])[0]
        umbrales = [float(p) + 0.01 if c == "A04:2025" else 0.0 for c, p in zip(CLASES, puntos)]  # A04 justo debajo
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "modelo.joblib"
            artefacto = construir_artefacto(pipeline, BINARIZADOR, "prueba", len(TEXTOS), "lr")
            joblib.dump({**artefacto, "umbrales": umbrales}, ruta)
            self.assertEqual(Predictor(ruta, umbral=0.5).predecir(fragmento)[0], [c for c in CLASES if c != "A04:2025"])
            self.assertEqual(Predictor(ruta, umbral=0.49).predecir(fragmento)[0], CLASES)
            self.assertEqual(Predictor(ruta, umbral=1.5).predecir(fragmento)[0], [])

    def test_la_compuerta_bloquea_las_categorias(self):
        pipeline = entrenar("lr", Y_COMPLETA)
        compuerta = construir_pipeline("lr").fit(TEXTOS, Y_COMPLETA.any(axis=1).astype(int))
        fragmento = "eval(request.form['x'])"
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "modelo.joblib"
            artefacto = construir_artefacto(pipeline, BINARIZADOR, "prueba", len(TEXTOS), "lr")
            joblib.dump({**artefacto, "umbrales": [0.0] * len(CLASES), "compuerta": compuerta,
                         "umbral_compuerta": 1.01}, ruta)  # nada supera la compuerta
            predictor = Predictor(ruta)
            self.assertEqual(predictor.predecir(fragmento)[0], [])
            self.assertGreater(predictor.probabilidad_vulnerable(fragmento), 0.5)

    def test_explicacion_por_tokens_es_shap_lineal(self):
        """`explicar_tokens` = coef · (x − media), lo mismo que `shap.LinearExplainer`; sin `coef_` (rf) da []."""
        pipeline = entrenar("lr", Y_COMPLETA)
        fragmento = "os.system('ping ' + host)"
        media = np.asarray(pipeline.named_steps["tfidf"].transform(TEXTOS).mean(axis=0)).ravel()
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "modelo.joblib"
            artefacto = construir_artefacto(pipeline, BINARIZADOR, "prueba", len(TEXTOS), "lr")
            joblib.dump({**artefacto, "media_tfidf": media}, ruta)
            predictor = Predictor(ruta)
            tokens = predictor.explicar_tokens(fragmento, ["A04:2025"], n=50)
            dunder = predictor.explicar_tokens(TEXTOS[7], ["API3:2023"], n=50)  # en Y_COMPLETA, fila 7 es API3
        self.assertIn("__init__", [t["token"] for t in dunder])  # el nombre no se corta en «__»
        self.assertTrue(tokens)
        self.assertEqual([t["peso"] for t in tokens], sorted((t["peso"] for t in tokens), reverse=True))
        vectorizador = pipeline.named_steps["tfidf"]
        estimador = pipeline.named_steps["clasificador"].estimators_[CLASES.index("A04:2025")]
        x = vectorizador.transform([fragmento]).toarray().ravel()
        esperado = np.ravel(estimador.coef_) * (x - media)
        nombres = list(vectorizador.get_feature_names_out())
        for t in tokens:
            self.assertAlmostEqual(t["peso"], esperado[nombres.index(t["token"])], places=4)
        try:
            import shap
        except ImportError:
            pass
        else:
            from scipy import sparse
            valores = shap.LinearExplainer((estimador.coef_, estimador.intercept_),
                                           sparse.csr_matrix(media[None, :])).shap_values(
                vectorizador.transform([fragmento]))
            np.testing.assert_allclose(np.ravel(valores), esperado, atol=1e-9)
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "modelo.joblib"
            joblib.dump(construir_artefacto(entrenar("rf", Y_COMPLETA), BINARIZADOR, "prueba", len(TEXTOS), "rf"), ruta)
            self.assertEqual(Predictor(ruta).explicar_tokens(fragmento, ["A04:2025"]), [])

    def test_artefacto_construido_tiene_las_claves_del_contrato(self):
        artefacto = construir_artefacto(entrenar("lr"), BINARIZADOR, "0.0-prueba", len(TEXTOS), "lr")
        for clave in ("pipeline", "binarizador", "version", "categorias", "registros_entrenamiento"):
            self.assertIn(clave, artefacto)
        self.assertEqual(artefacto["categorias"], list(BINARIZADOR.classes_))
        self.assertEqual(artefacto["columnas_entrada"], ["codigo"])

    @unittest.skipUnless((RAIZ / "models" / "vulnminer_baseline.joblib").exists(), "no hay modelo versionado")
    def test_el_modelo_versionado_cumple_el_contrato(self):
        artefacto = joblib.load(RAIZ / "models" / "vulnminer_baseline.joblib")
        for clave in ("pipeline", "binarizador", "version", "categorias", "registros_entrenamiento"):
            self.assertIn(clave, artefacto)
        self.assertEqual(artefacto["categorias"], list(artefacto["binarizador"].classes_))
        puntos = puntuar(artefacto["pipeline"], ["def f(x):\n    return x"])
        self.assertEqual(puntos.shape, (1, len(artefacto["categorias"])))


class CargarDataset(unittest.TestCase):
    def test_no_vulnerable_equivale_a_ninguna_categoria(self):
        datos, Y_real, binarizador = cargar_dataset()
        self.assertEqual(Y_real.shape, (len(datos), len(binarizador.classes_)))
        con_categoria = Y_real.any(axis=1)
        self.assertTrue((con_categoria == (datos["vulnerable"] == 1).to_numpy()).all())

    def test_categorias_en_orden_alfabetico_y_solo_las_evaluadas(self):
        _, _, binarizador = cargar_dataset()
        clases = list(binarizador.classes_)
        self.assertEqual(clases, sorted(clases))
        self.assertTrue(all(c.startswith(("A", "API")) and ":" in c for c in clases))


if __name__ == "__main__":
    unittest.main()
