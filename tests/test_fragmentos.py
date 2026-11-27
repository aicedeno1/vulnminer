"""Pruebas de src/vulnminer/fragmentos.py.  Ejecutar:  python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.fragmentos import (contar_marcas, enmascarar, fragmentar, normalizar_codigo,  # noqa: E402
                                  partir_por_blancos, quitar_comentarios)


class Normalizacion(unittest.TestCase):
    def test_enmascara_nombres_delatores_por_partes(self):
        self.assertEqual(enmascarar("def bad_query(goodPath, isVuln, x): unsafeEval(x) + myHardcodedKey"),
                         "def (, , x): (x) + ")

    def test_no_toca_apis_legitimas_ni_prefijos(self):
        texto = "HttpResponseBadRequest(); new WeakMap(); yaml.unsafe_load(s); badge; goodbye; dangerouslySetInnerHTML"
        self.assertEqual(enmascarar(texto), texto)

    def test_aplanado_y_multilinea_dan_lo_mismo(self):
        self.assertEqual(normalizar_codigo("def F(a):\n    return  a"), normalizar_codigo("def f(a): return a"))


class QuitarComentarios(unittest.TestCase):
    def test_python_conserva_almohadilla_dentro_de_cadena(self):
        self.assertEqual(quitar_comentarios('x = "a#b"  # nota\n# solo comentario\ny = 1', "python"),
                         'x = "a#b"\ny = 1')

    def test_python_bloque_con_sangria(self):
        self.assertEqual(quitar_comentarios("    def f():\n        return 1  # uno", "python"),
                         "def f():\n    return 1")

    def test_js_conserva_url_con_doble_barra(self):
        self.assertEqual(quitar_comentarios('const u = "http://x.com/a"; // fin', "javascript"),
                         'const u = "http://x.com/a";')

    def test_js_comentario_de_bloque_multilinea(self):
        self.assertEqual(quitar_comentarios("a();\n/* uno\n dos */\nb();", "javascript"), "a();\nb();")

    def test_js_plantilla_con_barras(self):
        self.assertEqual(quitar_comentarios("const q = `//no es comentario`; // si", "typescript"),
                         "const q = `//no es comentario`;")

    def test_js_regex_con_acento_grave_no_abre_plantilla(self):
        # Caso real de CodeQL: /\`/g se tomaba por el inicio de una plantilla y dejaba de quitar comentarios.
        js = 'r = r.replace(/\\`/g, "");\nf(x); // $ Alert\n'
        self.assertEqual(quitar_comentarios(js, "javascript"), 'r = r.replace(/\\`/g, "");\nf(x);')

    def test_js_regex_con_comillas_y_barras(self):
        js = "const a = s.split(/['\"\\/]/); // c\nconst b = x / 2 / 3; // d\n"
        self.assertEqual(quitar_comentarios(js, "javascript"),
                         "const a = s.split(/['\"\\/]/);\nconst b = x / 2 / 3;")

    def test_js_comentario_dentro_de_expresion_de_plantilla(self):
        js = "const s = `a ${data /* $ Alert */} b`; // fin\n"
        self.assertEqual(quitar_comentarios(js, "javascript"), "const s = `a ${data } b`;")

    def test_js_jsx_autocierre_y_cierre_de_etiqueta(self):
        js = "x = <A b={c}/>; // $ Alert\ny = <script>{d}</script> {/* $ Alert */}\n"
        self.assertEqual(quitar_comentarios(js, "javascript"), "x = <A b={c}/>;\ny = <script>{d}</script> {}")

    def test_dockerfile_y_yaml(self):
        self.assertEqual(quitar_comentarios("# base\nFROM python:3.12  # imagen\nRUN echo a#b", "dockerfile"),
                         "FROM python:3.12\nRUN echo a#b")


class Marcas(unittest.TestCase):
    def test_marcas_de_codeql_y_bandit(self):
        t = ("x = f(a)  # $ Alert\n# GOOD: seguro\n# bad alternate forms\n// OK - algo\n"
             "y = 1  # $ MISSING: Alert\nz = 2  # OK, FP\n# Possible hardcoded password")
        self.assertEqual(contar_marcas(t), {"alerta": 2, "seguro": 2, "especial": 2})


    def test_unrelated_no_es_seguro(self):
        self.assertEqual(contar_marcas("#unrelated\nrun(debug=True)"), {"alerta": 0, "seguro": 0, "especial": 0})


class Fragmentacion(unittest.TestCase):
    PY = ("import os\n\n# vulnerable\ndef a(x):\n    os.system(x)\n\n\ndef b(x):\n    return x\n\n"
          "class C:\n    def m(self):\n        return 1\n")

    def test_python_funciones_por_separado_y_comentario_pegado(self):
        fr = fragmentar(self.PY, "python")
        self.assertEqual([f.inicio for f in fr], [1, 3, 8, 12])
        self.assertTrue(fr[1].texto.startswith("# vulnerable"))
        self.assertIn("def m(self)", fr[3].texto)

    def test_python_sin_linea_en_blanco_es_un_bloque(self):
        fr = fragmentar("a = 1\nb = 2\n\nc = 3\n", "python")
        self.assertEqual([(f.inicio, f.fin) for f in fr], [(1, 2), (4, 4)])

    def test_python_2_cae_a_parrafos(self):
        fr = fragmentar("print 'a'\n\nprint 'b'\n", "python")
        self.assertEqual(len(fr), 2)

    def test_js_manejador_con_lineas_en_blanco_dentro_es_un_bloque(self):
        js = "app.get('/a', (req, res) => {\n  f();\n\n  g();\n});\n\nconst x = 1;\n"
        fr = fragmentar(js, "javascript")
        self.assertEqual([(f.inicio, f.fin) for f in fr], [(1, 5), (7, 7)])

    def test_js_comentario_antes_del_codigo_va_con_el_codigo(self):
        fr = fragmentar("// BAD: abierto\napp.use(cors());\n\n// GOOD\napp.use(cors({ origin: 'x' }));\n",
                        "javascript")
        self.assertEqual(len(fr), 2)
        self.assertTrue(fr[0].texto.startswith("// BAD"))

    def test_bloque_largo_se_parte_por_blancos(self):
        txt = "\n\n".join(f"a{i} = {i}\nb{i} = {i}" for i in range(10))  # 10 párrafos de 2 líneas
        fr = fragmentar(txt + "\n", "python", max_lineas=6)
        self.assertTrue(all(f.fin - f.inicio + 1 <= 6 for f in fr))
        self.assertGreater(len(fr), 1)

    def test_configuracion_es_un_solo_fragmento(self):
        self.assertEqual(len(fragmentar("FROM a\n\nRUN b\n", "dockerfile")), 1)

    def test_partir_por_blancos(self):
        self.assertEqual(len(partir_por_blancos("a\nb\n\nc")), 2)


if __name__ == "__main__":
    unittest.main()
