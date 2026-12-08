import sys
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
from sklearn.base import clone
from sklearn.preprocessing import MultiLabelBinarizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.fragmentos import normalizar_codigo
from vulnminer.predictor import Predictor, puntuar
from vulnminer.representacion_v2 import (NOMBRES_ESTRUCTURA, NOMBRES_REGLAS, RepresentacionV2, construir_pipeline_v2,
                                         filtrar_vocabulario, indicadores_binarios, literales_por_grupos,
                                         normalizar_codigo_v2, quitar_docstrings, vaciar_credenciales,
                                         vaciar_literales_raros, vocabulario_por_grupos)

SQL_CONCATENADO = ('def buscar(request):\n    q = "SELECT * FROM users WHERE id = " + request.args["id"]\n'
                   '    return db.execute(q)\n')
SQL_PARAMETRIZADO = ('def buscar(request):\n    return db.execute("SELECT * FROM users WHERE id = %s", (request.args["id"],))\n')


def indicador(nombre: str, texto: str) -> float:
    nombres = list(NOMBRES_REGLAS) + list(NOMBRES_ESTRUCTURA)
    return indicadores_binarios(texto)[nombres.index(nombre)]


class NormalizacionV2(unittest.TestCase):
    def test_vacia_el_valor_de_una_credencial_sin_dejar_marcador(self):
        self.assertEqual(vaciar_credenciales('password = "hgfedcba"'), 'password = ""')
        self.assertEqual(vaciar_credenciales("api_key: 'abc12345'"), "api_key: ''")
        self.assertEqual(vaciar_credenciales('{"secretAccessKey": "hgfedcba", "port": 80}'),
                         '{"secretAccessKey": "", "port": 80}')
        self.assertEqual(vaciar_credenciales("DB_PASSWORD = `hunter2`"), "DB_PASSWORD = ``")

    def test_no_toca_lo_que_se_lee_de_otra_parte(self):
        for texto in ('password = request.form["password"]', 'token = os.environ["TOKEN"]',
                      "const secret = process.env.SECRET", 'user = "admin"', 'nombre = "hgfedcba"'):
            self.assertEqual(vaciar_credenciales(texto), texto)

    def test_docstrings(self):
        codigo = 'def f(x):\n    """Hace algo\n    con varias líneas."""\n    return x\n'
        self.assertNotIn("Hace algo", quitar_docstrings(codigo))
        self.assertIn("return x", quitar_docstrings(codigo))
        # una cadena de triple comilla que es argumento (SQL) NO es un docstring
        sql = 'cur.execute(\n    """SELECT * FROM t WHERE id = %s""",\n    (i,))\n'
        self.assertEqual(quitar_docstrings(sql), sql)
        dos = 'def a():\n    """uno"""\n    return 1\n\ndef b():\n    """dos"""\n    return 2\n'
        self.assertEqual(quitar_docstrings(dos).count('"""'), 0)
        self.assertIn("return 2", quitar_docstrings(dos))  # no se come el código entre dos docstrings

    def test_normalizar_v2_quita_hgfedcba_y_no_cambia_el_resto(self):
        self.assertNotIn("hgfedcba", normalizar_codigo_v2('conn = connect(password="hgfedcba")'))
        limpio = "def f(a):\n    return subprocess.run(a, shell=True)\n"
        self.assertEqual(normalizar_codigo_v2(limpio), normalizar_codigo(limpio))
        self.assertNotEqual(normalizar_codigo('password = "x1234"'), normalizar_codigo_v2('password = "x1234"'))


