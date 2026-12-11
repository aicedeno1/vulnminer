"""M3 del plan de trabajo: la política de bloqueo vive en un archivo versionado y cambiar solo el archivo cambia el
resultado de un mismo escaneo."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.__main__ import main
from vulnminer.hallazgos import ESTADO_PENDIENTE, ESTADO_POTENCIAL
from vulnminer.politica import POLITICA_POR_DEFECTO, cargar_politica

RAIZ = Path(__file__).resolve().parents[1]
CODIGO = "def f(x):\n    return g(x)\n"


class PredictorBloqueante:
    """Un hallazgo de severidad alta, estado «potencial» y confianza 0,9."""
    version = "prueba"

    def __init__(self, ruta, umbral=0.5):
        pass

    def predecir(self, codigo):
        return ["A05:2025"], 0.9


class PredictorPocoSeguro(PredictorBloqueante):
    """Severidad alta y estado «potencial», pero con confianza 0,66 y sin ninguna regla estática que lo respalde."""

    def predecir(self, codigo):
        return ["A04:2025"], 0.66


class PredictorDudoso(PredictorBloqueante):
    """El mismo hallazgo, pero el modelo duda y ninguna regla lo confirma: queda pendiente de revisión."""

    def probabilidad_vulnerable(self, codigo):
        return 0.2

    def margen(self, codigo, etiquetas):
        return 0.0


def politica(**cambios):
    return json.dumps({"severidad_minima": "alta", "estados_que_bloquean": [ESTADO_POTENCIAL],
                       "confianza_minima": 0.0, **cambios}, ensure_ascii=False)


class CargarPolitica(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def escribir(self, texto, codificacion="utf-8") -> Path:
        destino = Path(self.tmp.name) / "politica.json"
        destino.write_bytes(texto.encode(codificacion))
        return destino

    def test_el_archivo_del_repositorio_tiene_los_valores_por_defecto(self):
        self.assertEqual(cargar_politica(RAIZ / "vulnminer-politica.json"), POLITICA_POR_DEFECTO)

    def test_acepta_un_archivo_minimo_y_normaliza(self):
        leida = cargar_politica(self.escribir(politica(estados_que_bloquean=[ESTADO_PENDIENTE, ESTADO_PENDIENTE],
                                                        confianza_minima=1, severidad_minima="media")))
        self.assertEqual(leida, {"severidad_minima": "media", "estados_que_bloquean": [ESTADO_PENDIENTE],
                                 "confianza_minima": 1.0, "confianza_minima_sin_regla": 1.0})
        self.assertIsInstance(leida["confianza_minima"], float)

    def test_las_claves_de_documentacion_no_cambian_el_resultado(self):
        con_doc = json.loads(politica(confianza_minima_sin_regla=0.7))
        con_doc.update(version=1, descripcion="texto libre")
        self.assertEqual(cargar_politica(self.escribir(json.dumps(con_doc))), POLITICA_POR_DEFECTO)

    def test_acepta_utf8_con_bom(self):
        self.assertEqual(cargar_politica(self.escribir("﻿" + politica(confianza_minima_sin_regla=0.7))),
                         POLITICA_POR_DEFECTO)

    def test_un_archivo_mal_formado_es_un_error_claro(self):
        casos = {
            "no es json": "no es un JSON válido",
            "[]": "debe ser un objeto JSON",
            "{}": "faltan las claves",
            json.dumps({"severidad_minimo": "alta", "estados_que_bloquean": [ESTADO_POTENCIAL],
                        "confianza_minima": 0}): "claves desconocidas",   # una errata no puede ignorarse en silencio
            politica(severidad_minima="critica"): "severidad_minima debe ser una de",
            politica(severidad_minima="pendiente"): "severidad_minima debe ser una de",
            politica(severidad_minima=3): "severidad_minima debe ser una de",
            politica(estados_que_bloquean=[]): "estados_que_bloquean debe ser una lista no vacía",
            politica(estados_que_bloquean=["potencial"]): "estados_que_bloquean debe ser una lista no vacía",
            politica(estados_que_bloquean=ESTADO_POTENCIAL): "estados_que_bloquean debe ser una lista no vacía",
            politica(confianza_minima=1.5): "confianza_minima debe ser un número entre 0 y 1",
            politica(confianza_minima=-0.1): "confianza_minima debe ser un número entre 0 y 1",
            politica(confianza_minima="0.5"): "confianza_minima debe ser un número entre 0 y 1",
            politica(confianza_minima=True): "confianza_minima debe ser un número entre 0 y 1",
            '{"severidad_minima": "alta", "estados_que_bloquean": ["%s"], "confianza_minima": NaN}'
            % ESTADO_POTENCIAL: "confianza_minima debe ser un número entre 0 y 1",
        }
        for texto, mensaje in casos.items():
            with self.subTest(texto=texto[:60]), self.assertRaises(ValueError) as error:
                cargar_politica(self.escribir(texto))
            self.assertIn(mensaje, str(error.exception))

    def test_un_archivo_inexistente_es_un_error_no_una_politica_por_defecto(self):
        with self.assertRaises(FileNotFoundError):
            cargar_politica(Path(self.tmp.name) / "no_existe.json")

    def test_la_confianza_sin_regla_es_opcional_y_por_defecto_igual_a_la_general(self):   # M6
        self.assertEqual(cargar_politica(self.escribir(politica(confianza_minima=0.3)))["confianza_minima_sin_regla"],
                         0.3)
        leida = cargar_politica(self.escribir(politica(confianza_minima=0.3, confianza_minima_sin_regla=0.7)))
        self.assertEqual((leida["confianza_minima"], leida["confianza_minima_sin_regla"]), (0.3, 0.7))

    def test_la_confianza_sin_regla_se_valida(self):
        casos = {
            politica(confianza_minima=0.5, confianza_minima_sin_regla=0.4): "no puede ser menor que confianza_minima",
            politica(confianza_minima_sin_regla=1.5): "confianza_minima_sin_regla debe ser un número entre 0 y 1",
            politica(confianza_minima_sin_regla="0.7"): "confianza_minima_sin_regla debe ser un número entre 0 y 1",
            politica(confianza_minima_sin_regla=True): "confianza_minima_sin_regla debe ser un número entre 0 y 1",
        }
        for texto, mensaje in casos.items():
            with self.subTest(texto=texto[-50:]), self.assertRaises(ValueError) as error:
                cargar_politica(self.escribir(texto))
            self.assertIn(mensaje, str(error.exception))


class DesdeLaCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        servicio = self.raiz / "tienda" / "services" / "auth"
        servicio.mkdir(parents=True)
        (servicio / "app.py").write_text(CODIGO, encoding="utf-8")
        self.archivo = self.raiz / "politica.json"

    def correr(self, predictor, politica_json=None, archivo=None):
        """Devuelve (código, consola, errores, reporte.json)."""
        argv = ["vulnminer", "scan", str(self.raiz / "tienda"), "--output", str(self.raiz / "reportes")]
        if politica_json is not None:
            self.archivo.write_text(politica_json, encoding="utf-8")
        if archivo or politica_json is not None:
            argv += ["--policy", str(archivo or self.archivo)]
        consola, errores = io.StringIO(), io.StringIO()
        with mock.patch("vulnminer.__main__.Predictor", predictor), mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(consola), contextlib.redirect_stderr(errores):
            codigo = main()
        reporte = json.loads((self.raiz / "reportes" / "reporte.json").read_text(encoding="utf-8"))
        return codigo, consola.getvalue(), errores.getvalue(), reporte

    def test_cambiar_solo_el_archivo_cambia_el_resultado_de_un_mismo_escaneo(self):   # «Hecho cuando» de M3
        codigo, _, _, reporte = self.correr(PredictorBloqueante)   # sin --policy: la política por defecto
        self.assertEqual((codigo, reporte["resultado_general"]), (1, "vulnerabilidades"))
        codigo, _, _, reporte = self.correr(PredictorBloqueante, politica(confianza_minima=0.95))
        self.assertEqual((codigo, reporte["resultado_general"], reporte["bloqueantes"]), (0, "exitoso", 0))
        self.assertGreaterEqual(len(reporte["hallazgos"]), 1)   # el hallazgo sigue listado, solo deja de bloquear
        codigo, _, _, reporte = self.correr(PredictorBloqueante, politica(confianza_minima=0.5))
        self.assertEqual((codigo, reporte["resultado_general"]), (1, "vulnerabilidades"))

    def test_la_politica_puede_hacer_bloquear_lo_que_antes_era_advertencia(self):
        codigo, _, _, reporte = self.correr(PredictorDudoso)
        self.assertEqual((codigo, reporte["bloqueantes"]), (0, 0))
        estricta = politica(estados_que_bloquean=[ESTADO_POTENCIAL, ESTADO_PENDIENTE])
        codigo, _, _, reporte = self.correr(PredictorDudoso, estricta)
        self.assertEqual((codigo, reporte["resultado_general"]), (1, "vulnerabilidades"))

    def test_el_archivo_del_repositorio_se_comporta_como_la_politica_por_defecto(self):
        codigo, _, _, reporte = self.correr(PredictorBloqueante, archivo=RAIZ / "vulnminer-politica.json")
        self.assertEqual((codigo, reporte["resultado_general"]), (1, "vulnerabilidades"))

    def test_el_reporte_dice_que_politica_se_aplico_y_que_hallazgos_bloquean(self):
        _, consola, _, reporte = self.correr(PredictorBloqueante, politica(confianza_minima=0.5))
        self.assertEqual(reporte["politica"], {"archivo": str(self.archivo), "severidad_minima": "alta",
                                               "estados_que_bloquean": [ESTADO_POTENCIAL], "confianza_minima": 0.5,
                                               "confianza_minima_sin_regla": 0.5})
        self.assertEqual([h["bloqueante"] for h in reporte["hallazgos"]], [True])
        self.assertIn(f"Política de bloqueo: {self.archivo}", consola)
        self.assertIn("Bloqueante: Sí", consola)
        _, consola, _, reporte = self.correr(PredictorDudoso)
        self.assertEqual(reporte["politica"], {"archivo": None, **POLITICA_POR_DEFECTO})
        self.assertEqual([h["bloqueante"] for h in reporte["hallazgos"]], [False])
        self.assertIn("Política de bloqueo: por defecto", consola)
        self.assertIn("Bloqueante: No", consola)

    def test_una_politica_inexistente_sale_con_2_y_no_se_cae_a_la_de_por_defecto(self):
        codigo, _, errores, reporte = self.correr(PredictorBloqueante, archivo=self.raiz / "no_existe.json")
        self.assertEqual((codigo, reporte["resultado_general"]), (2, "error"))
        self.assertIn("error de ejecución (FileNotFoundError)", errores)

    def test_una_politica_invalida_sale_con_2(self):
        codigo, _, errores, reporte = self.correr(PredictorBloqueante, '{"severidad_minimo": "alta"}')
        self.assertEqual((codigo, reporte["resultado_general"], reporte["bloqueantes"]), (2, "error", 0))
        self.assertIn("claves desconocidas", errores)

    def test_sin_regla_que_lo_respalde_un_hallazgo_poco_seguro_no_bloquea(self):   # M6: el falso positivo de randomBytes
        codigo, _, _, reporte = self.correr(PredictorPocoSeguro)   # por defecto: sin regla se exige 0,70
        self.assertEqual((codigo, reporte["bloqueantes"]), (0, 0))
        self.assertEqual(len(reporte["hallazgos"]), 1)   # sigue listado como advertencia
        codigo, _, _, reporte = self.correr(PredictorPocoSeguro, politica(confianza_minima_sin_regla=0.5))
        self.assertEqual((codigo, reporte["bloqueantes"]), (1, 1))   # cambiando solo el archivo


if __name__ == "__main__":
    unittest.main()
