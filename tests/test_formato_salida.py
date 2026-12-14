"""Formato de salida de la CLI según el enunciado: 13 campos por hallazgo (§8.3.2) y resumen en consola (§8.3.1)."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.__main__ import escanear, main, parser
from vulnminer.hallazgos import DESCRIPCION, RECOMENDACION, SEVERIDAD
from vulnminer.reportes import renderizar_html, resumen_consola

# Los 13 datos mínimos del enunciado y las claves del JSON que los llevan.
CAMPOS_DEL_ENUNCIADO = {
    1: ["id"], 2: ["microservicio"], 3: ["archivo"], 4: ["linea_inicio", "linea_fin"], 5: ["descripcion"],
    6: ["evidencia"], 7: ["categorias_owasp_2025"], 8: ["categorias_api_2023"], 9: ["cwe"],
    10: ["confianza_modelo"], 11: ["severidad", "justificacion_severidad"], 12: ["recomendacion"],
    13: ["estado_verificacion"],
}


class FalsoPredictor:
    """Siempre devuelve las mismas etiquetas: así la prueba no depende del modelo entrenado."""
    llamadas = 0
    version = "prueba"

    def __init__(self, ruta, umbral=0.5):
        FalsoPredictor.llamadas = 0

    def predecir(self, codigo):
        FalsoPredictor.llamadas += 1
        return ["A05:2025", "API7:2023"], 0.9


def proyecto(raiz: Path, archivos: dict[str, str]) -> Path:
    for ruta, texto in archivos.items():
        destino = raiz / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
    return raiz


def hallazgo(servicio="user-service", archivo="src/app.py", inicio=42, fin=42, severidad="alta", confianza=0.86):
    return {"id": f"{archivo}:{inicio}-{fin}", "microservicio": servicio, "archivo": archivo,
            "linea_inicio": inicio, "linea_fin": fin, "categorias_owasp_2025": ["A01:2025"],
            "categorias_api_2023": ["API7:2023"], "cwe": ["CWE-22"], "severidad": severidad,
            "justificacion_severidad": "porque sí", "confianza_modelo": confianza,
            "estado_verificacion": "potencial (requiere verificación)", "recomendacion": "Validar.",
            "descripcion": "Posible problema de prueba."}


class Hallazgo(unittest.TestCase):
    def test_trae_los_13_datos_minimos_del_enunciado(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("vulnminer.__main__.Predictor", FalsoPredictor):
            raiz = proyecto(Path(tmp) / "tienda", {"services/auth/app.py": "def f(x):\n    return g(x)\n"})
            reporte = escanear(parser().parse_args(["scan", str(raiz)]))
        self.assertTrue(reporte["hallazgos"], "el predictor falso debería producir al menos un hallazgo")
        for h in reporte["hallazgos"]:
            for numero, claves in CAMPOS_DEL_ENUNCIADO.items():
                for clave in claves:
                    self.assertIn(clave, h, f"falta el dato {numero} del enunciado ({clave})")
            for clave in ("descripcion", "evidencia", "justificacion_severidad", "recomendacion",
                          "estado_verificacion", "cwe"):
                self.assertTrue(h[clave], f"{clave} no debe venir vacío")
            self.assertEqual(h["microservicio"], "services/auth")

    def test_el_reporte_lista_los_microservicios_y_cuenta_lo_que_no_clasifica(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("vulnminer.__main__.Predictor", FalsoPredictor):
            raiz = proyecto(Path(tmp) / "tienda", {
                "services/auth/app.py": "def f(x):\n    return g(x)\n", "services/auth/requirements.txt": "flask\n",
                "services/cat/main.js": "const a = 1;\n", "services/cat/package.json": "{}\n"})
            reporte = escanear(parser().parse_args(["scan", str(raiz)]))
        self.assertEqual(reporte["microservicios"], ["services/auth", "services/cat"])
        self.assertEqual(reporte["archivos_analizados"], 2)
        self.assertEqual(reporte["archivos_sin_modelo"], 2)
        self.assertEqual(reporte["proyecto"], "tienda")

    def test_las_dependencias_no_se_mandan_al_modelo(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("vulnminer.__main__.Predictor", FalsoPredictor):
            raiz = proyecto(Path(tmp) / "tienda", {"services/api/requirements.txt": "flask\n",
                                                   "services/api/package.json": "{}\n",
                                                   "services/api/openapi.yml": "openapi: 3.0.0\n"})
            reporte = escanear(parser().parse_args(["scan", str(raiz)]))
            self.assertEqual(FalsoPredictor.llamadas, 0)
        self.assertEqual(reporte["hallazgos"], [])
        self.assertEqual(reporte["archivos_sin_modelo"], 3)

    def test_cada_categoria_evaluada_tiene_descripcion_y_recomendacion_propias(self):
        self.assertEqual(set(DESCRIPCION), set(SEVERIDAD))
        self.assertEqual(set(RECOMENDACION), set(SEVERIDAD))
        # Regresión: API7 y API8 tenían la recomendación de otras categorías (API4 y API6).
        self.assertIn("límites", RECOMENDACION["API4:2023"])
        self.assertNotIn("API3:2023", SEVERIDAD)  # no evaluada desde v0.3.0
        self.assertIn("host", RECOMENDACION["API7:2023"])
        self.assertIn("CORS", RECOMENDACION["API8:2023"])
        self.assertNotIn("consumo", RECOMENDACION["API7:2023"])
        self.assertNotIn("flujos de negocio", RECOMENDACION["API8:2023"])


class Consola(unittest.TestCase):
    def reporte(self, hallazgos):
        return {"proyecto": "proyecto-microservicios", "raiz": "/x/proyecto-microservicios",
                "microservicios": ["user-service", "product-service", "gateway"],
                "archivos_analizados": 125, "fragmentos_analizados": 300, "hallazgos": hallazgos}

    def test_sigue_el_formato_de_ejemplo_del_enunciado(self):
        texto = resumen_consola(self.reporte([hallazgo()]), ["reportes/reporte.json", "reportes/reporte.html"])
        for esperado in ("VULNMINER - SECURITY SCAN", "Proyecto: proyecto-microservicios",
                         "Microservicios identificados: 3", "Archivos analizados: 125", "Hallazgos potenciales: 1",
                         "HALLAZGO 001", "Servicio: user-service", "Archivo: src/app.py", "Linea: 42",
                         "OWASP Top 10: A01:2025", "OWASP API: API7:2023", "Problema potencial:",
                         "Posible problema de prueba.", "Confianza del modelo: 0.86", "Severidad estimada: Alta",
                         "Estado: potencial", "REPORTES GENERADOS", "reportes/reporte.json", "reportes/reporte.html"):
            self.assertIn(esperado, texto)
        self.assertTrue(texto.startswith("=" * 40) and texto.endswith("=" * 40))

    def test_la_explicacion_por_tokens_es_opcional_en_el_html(self):
        con = {**hallazgo(), "explicacion_tokens": {"metodo": "shap-lineal",
                                                    "tokens": [{"token": "<os.system>", "tipo": "palabra", "peso": 0.64}]}}
        html = renderizar_html(self.reporte([con]))
        self.assertIn("Tokens (shap-lineal)", html)
        self.assertIn("&lt;os.system&gt;", html)
        self.assertNotIn("Tokens (", renderizar_html(self.reporte([hallazgo()])))

    def test_un_fragmento_de_varias_lineas_muestra_el_rango(self):
        self.assertIn("Linea: 10-18", resumen_consola(self.reporte([hallazgo(inicio=10, fin=18)])))

    def test_ordena_por_severidad_y_luego_por_confianza(self):
        texto = resumen_consola(self.reporte([
            hallazgo(archivo="b.py", severidad="media", confianza=0.99), hallazgo(archivo="c.py", confianza=0.60),
            hallazgo(archivo="a.py", confianza=0.90)]))
        self.assertLess(texto.index("Archivo: a.py"), texto.index("Archivo: c.py"))
        self.assertLess(texto.index("Archivo: c.py"), texto.index("Archivo: b.py"))

    def test_primero_los_confirmados_por_una_regla_y_al_final_los_pendientes(self):
        confirmado = hallazgo(archivo="b.py", severidad="media", confianza=0.50)
        confirmado["indicadores_estaticos"] = [{"regla": "sql_concatenado", "cwe": "CWE-89", "linea": 1,
                                                "coincide_con_modelo": True}]
        pendiente = hallazgo(archivo="c.py", confianza=0.99)
        pendiente["estado_verificacion"] = "pendiente de revisión (evidencia insuficiente)"
        texto = resumen_consola(self.reporte([pendiente, hallazgo(archivo="a.py", confianza=0.90), confirmado]))
        self.assertLess(texto.index("Archivo: b.py"), texto.index("Archivo: a.py"))
        self.assertLess(texto.index("Archivo: a.py"), texto.index("Archivo: c.py"))

    def test_limita_los_hallazgos_detallados_y_avisa_cuantos_faltan(self):
        hallazgos = [hallazgo(archivo=f"f{i}.py") for i in range(5)]
        texto = resumen_consola(self.reporte(hallazgos), max_hallazgos=2)
        self.assertIn("HALLAZGO 002", texto)
        self.assertNotIn("HALLAZGO 003", texto)
        self.assertIn("y 3 hallazgo(s) más en el reporte", texto)
        self.assertIn("Hallazgos potenciales: 5", texto)
        self.assertIn("HALLAZGO 005", resumen_consola(self.reporte(hallazgos), max_hallazgos=0))

    def test_sin_hallazgos(self):
        texto = resumen_consola(self.reporte([]))
        self.assertIn("Hallazgos potenciales: 0", texto)
        self.assertIn("No se detectaron hallazgos", texto)
        self.assertIn("(ninguno)", texto)

    def test_avisa_de_los_archivos_que_el_modelo_no_cubre(self):
        reporte = {**self.reporte([]), "archivos_sin_modelo": 4}
        self.assertIn("sin cobertura del modelo (dependencias, OpenAPI, application.yml/properties o Java): 4",
                      resumen_consola(reporte))

    def test_main_imprime_el_resumen_y_escribe_los_reportes(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("vulnminer.__main__.Predictor", FalsoPredictor):
            raiz = proyecto(Path(tmp) / "tienda", {"services/auth/app.py": "def f(x):\n    return g(x)\n"})
            salida = Path(tmp) / "reportes"
            consola = io.StringIO()
            argv = ["vulnminer", "scan", str(raiz), "--format", "json,html", "--output", str(salida)]
            with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(consola):
                # El predictor falso da hallazgos de severidad alta y estado «potencial»: bloquean (código 1).
                self.assertEqual(main(), 1)
            self.assertTrue((salida / "reporte.json").exists() and (salida / "reporte.html").exists())
            self.assertEqual(json.loads((salida / "reporte.json").read_text(encoding="utf-8"))["microservicios"],
                             ["services/auth"])
        texto = consola.getvalue()
        self.assertIn("VULNMINER - SECURITY SCAN", texto)
        self.assertIn("Microservicios identificados: 1", texto)
        self.assertIn("REPORTES GENERADOS", texto)
        self.assertIn("reporte.json", texto)
        self.assertIn("reporte.html", texto)


class Html(unittest.TestCase):
    def test_muestra_el_problema_potencial_y_la_justificacion_de_la_severidad(self):
        html = renderizar_html({"modelo": "t", "raiz": "x", "archivos_analizados": 1, "fragmentos_analizados": 1,
                                "microservicios": ["a", "b"], "archivos_sin_modelo": 2, "hallazgos": [hallazgo()]})
        self.assertIn("Problema potencial", html)
        self.assertIn("Posible problema de prueba.", html)
        self.assertIn('title="porque sí"', html)
        self.assertIn("Microservicios: 2", html)
        self.assertIn("2 archivo(s) de dependencias, OpenAPI", html)


if __name__ == "__main__":
    unittest.main()