class Vocabulario(unittest.TestCase):
    def test_solo_entran_las_palabras_de_varios_grupos(self):
        textos = ["os.system hgfedcba", "os.system flask", "os.system request", "request flask"]
        grupos = ["a", "a", "b", "c"]  # hgfedcba y flask... hgfedcba solo en el grupo a
        vocabulario = vocabulario_por_grupos(textos, grupos, 2)
        self.assertIn("os", vocabulario)        # grupos a y b
        self.assertIn("system", vocabulario)
        self.assertIn("request", vocabulario)   # b y c
        self.assertIn("flask", vocabulario)     # a y c
        self.assertNotIn("hgfedcba", vocabulario)
        self.assertEqual(filtrar_vocabulario("os.system hgfedcba", vocabulario).split(), ["os.system"])

    def test_dos_fragmentos_del_mismo_grupo_cuentan_una_vez(self):
        vocabulario = vocabulario_por_grupos(["uno raro", "dos raro", "tres raro"], ["g", "g", "g"], 2)
        self.assertNotIn("raro", vocabulario)


class LiteralesRaros(unittest.TestCase):
    def test_solo_se_vacian_los_literales_de_una_palabra_que_salen_de_pocos_grupos(self):
        textos = ["createHmac('sha256', 'hgfedcba')", "createHmac('sha256', 'password')", "x = req.body['password']",
                  'q = "SELECT * FROM t WHERE id = " + i']
        frecuentes = literales_por_grupos(textos, ["a", "b", "c", "d"], 2)
        self.assertEqual(frecuentes, frozenset({"sha256", "password"}))
        self.assertEqual(vaciar_literales_raros(textos[0], frecuentes), "createHmac('sha256', '')")
        self.assertEqual(vaciar_literales_raros(textos[1], frecuentes), textos[1])
        self.assertEqual(vaciar_literales_raros(textos[3], frecuentes), textos[3])  # con espacios: no es un valor

    def test_la_representacion_vacia_los_valores_posicionales(self):
        textos = ["auth('username', 'hgfedcba')", "auth('username', 'otro1234')", "auth('username', 'tercero9')",
                  "x = req.body['password']", "y = req.form['password']", "z = 1"]
        grupos = ["a", "b", "c", "d", "e", "f"]
        rep = RepresentacionV2(min_grupos_literales=2, reglas=False, estructura=False).fit(textos, groups=grupos)
        self.assertEqual(rep.literales_frecuentes_, frozenset({"username", "password"}))
        self.assertFalse(any("hgfedcba" in n for n in rep.get_feature_names_out()))
        with self.assertRaises(ValueError):
            RepresentacionV2(min_grupos_literales=2).fit(textos)


