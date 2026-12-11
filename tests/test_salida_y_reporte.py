"""M2 y M4 del plan de trabajo: códigos de salida 0/1/2 y campos nuevos del reporte (contrato C1)."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.__main__ import commit_analizado, escanear, main, parser
from vulnminer.hallazgos import ESTADO_PENDIENTE, ESTADO_POTENCIAL
from vulnminer.politica import POLITICA_POR_DEFECTO, es_bloqueante
from vulnminer.predictor import Predictor as PredictorReal

SHA = "0123456789abcdef0123456789abcdef01234567"
CODIGO = "def f(x):\n    return g(x)\n"


class PredictorBloqueante:
    """Un hallazgo de severidad alta (A05) que queda «potencial»: bloquea según la política por defecto."""
    version = "prueba"

    def __init__(self, ruta, umbral=0.5):
        pass

    def predecir(self, codigo):
        return ["A05:2025"], 0.9


class PredictorDudoso(PredictorBloqueante):
    """El mismo hallazgo, pero el modelo duda y ninguna regla lo confirma: queda pendiente de revisión."""

    def probabilidad_vulnerable(self, codigo):
        return 0.2

    def margen(self, codigo, etiquetas):
        return 0.0


class PredictorSinHallazgos(PredictorBloqueante):
    def predecir(self, codigo):
        return [], 0.1


def proyecto(raiz: Path) -> Path:
    destino = raiz / "services" / "auth" / "app.py"
    destino.parent.mkdir(parents=True)
    destino.write_text(CODIGO, encoding="utf-8")
    return raiz


def hallazgo(severidad="alta", estado=ESTADO_POTENCIAL, confianza=0.9):
    return {"severidad": severidad, "estado_verificacion": estado, "confianza_modelo": confianza}


class Politica(unittest.TestCase):
    def test_bloquea_severidad_alta_con_estado_potencial(self):
        self.assertTrue(es_bloqueante(hallazgo()))

    def test_las_advertencias_no_bloquean(self):
        self.assertFalse(es_bloqueante(hallazgo(estado=ESTADO_PENDIENTE)))   # alta pero pendiente de revisión
        self.assertFalse(es_bloqueante(hallazgo(severidad="media")))          # potencial pero severidad media
        self.assertFalse(es_bloqueante(hallazgo(severidad="baja")))
        self.assertFalse(es_bloqueante(hallazgo(severidad="pendiente")))

    def test_un_campo_ausente_o_desconocido_nunca_bloquea(self):
        self.assertFalse(es_bloqueante({}))
        self.assertFalse(es_bloqueante({"severidad": "alta"}))
        self.assertFalse(es_bloqueante(hallazgo(severidad="critica")))

    def test_la_politica_se_puede_cambiar_sin_tocar_la_funcion(self):
        estricta = {**POLITICA_POR_DEFECTO, "severidad_minima": "media"}
        self.assertTrue(es_bloqueante(hallazgo(severidad="media"), estricta))
        con_confianza = {**POLITICA_POR_DEFECTO, "confianza_minima": 0.95}
        self.assertFalse(es_bloqueante(hallazgo(confianza=0.9), con_confianza))
        self.assertTrue(es_bloqueante(hallazgo(confianza=0.96), con_confianza))

    def test_sin_una_regla_que_lo_respalde_se_exige_mas_confianza(self):   # M6
        sin_regla = hallazgo(confianza=0.66)
        self.assertFalse(es_bloqueante(sin_regla))                               # por defecto: 0,70 sin regla
        self.assertTrue(es_bloqueante(hallazgo(confianza=0.70)))
        confirmado = {**sin_regla, "indicadores_estaticos": [{"regla": "r", "coincide_con_modelo": True}]}
        self.assertTrue(es_bloqueante(confirmado))                               # una regla lo respalda: basta 0,66
        confirmado_bajo = {**hallazgo(confianza=0.46), "indicadores_estaticos": [{"coincide_con_modelo": True}]}
        self.assertTrue(es_bloqueante(confirmado_bajo))
        de_otra_categoria = {**sin_regla, "indicadores_estaticos": [{"regla": "r", "coincide_con_modelo": False}]}
        self.assertFalse(es_bloqueante(de_otra_categoria))                       # una regla de otra categoría no cuenta
        sin_exigencia = {**POLITICA_POR_DEFECTO, "confianza_minima_sin_regla": 0.0}
        self.assertTrue(es_bloqueante(sin_regla, sin_exigencia))
        self.assertTrue(es_bloqueante(sin_regla, {k: v for k, v in sin_exigencia.items()
                                                  if k != "confianza_minima_sin_regla"}))   # política sin la clave


class CodigosDeSalida(unittest.TestCase):
    def ejecutar(self, extra=(), predictor=PredictorBloqueante, raiz=None):
        """Corre `vulnminer scan` y devuelve (código, stdout, stderr, carpeta de reportes)."""
        with tempfile.TemporaryDirectory() as tmp, mock.patch("vulnminer.__main__.Predictor", predictor):
            ruta = str(raiz) if raiz else str(proyecto(Path(tmp) / "tienda"))
            salida = Path(tmp) / "reportes"
            argv = ["vulnminer", "scan", ruta, "--output", str(salida), *extra]
            consola, errores = io.StringIO(), io.StringIO()
            with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(consola), \
                    contextlib.redirect_stderr(errores):
                codigo = main()
            reporte = salida / "reporte.json"
            datos = json.loads(reporte.read_text(encoding="utf-8")) if reporte.exists() else None
        return codigo, consola.getvalue(), errores.getvalue(), datos

    def test_sin_hallazgos_sale_con_0(self):
        codigo, _, _, reporte = self.ejecutar(predictor=PredictorSinHallazgos)
        self.assertEqual(codigo, 0)
        self.assertEqual((reporte["resultado_general"], reporte["bloqueantes"]), ("exitoso", 0))

    def test_con_bloqueantes_sale_con_1(self):
        codigo, consola, _, reporte = self.ejecutar()
        self.assertEqual(codigo, 1)
        self.assertEqual(reporte["resultado_general"], "vulnerabilidades")
        self.assertGreaterEqual(reporte["bloqueantes"], 1)
        self.assertEqual(reporte["bloqueantes"], sum(h["bloqueante"] for h in reporte["hallazgos"]))
        self.assertIn("Resultado: vulnerabilidades", consola)
        self.assertIn(f"Hallazgos bloqueantes: {reporte['bloqueantes']}", consola)

    def test_los_hallazgos_pendientes_se_listan_pero_no_bloquean(self):
        codigo, _, _, reporte = self.ejecutar(predictor=PredictorDudoso)
        self.assertEqual(codigo, 0)
        self.assertGreaterEqual(len(reporte["hallazgos"]), 1)
        self.assertEqual(reporte["bloqueantes"], 0)
        self.assertEqual(reporte["resultado_general"], "exitoso")

    def assert_error(self, resultado, mensaje):
        codigo, _, errores, reporte = resultado
        self.assertEqual(codigo, 2)
        self.assertIn(mensaje, errores)
        self.assertNotIn("Traceback", errores)
        self.assertEqual((reporte["resultado_general"], reporte["bloqueantes"], reporte["hallazgos"]),
                         ("error", 0, []))
        self.assertIn(mensaje.split(":")[0], reporte["error"])

    def test_modelo_inexistente_sale_con_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            falta = Path(tmp) / "no_existe.joblib"
            resultado = self.ejecutar(["--model", str(falta)], predictor=PredictorReal)
        self.assert_error(resultado, "error de ejecución (FileNotFoundError)")

    def test_modelo_corrupto_sale_con_2(self):   # E08: un .joblib corrupto no debe leerse como «vulnerabilidades»
        with tempfile.TemporaryDirectory() as tmp:
            roto = Path(tmp) / "roto.joblib"
            roto.write_bytes(b"esto no es un modelo")
            resultado = self.ejecutar(["--model", str(roto)], predictor=PredictorReal)
        self.assert_error(resultado, "error de ejecución (")

    def test_umbral_fuera_de_rango_sale_con_2(self):
        self.assert_error(self.ejecutar(["--threshold", "1.5"]), "--threshold debe estar entre 0 y 1")

    def test_commit_invalido_sale_con_2(self):
        self.assert_error(self.ejecutar(["--commit", "no-es-un-sha"]), "--commit debe ser un SHA hexadecimal")

    def test_ruta_sin_microservicios_sale_con_2(self):
        with tempfile.TemporaryDirectory() as vacia:
            resultado = self.ejecutar(raiz=vacia)
        self.assert_error(resultado, "no se encontraron microservicios")

    def test_ruta_inexistente_sale_con_2(self):
        self.assert_error(self.ejecutar(raiz=Path("/no/existe/para/vulnminer")),
                          "error de ejecución (FileNotFoundError): la ruta a escanear no existe")

    def test_ruta_inexistente_cuyo_padre_existe_no_escanea_el_padre(self):
        """Una errata en la ruta (`servicioz`) no puede analizar la carpeta de al lado y salir con 0 o con 1."""
        with tempfile.TemporaryDirectory() as tmp, mock.patch("vulnminer.__main__.Predictor", PredictorBloqueante):
            tienda = proyecto(Path(tmp) / "tienda")   # el padre de la ruta tiene un servicio con un hallazgo bloqueante
            argv = ["vulnminer", "scan", str(tienda / "no_existe"), "--output", str(Path(tmp) / "reportes")]
            errores = io.StringIO()
            with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(errores):
                self.assertEqual(main(), 2)
            self.assertIn("la ruta a escanear no existe", errores.getvalue())
            reporte = json.loads((Path(tmp) / "reportes" / "reporte.json").read_text(encoding="utf-8"))
            self.assertEqual((reporte["resultado_general"], reporte["bloqueantes"], reporte["hallazgos"]),
                             ("error", 0, []))

    def test_argumento_invalido_sale_con_2_por_argparse(self):
        with mock.patch.object(sys, "argv", ["vulnminer", "scan", ".", "--threshold", "abc"]), \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as salida:
            main()
        self.assertEqual(salida.exception.code, 2)

    def test_un_fallo_al_escribir_el_reporte_tambien_sale_con_2(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("vulnminer.__main__.Predictor", PredictorBloqueante):
            ocupado = Path(tmp) / "es_un_archivo"
            ocupado.write_text("x", encoding="utf-8")   # --output apunta a un archivo: no se puede crear la carpeta
            argv = ["vulnminer", "scan", str(proyecto(Path(tmp) / "tienda")), "--output", str(ocupado)]
            errores = io.StringIO()
            with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(errores):
                self.assertEqual(main(), 2)
            self.assertIn("error de ejecución", errores.getvalue())
            self.assertEqual(ocupado.read_text(encoding="utf-8"), "x")   # el intento de reporte de error no lo pisa

    def test_un_error_reemplaza_el_reporte_de_una_ejecucion_anterior(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("vulnminer.__main__.Predictor", PredictorSinHallazgos):
            raiz = proyecto(Path(tmp) / "tienda")
            salida = Path(tmp) / "reportes"
            argv = ["vulnminer", "scan", str(raiz), "--output", str(salida)]
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                with mock.patch.object(sys, "argv", argv):
                    self.assertEqual(main(), 0)
                self.assertEqual(json.loads((salida / "reporte.json").read_text("utf-8"))["resultado_general"],
                                 "exitoso")
                with mock.patch.object(sys, "argv", argv + ["--threshold", "9"]):
                    self.assertEqual(main(), 2)
            self.assertEqual(json.loads((salida / "reporte.json").read_text("utf-8"))["resultado_general"], "error")


class CamposDelReporte(unittest.TestCase):
    def reporte_de(self, *extra, predictor=PredictorBloqueante):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("vulnminer.__main__.Predictor", predictor):
            return escanear(parser().parse_args(["scan", str(proyecto(Path(tmp) / "tienda")), *extra]))

    def test_trae_commit_resultado_general_y_bloqueantes(self):
        reporte = self.reporte_de("--commit", SHA.upper())
        self.assertEqual(reporte["commit"], SHA)   # se normaliza a minúsculas
        self.assertIn(reporte["resultado_general"], {"exitoso", "vulnerabilidades"})
        self.assertIs(type(reporte["bloqueantes"]), int)

    def test_cumple_lo_que_valida_el_notificador_de_telegram(self):
        # Reglas de scripts/ci/notificar_telegram.py (F5) sobre el reporte C1.
        for predictor in (PredictorBloqueante, PredictorSinHallazgos, PredictorDudoso):
            reporte = self.reporte_de("--commit", SHA, predictor=predictor)
            self.assertRegex(reporte["commit"], r"[0-9a-fA-F]{7,64}")
            self.assertLessEqual(reporte["bloqueantes"], len(reporte["hallazgos"]))
            self.assertEqual(reporte["resultado_general"] == "vulnerabilidades", reporte["bloqueantes"] > 0)
            for h in reporte["hallazgos"]:
                for campo in ("archivo", "linea", "microservicio", "severidad"):
                    self.assertIn(campo, h)

    def test_commit_indicado_se_acepta_corto_y_se_recorta(self):
        self.assertEqual(commit_analizado("  ABC1234 ", Path(".")), "abc1234")

    def test_commit_invalido_se_rechaza(self):
        for malo in ("", "abc", "xyz1234", SHA + "0" * 40, "abc1234; rm -rf /"):
            with self.subTest(commit=malo), self.assertRaises(ValueError):
                commit_analizado(malo, Path("."))

    def test_sin_commit_usa_el_head_del_repositorio(self):
        resultado = mock.Mock(returncode=0, stdout=SHA.upper() + "\n")
        with mock.patch("vulnminer.__main__.subprocess.run", return_value=resultado) as correr:
            self.assertEqual(commit_analizado(None, Path("/x")), SHA)
        self.assertEqual(correr.call_args.args[0], ["git", "-C", str(Path("/x")), "rev-parse", "HEAD"])

    def test_sin_git_o_fuera_de_un_repositorio_no_se_inventa_el_commit(self):
        with mock.patch("vulnminer.__main__.subprocess.run", side_effect=FileNotFoundError):
            self.assertIsNone(commit_analizado(None, Path(".")))
        fuera = mock.Mock(returncode=128, stdout="")
        with mock.patch("vulnminer.__main__.subprocess.run", return_value=fuera):
            self.assertIsNone(commit_analizado(None, Path(".")))
        basura = mock.Mock(returncode=0, stdout="no es un sha")
        with mock.patch("vulnminer.__main__.subprocess.run", return_value=basura):
            self.assertIsNone(commit_analizado(None, Path(".")))


if __name__ == "__main__":
    unittest.main()
