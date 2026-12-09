"""Pruebas de `scripts/comprobar_independencia.py` y del registro `data/fiabilidad/banco_decision.json`."""
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(RAIZ / "src"))

import comprobar_independencia as ci  # noqa: E402

BANCO = RAIZ / "data" / "fiabilidad" / "banco_decision.json"


def tabla(*filas):
    return pd.DataFrame(filas, columns=["fuente", "proyecto_origen", "url_fuente", "particion"])


class Normalizar(unittest.TestCase):
    def test_distintas_formas_de_la_misma_url(self):
        for url in ("https://github.com/Expressjs/Express", "https://github.com/expressjs/express.git", "https://github.com/expressjs/express/",
                    "git@github.com:expressjs/express.git", "https://github.com/expressjs/express/tree/master/lib"):
            self.assertEqual(ci.normalizar(url), "expressjs/express", url)

    def test_lo_que_no_es_github(self):
        self.assertIsNone(ci.normalizar("https://huggingface.co/datasets/hitoshura25/crossvul"))
        self.assertIsNone(ci.normalizar("codeql"))
        self.assertIsNone(ci.normalizar(""))


class Comprobar(unittest.TestCase):
    DF = tabla(("libreria", "https://github.com/expressjs/express", "https://github.com/expressjs/express", "train"),
               ("libreria", "https://github.com/expressjs/express", "https://github.com/expressjs/express", "train"),
               ("cvefixes", "https://github.com/psf/requests", "https://github.com/psf/requests", "train"),
               ("crossvul", "crossvul:abc", "https://huggingface.co/datasets/x/crossvul", "val"),
               ("codeql", "codeql", "https://github.com/github/codeql", "test"))

    def test_encuentra_los_repositorios_del_entrenamiento(self):
        e = ci.repos_de_entrenamiento(self.DF)
        self.assertEqual(e["expressjs/express"], {"fuentes": {"libreria"}, "particiones": {"train"}, "fragmentos": 2})
        self.assertIn("github/codeql", e)
        self.assertNotIn("crossvul:abc", e)

    def test_marca_solo_los_que_estan(self):
        e = ci.repos_de_entrenamiento(self.DF)
        filas = {f["proyecto"]: f for f in ci.comprobar({"express": "https://github.com/ExpressJS/express", "flask": "https://github.com/pallets/flask"}, e)}
        self.assertTrue(filas["express"]["en_entrenamiento"])
        self.assertEqual(filas["express"]["detalle"]["fragmentos"], 2)
        self.assertFalse(filas["flask"]["en_entrenamiento"])

    def test_las_fuentes_sin_repositorio_se_avisan(self):
        self.assertEqual(ci.fuentes_sin_repositorio(self.DF), {"crossvul": 1})


@unittest.skipUnless(BANCO.exists() and ci.DATASET.exists(), "faltan banco_decision.json o dataset_v1.csv")
class RegistroDelBanco(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.banco = json.loads(BANCO.read_text(encoding="utf-8"))
        cls.proyectos = cls.banco["proyectos"]

    def test_ningun_proyecto_ni_reserva_esta_en_el_entrenamiento(self):
        entrenamiento = ci.repos_de_entrenamiento(pd.read_csv(ci.DATASET, keep_default_na=False))
        repos = {p["nombre"]: p["repositorio"] for p in self.proyectos}
        repos.update({r["repositorio"]: r["repositorio"] for r in self.banco["reservas"]})
        dentro = [f["proyecto"] for f in ci.comprobar(repos, entrenamiento) if f["en_entrenamiento"]]
        self.assertEqual(dentro, [])

    def test_composicion(self):
        cuenta = lambda clase: sum(1 for p in self.proyectos if p["clase"] == clase)
        self.assertEqual((cuenta("vulnerable"), cuenta("limpio")), (11, 13))
        self.assertEqual(len({p["nombre"] for p in self.proyectos}), len(self.proyectos))
        reservados = lambda clase: sum(1 for p in self.proyectos if p["clase"] == clase and p["grupo"] == "reservado")
        self.assertEqual((reservados("vulnerable"), reservados("limpio")), (6, 7))

    def test_java_esta_fuera_porque_la_cli_no_lo_clasifica(self):
        from vulnminer.descubrimiento import LENGUAJES_SIN_MODELO
        self.assertIn("java", LENGUAJES_SIN_MODELO)
        fuera = {p["nombre"] for p in self.banco["fuera_de_alcance"]["descargados_sin_usar"]}
        self.assertEqual(len(fuera), 6)
        self.assertFalse(fuera & {p["nombre"] for p in self.proyectos})

    def test_los_proyectos_bajo_el_minimo_estan_marcados(self):
        minimo = self.banco["conteo_de_lineas"]["umbral_minimo"]
        marcados = {x["nombre"] for x in self.banco["conteo_de_lineas"]["bajo_el_minimo"]}
        bajos = {p["nombre"] for p in self.proyectos if p["lineas_con_analyze_all"]["total"] < minimo}
        self.assertEqual(bajos, marcados)

    def test_cada_proyecto_tiene_commit_fijado(self):
        for p in self.proyectos:
            self.assertRegex(p["commit"], r"^[0-9a-f]{40}$", p["nombre"])
            self.assertTrue(p["repositorio"].startswith("https://github.com/"), p["nombre"])

    def test_el_reparto_sigue_la_regla_del_hash(self):
        """El reparto se fijó antes de descargar nada: se puede recalcular y tiene que coincidir."""
        sustituidos = {s["sustituido_por"]: s for s in self.banco.get("sustituidos", [])}
        grupos: dict = {}
        for p in self.proyectos:
            # Un reemplazo hereda el grupo del sustituido: el reparto se recalcula con el repositorio original.
            original = sustituidos[p["nombre"]]["repositorio"] if p["nombre"] in sustituidos else p["repositorio"]
            grupos.setdefault(p["clase"], []).append((original, p))
        for lista in grupos.values():
            lista.sort(key=lambda x: hashlib.sha256(f"vulnminer-banco|{x[0].lower()}".encode()).hexdigest())
            for i, (_, p) in enumerate(lista):
                self.assertEqual(p["grupo"], "reservado" if i % 2 == 0 else "desarrollo", p["nombre"])

    def test_los_reemplazos_estan_declarados_en_las_dos_puntas(self):
        nombres = {p["nombre"]: p for p in self.proyectos}
        for s in self.banco["sustituidos"]:
            nuevo = nombres[s["sustituido_por"]]
            self.assertEqual(nuevo["sustituye_a"], s["nombre"])
            self.assertEqual(nuevo["grupo"], s["grupo"])
            self.assertEqual(nuevo["clase"], s["clase"])
            self.assertLess(s["lineas"], self.banco["conteo_de_lineas"]["umbral_minimo"])
            self.assertNotIn(s["nombre"], nombres)
        self.assertEqual({p["sustituye_a"] for p in self.proyectos if "sustituye_a" in p}, {s["nombre"] for s in self.banco["sustituidos"]})

    def test_los_vistos_y_express_estan_declarados(self):
        vistos = {x["nombre"] for x in self.banco["ya_vistos"]["desarrollo"]}
        self.assertEqual(vistos, {"dvna", "nodegoat", "pygoat", "crapi", "flask", "joblib"})
        self.assertIn("express", {x["nombre"] for x in self.banco["ya_vistos"]["fuera"]})


if __name__ == "__main__":
    unittest.main()