class Indicadores(unittest.TestCase):
    def test_sql_concatenado_frente_a_parametrizado(self):
        self.assertEqual(indicador("est_concat_o_formato", SQL_CONCATENADO), 1.0)
        self.assertEqual(indicador("est_consulta_parametrizada", SQL_CONCATENADO), 0.0)
        self.assertEqual(indicador("est_consulta_parametrizada", SQL_PARAMETRIZADO), 1.0)
        self.assertEqual(indicador("regla_sql_concatenado", SQL_CONCATENADO), 1.0)
        self.assertEqual(indicador("est_entrada_peticion", SQL_CONCATENADO), 1.0)

    def test_interacciones_entrada_a_sumidero_sin_contraparte_segura(self):
        self.assertEqual(indicador("int_entrada_a_sql_sin_parametros", SQL_CONCATENADO), 1.0)
        self.assertEqual(indicador("int_entrada_a_sql_sin_parametros", SQL_PARAMETRIZADO), 0.0)
        comando_con_entrada = "def f(request):\n    return subprocess.check_output(request.args['c'], shell=True)\n"
        comando_de_biblioteca = "def f(args):\n    return subprocess.check_output(args, shell=True)\n"
        self.assertEqual(indicador("int_entrada_a_comando", comando_con_entrada), 1.0)
        self.assertEqual(indicador("int_entrada_a_comando", comando_de_biblioteca), 0.0)  # sin entrada de la petición
        self.assertEqual(indicador("est_ejecuta_comando", comando_de_biblioteca), 1.0)
        self.assertEqual(indicador("int_endpoint_sin_autenticacion", "@app.get('/u')\ndef u():\n    return 1\n"), 1.0)
        self.assertEqual(indicador("int_endpoint_sin_autenticacion",
                                   "@app.get('/u')\n@login_required\ndef u():\n    return 1\n"), 0.0)

    def test_igual_en_varias_lineas_que_aplanado(self):
        # El dataset trae métodos de CVEfixes aplanados en una línea y la CLI los trae en varias: mismas columnas.
        aplanado = " ".join(linea.strip() for linea in SQL_CONCATENADO.splitlines())
        self.assertEqual(indicadores_binarios(SQL_CONCATENADO), indicadores_binarios(aplanado))

    def test_credencial_literal_se_ve_aunque_el_valor_se_vacie(self):
        literal = 'def conectar():\n    return connect(password="hgfedcba")\n'
        entorno = 'def conectar():\n    return connect(password=os.environ["DB_PASSWORD"])\n'
        self.assertEqual(indicador("est_credencial_literal", literal), 1.0)
        self.assertEqual(indicador("est_credencial_literal", entorno), 0.0)
        self.assertEqual(indicador("est_credencial_desde_entorno", entorno), 1.0)

    def test_dockerfile_sin_user_no_se_confunde_con_un_import(self):
        self.assertEqual(indicador("est_dockerfile_sin_user", "FROM node:18\nRUN npm install\nCMD node app.js\n"), 1.0)
        self.assertEqual(indicador("est_dockerfile_sin_user", "FROM node:18\nUSER node\nRUN npm install\n"), 0.0)
        self.assertEqual(indicador("est_dockerfile_sin_user", "from flask import Flask\napp = Flask(__name__)\n"), 0.0)

    def test_regexp_exec_de_js_no_es_ejecucion_de_sql(self):
        self.assertEqual(indicador("est_sql_ejecucion", "const m = /a(b)/.exec(texto)"), 0.0)
        self.assertEqual(indicador("est_sql_ejecucion", "cursor.execute(q)"), 1.0)

    def test_un_solo_bloque_si_se_apagan_los_indicadores(self):
        self.assertEqual(indicadores_binarios("x = 1", reglas=False, estructura=False), [])
        self.assertEqual(len(indicadores_binarios("x = 1")), len(NOMBRES_REGLAS) + len(NOMBRES_ESTRUCTURA))


