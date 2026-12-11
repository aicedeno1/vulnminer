"""M1 del plan de trabajo: `--changed-files` analiza solo lo que cambió el PR y descubre los servicios de todo el proyecto."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.__main__ import escanear, main, parser
from vulnminer.cambios import leer_lista, seleccionar

PELIGROSO = "def pedido(x):\n    return peligro(x)\n"
SEGURO = "def usuario(x):\n    return seguro(x)\n"


class PredictorMarcado:
    """Marca el código que contiene «peligro» y registra qué código llegó a analizarse."""
    version = "prueba"
    vistos: list = []

    def __init__(self, ruta, umbral=0.5):
        PredictorMarcado.vistos = []

    def predecir(self, codigo):
        PredictorMarcado.vistos.append(codigo)
        return (["A05:2025"], 0.9) if "peligro" in codigo else ([], 0.1)


@contextlib.contextmanager
def en_directorio(ruta: Path):
    anterior = os.getcwd()
    os.chdir(ruta)
    try:
        yield
    finally:
        os.chdir(anterior)


def crear_repo(tmp: str) -> Path:
    """repo/servicios/{orders,users}: `orders` con código marcado como peligroso, `users` limpio."""
    repo = Path(tmp) / "repo"
    for servicio, codigo in (("orders", PELIGROSO), ("users", SEGURO)):
        carpeta = repo / "servicios" / servicio
        carpeta.mkdir(parents=True)
        (carpeta / "requirements.txt").write_text("flask\n", encoding="utf-8")
        (carpeta / "app.py").write_text(codigo, encoding="utf-8")
    (repo / "README.md").write_text("# demo\n", encoding="utf-8")
    return repo


class ModoPr(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = crear_repo(self.tmp.name)
        patcher = mock.patch("vulnminer.__main__.Predictor", PredictorMarcado)
        patcher.start()
        self.addCleanup(patcher.stop)

    def lista(self, *lineas, codificacion="utf-8", fin="\n") -> Path:
        destino = Path(self.tmp.name) / "cambios.txt"
        destino.write_bytes((fin.join(lineas) + fin).encode(codificacion))
        return destino

    def escanear(self, cambios=None, ruta="servicios", cwd=None):
        argv = ["scan", str(self.repo / ruta)] + (["--changed-files", str(cambios)] if cambios else [])
        with en_directorio(cwd or self.repo):
            return escanear(parser().parse_args(argv))

    def test_analiza_solo_el_archivo_modificado_y_lo_atribuye_a_su_servicio(self):   # «Hecho cuando» de M1
        reporte = self.escanear(self.lista("servicios/orders/app.py"))
        self.assertEqual(len(PredictorMarcado.vistos), 1)   # users/app.py no llegó al modelo
        self.assertIn("peligro", PredictorMarcado.vistos[0])
        self.assertEqual(reporte["archivos_analizados"], 1)
        self.assertTrue(reporte["hallazgos"])
        self.assertEqual({h["microservicio"] for h in reporte["hallazgos"]}, {"orders"})
        self.assertEqual({h["archivo"] for h in reporte["hallazgos"]}, {"orders/app.py"})

    def test_descubre_los_servicios_de_todo_el_proyecto_aunque_solo_analice_uno(self):
        reporte = self.escanear(self.lista("servicios/orders/app.py"))
        self.assertEqual(reporte["microservicios"], ["orders", "users"])
        self.assertEqual(reporte["microservicios_modificados"], ["orders"])
        self.assertEqual((reporte["modo"], reporte["archivos_modificados"], reporte["archivos_modificados_ignorados"]),
                         ("cambios", 1, 0))

    def test_sin_lista_analiza_todo_como_antes(self):
        reporte = self.escanear()
        self.assertEqual(len(PredictorMarcado.vistos), 2)
        self.assertEqual(reporte["archivos_analizados"], 2)
        self.assertEqual(reporte["modo"], "completo")
        for campo in ("archivos_modificados", "archivos_modificados_ignorados", "microservicios_modificados"):
            self.assertNotIn(campo, reporte)

    def test_una_lista_vacia_no_analiza_nada_y_no_es_un_error(self):
        reporte = self.escanear(self.lista())
        self.assertEqual(PredictorMarcado.vistos, [])
        self.assertEqual((reporte["archivos_analizados"], reporte["hallazgos"], reporte["bloqueantes"]), (0, [], 0))
        self.assertEqual(reporte["resultado_general"], "exitoso")
        self.assertEqual(reporte["microservicios"], ["orders", "users"])
        self.assertEqual(reporte["microservicios_modificados"], [])

    def test_las_rutas_que_no_corresponden_a_un_archivo_analizable_se_cuentan_como_ignoradas(self):
        reporte = self.escanear(self.lista(
            "servicios/orders/viejo.py",   # borrado en el PR
            "README.md",                   # fuera de la ruta escaneada y de un tipo que no se analiza
            "docs/guia.md",                # no existe
            "servicios/users/app.py",      # este sí
        ))
        self.assertEqual(reporte["archivos_analizados"], 1)
        self.assertEqual((reporte["archivos_modificados"], reporte["archivos_modificados_ignorados"]), (4, 3))
        self.assertEqual(reporte["hallazgos"], [])   # users no está marcado

    def test_un_archivo_sin_modelo_marca_el_servicio_como_modificado(self):
        reporte = self.escanear(self.lista("servicios/users/requirements.txt"))
        self.assertEqual((reporte["archivos_analizados"], reporte["archivos_sin_modelo"]), (0, 1))
        self.assertEqual(reporte["microservicios_modificados"], ["users"])

    def test_un_cambio_en_el_codigo_compartido_se_analiza_y_se_atribuye_a_common(self):   # M6
        compartido = self.repo / "servicios" / "common"
        compartido.mkdir()
        (compartido / "seguridad.py").write_text(PELIGROSO, encoding="utf-8")
        reporte = self.escanear(self.lista("servicios/common/seguridad.py"))
        self.assertEqual(reporte["archivos_analizados"], 1)
        self.assertEqual(reporte["microservicios_modificados"], ["common"])
        self.assertEqual({h["microservicio"] for h in reporte["hallazgos"]}, {"common"})

    def test_acepta_rutas_relativas_a_la_ruta_escaneada(self):
        elsewhere = Path(self.tmp.name)   # el directorio actual no es la raíz del repositorio
        reporte = self.escanear(self.lista("orders/app.py"), cwd=elsewhere)
        self.assertEqual({h["microservicio"] for h in reporte["hallazgos"]}, {"orders"})

    def test_una_ruta_con_punto_punto_no_saca_la_lectura_de_la_ruta_escaneada(self):
        fuera = self.repo / "servicios" / ".." / "fuera.py"
        fuera.write_text(PELIGROSO, encoding="utf-8")
        reporte = self.escanear(self.lista("servicios/../fuera.py", "../fuera.py", str(fuera)))
        self.assertEqual(PredictorMarcado.vistos, [])
        self.assertEqual((reporte["archivos_analizados"], reporte["archivos_modificados_ignorados"]), (0, 3))

    def test_acepta_la_lista_en_utf16_con_crlf_repetidas_y_con_lineas_vacias(self):   # PowerShell 5: `git diff > f`
        cambios = self.lista("servicios/orders/app.py", "", "servicios/orders/app.py", codificacion="utf-16", fin="\r\n")
        self.assertEqual(leer_lista(cambios), ["servicios/orders/app.py"])
        reporte = self.escanear(cambios)
        self.assertEqual((reporte["archivos_modificados"], reporte["archivos_analizados"]), (1, 1))

    def test_acepta_utf8_con_bom(self):
        cambios = self.lista("servicios/orders/app.py", codificacion="utf-8-sig")
        self.assertEqual(leer_lista(cambios), ["servicios/orders/app.py"])

    def test_seleccionar_conserva_el_orden_de_los_archivos_descubiertos(self):
        archivos = [{"ruta": self.repo / "a.py"}, {"ruta": self.repo / "b.py"}, {"ruta": self.repo / "c.py"}]
        elegidos = seleccionar(archivos, ["c.py", "a.py", "x.py"], self.repo, cwd=self.repo)
        self.assertEqual([a["ruta"].name for a in elegidos], ["a.py", "c.py"])


class ModoPrDesdeLaCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = crear_repo(self.tmp.name)
        patcher = mock.patch("vulnminer.__main__.Predictor", PredictorMarcado)
        patcher.start()
        self.addCleanup(patcher.stop)

    def correr(self, cambios, extra=()):
        argv = ["vulnminer", "scan", str(self.repo / "servicios"), "--output", str(Path(self.tmp.name) / "rep"), *extra]
        if cambios is not None:
            lista = Path(self.tmp.name) / "cambios.txt"
            lista.write_bytes(cambios)
            argv += ["--changed-files", str(lista)]
        consola, errores = io.StringIO(), io.StringIO()
        with en_directorio(self.repo), mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(consola), contextlib.redirect_stderr(errores):
            codigo = main()
        salida = Path(self.tmp.name) / "rep" / "reporte.json"
        return codigo, consola.getvalue(), errores.getvalue(), json.loads(salida.read_text("utf-8"))

    def test_un_cambio_limpio_no_bloquea_aunque_otro_archivo_del_proyecto_sea_peligroso(self):
        codigo, consola, _, reporte = self.correr(b"servicios/users/app.py\n")
        self.assertEqual((codigo, reporte["resultado_general"]), (0, "exitoso"))
        self.assertIn("Modo PR: 1 archivo(s) en la lista de cambios, 0 sin analizar", consola)

    def test_un_cambio_peligroso_bloquea(self):
        codigo, _, _, reporte = self.correr(b"servicios/orders/app.py\n")
        self.assertEqual((codigo, reporte["resultado_general"]), (1, "vulnerabilidades"))
        self.assertGreaterEqual(reporte["bloqueantes"], 1)

    def test_el_escaneo_completo_si_ve_lo_que_el_pr_no_toco(self):
        codigo, _, _, reporte = self.correr(None)
        self.assertEqual((codigo, reporte["modo"]), (1, "completo"))

    def test_una_lista_inexistente_sale_con_2(self):
        argv = ["vulnminer", "scan", str(self.repo / "servicios"), "--output", str(Path(self.tmp.name) / "rep"),
                "--changed-files", str(Path(self.tmp.name) / "no_existe.txt")]
        errores = io.StringIO()
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(errores):
            self.assertEqual(main(), 2)
        self.assertIn("error de ejecución (FileNotFoundError)", errores.getvalue())
        reporte = json.loads((Path(self.tmp.name) / "rep" / "reporte.json").read_text("utf-8"))
        self.assertEqual(reporte["resultado_general"], "error")

    def test_una_lista_en_otra_codificacion_sale_con_2(self):
        codigo, _, errores, reporte = self.correr(b"\x80\x81 servicios/orders/app.py\n")
        self.assertEqual((codigo, reporte["resultado_general"]), (2, "error"))
        self.assertIn("no está en UTF-8 ni en UTF-16", errores)


if __name__ == "__main__":
    unittest.main()