class Transformador(unittest.TestCase):
    TEXTOS = [SQL_CONCATENADO, SQL_PARAMETRIZADO, 'def a():\n    return connect(password="hgfedcba")\n',
              "def b(x):\n    return x + 1\n", "def c(y):\n    return y * 2\n", "def d():\n    return 3\n"]
    GRUPOS = ["g1", "g2", "g3", "g4", "g5", "g6"]

    def test_necesita_grupos_con_vocabulario(self):
        with self.assertRaises(ValueError):
            RepresentacionV2(min_grupos=2).fit(self.TEXTOS)
        RepresentacionV2(min_grupos=1).fit(self.TEXTOS)  # sin vocabulario no hacen falta

    def test_columnas_y_nombres(self):
        rep = RepresentacionV2(min_grupos=2, peso_indicadores=2.0).fit(self.TEXTOS, groups=self.GRUPOS)
        matriz = rep.transform(self.TEXTOS)
        nombres = rep.get_feature_names_out()
        self.assertEqual(matriz.shape, (len(self.TEXTOS), len(nombres)))
        self.assertTrue(any(n.startswith("palabras__") for n in nombres))
        self.assertTrue(any(n.startswith("caracteres__") for n in nombres))
        columna = list(nombres).index("reglas__est_consulta_parametrizada")
        self.assertEqual(matriz[1, columna], 2.0)  # el indicador va multiplicado por el peso
        self.assertEqual(matriz[0, columna], 0.0)
        self.assertFalse(any("hgfedcba" in n for n in nombres))  # el valor de la credencial ya no entra

    def test_el_vocabulario_se_calcula_solo_con_el_entrenamiento(self):
        rep = RepresentacionV2(min_grupos=2).fit(["alfa beta", "alfa gamma"], groups=["a", "b"])
        self.assertEqual(rep.vocabulario_, frozenset({"alfa"}))
        rep.transform(["delta epsilon"])  # un texto nuevo no cambia el vocabulario
        self.assertEqual(rep.vocabulario_, frozenset({"alfa"}))

    def test_clone_conserva_los_parametros(self):
        rep = RepresentacionV2(min_grupos=3, reglas=False, peso_indicadores=0.5)
        copia = clone(rep)
        self.assertEqual((copia.min_grupos, copia.reglas, copia.peso_indicadores), (3, False, 0.5))

    def test_pipeline_artefacto_y_predictor(self):
        Y = MultiLabelBinarizer(classes=["A01:2025", "A05:2025"]).fit([[]]).transform(
            [["A05:2025"], [], ["A05:2025"], [], ["A01:2025"], []])
        binarizador = MultiLabelBinarizer(classes=["A01:2025", "A05:2025"]).fit([["A01:2025", "A05:2025"]])
        pipeline = construir_pipeline_v2("lr", RepresentacionV2(min_grupos=1), C=10).fit(self.TEXTOS, Y)
        self.assertEqual(puntuar(pipeline, self.TEXTOS).shape, (6, 2))
        artefacto = {"pipeline": pipeline, "binarizador": binarizador, "version": "prueba", "umbrales": [0.3, 0.3],
                     "media_tfidf": np.asarray(pipeline.named_steps["tfidf"].transform(self.TEXTOS).mean(axis=0)).ravel()}
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "modelo.joblib"
            joblib.dump(artefacto, ruta)
            predictor = Predictor(ruta)  # lo que hace la CLI: cargar, predecir, explicar
            etiquetas, confianza = predictor.predecir(SQL_CONCATENADO)
            self.assertIsInstance(confianza, float)
            tokens = predictor.explicar_tokens(SQL_CONCATENADO, ["A05:2025"], n=10)
            self.assertTrue(all({"token", "tipo", "peso"} <= set(t) for t in tokens))
            self.assertTrue(predictor.explicar_lineas(SQL_CONCATENADO.splitlines(), ["A05:2025"]))


CANDIDATO_A = Path(__file__).resolve().parents[1] / "models" / "vulnminer_v2_candidato_A.joblib"


@unittest.skipUnless(CANDIDATO_A.exists(), "no está el candidato A en models/")
class ModeloCandidatoA(unittest.TestCase):
    """El candidato A guardado en `models/` cumple el contrato con la CLI y no lleva rutas de la máquina de quien lo construyó."""

    def test_cumple_el_contrato(self):
        artefacto = joblib.load(CANDIDATO_A)
        for clave in ("pipeline", "binarizador", "version", "categorias", "registros_entrenamiento", "umbrales", "compuerta",
                      "umbral_compuerta", "media_tfidf"):
            self.assertIn(clave, artefacto)
        self.assertEqual(artefacto["categorias"], list(artefacto["binarizador"].classes_))
        self.assertEqual(len(artefacto["umbrales"]), len(artefacto["categorias"]))
        self.assertTrue(artefacto["version"].startswith("0.4.0"))

    def test_no_guarda_rutas_absolutas(self):
        artefacto = joblib.load(CANDIDATO_A)
        self.assertEqual(artefacto["dataset"], "data/processed/dataset_v1.csv")

    def test_predice_y_explica_con_los_indicadores(self):
        predictor = Predictor(CANDIDATO_A)
        etiquetas, confianza = predictor.predecir(SQL_CONCATENADO)
        self.assertIsInstance(confianza, float)
        categorias = list(predictor.binarizador.classes_)
        self.assertTrue(set(etiquetas) <= set(categorias))
        self.assertTrue(predictor.dataset.exists())  # la ruta relativa se resuelve desde la raíz del repo
        tipos = {t["tipo"] for t in predictor.explicar_tokens(SQL_CONCATENADO, categorias[:3], n=40)}
        self.assertTrue(tipos <= {"palabra", "caracteres", "indicador"})


if __name__ == "__main__":
    unittest.main()
