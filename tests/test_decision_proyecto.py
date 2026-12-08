"""Pruebas de `scripts/decision_proyecto.py` (reglas de decisión por proyecto) y de la etiqueta de hallazgos del banco."""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(RAIZ / "src"))

import banco_fiabilidad as banco  # noqa: E402
import decision_proyecto as dp  # noqa: E402


def hallazgo(confianza=0.9, bloqueante=False, etiqueta="sin_verdad"):
    return {"confianza": confianza, "bloqueante": bloqueante, "etiqueta": etiqueta}


class MetricasDeSeparacion(unittest.TestCase):
    def test_auc_es_1_si_los_separa_y_0_5_si_son_iguales(self):
        self.assertEqual(dp.auc([3, 4], [1, 2]), 1.0)
        self.assertEqual(dp.auc([1, 2], [3, 4]), 0.0)
        self.assertEqual(dp.auc([2, 2], [2, 2]), 0.5)

    def test_p_exacto_minimo_es_uno_sobre_las_formas_de_repartir_las_etiquetas(self):
        valores = [9, 8, 7, 3, 2, 1]
        etiquetas = [True, True, True, False, False, False]
        self.assertAlmostEqual(dp.p_permutacion(valores, etiquetas), 1 / 20)  # C(6,3) = 20

    def test_p_exacto_es_1_si_no_separa_nada(self):
        self.assertEqual(dp.p_permutacion([5, 5, 5, 5], [True, True, False, False]), 1.0)

    def test_p_con_muestra_usa_semilla_fija(self):
        valores = list(range(20))
        etiquetas = [True] * 10 + [False] * 10
        a = dp.p_permutacion(valores, etiquetas, maximo_exacto=10, muestras=500)
        b = dp.p_permutacion(valores, etiquetas, maximo_exacto=10, muestras=500)
        self.assertEqual(a, b)

    def test_corte_optimo_cae_entre_las_dos_clases(self):
        corte = dp.corte_optimo([1, 2, 3, 10, 11], [False, False, False, True, True])
        self.assertTrue(3 < corte < 10)

    def test_dejar_uno_fuera_acierta_si_los_separa_con_margen(self):
        nombres = ["a", "b", "c", "d", "e", "f"]
        valores = [10, 11, 12, 1, 2, 3]
        filas = dp.dejar_uno_fuera(nombres, valores, [True, True, True, False, False, False])
        self.assertEqual(len(filas), 6)
        self.assertTrue(all(f["acierta"] for f in filas))

    def test_dejar_uno_fuera_falla_en_el_proyecto_que_queda_en_medio(self):
        # `c` es vulnerable pero puntúa menos que un limpio: con el corte de los demás, se pierde.
        nombres = ["a", "b", "c", "d", "e", "f"]
        valores = [10, 11, 2.5, 3, 1, 2]
        filas = dp.dejar_uno_fuera(nombres, valores, [True, True, True, False, False, False])
        self.assertIn("c", [f["proyecto"] for f in filas if not f["acierta"]])
        self.assertLess(sum(f["acierta"] for f in filas), len(filas))

    def test_evaluar_regla_resume_todo(self):
        r = dp.evaluar_regla(["a", "b", "c", "d"], [9, 8, 2, 1], [True, True, False, False])
        self.assertEqual(r["auc"], 1.0)
        self.assertTrue(r["los_separa"])
        self.assertEqual((r["menor_vulnerable"], r["mayor_limpio"]), (8, 2))
        self.assertEqual(r["dejar_uno_fuera"]["de"], 4)


class PuntajesPorProyecto(unittest.TestCase):
    def test_puntajes_de_un_proyecto(self):
        proyecto = {"lineas": 2000, "lista": [hallazgo(0.9, True), hallazgo(0.8, True), hallazgo(0.7), hallazgo(0.6), hallazgo(0.5),
                                              hallazgo(0.4), hallazgo(0.3)]}
        p = dp.puntajes(proyecto)
        self.assertEqual(p["bloqueantes"], 2.0)
        self.assertEqual(p["bloqueantes_por_kloc"], 1.0)
        self.assertEqual(p["hallazgos_por_kloc"], 3.5)
        self.assertAlmostEqual(p["top5_confianza"], 0.9 + 0.8 + 0.7 + 0.6 + 0.5)

    def test_un_proyecto_sin_hallazgos_puntua_cero(self):
        p = dp.puntajes({"lineas": 0, "lista": []})
        self.assertEqual(set(p), set(dp.REGLAS))
        self.assertTrue(all(v == 0 for v in p.values()))

    def test_hechos_cuentan_los_verdaderos(self):
        h = dp.hechos({"lista": [hallazgo(0.9, True, "verdadero"), hallazgo(0.9, True), hallazgo(0.9, False, "verdadero")]})
        self.assertEqual(h, {"hallazgos": 3, "verdaderos": 2, "bloqueantes": 2, "bloqueantes_verdaderos": 1})

    def test_analizar_deja_fuera_lo_pedido(self):
        def proyecto(bloq):
            return {"lineas": 1000, "lista": [hallazgo(0.9, True)] * bloq}
        banco_json = {"modelos": {"m@0.5": {"proyectos": {"v1": proyecto(5), "v2": proyecto(6), "demo": proyecto(50)},
                                            "limpio": {"c1": proyecto(1), "c2": proyecto(0)}}}}
        completo = dp.analizar(banco_json, [])["modelos"]["m@0.5"]
        sin_demo = dp.analizar(banco_json, ["demo"])["modelos"]["m@0.5"]
        self.assertIn("demo", completo["proyectos"])
        self.assertNotIn("demo", sin_demo["proyectos"])
        self.assertTrue(sin_demo["reglas"]["bloqueantes"]["los_separa"])


def proyecto_de_banco(bloqueantes: int, lineas: int = 1000, con_verdad: bool = True) -> dict:
    return {"lineas": lineas, "con_verdad": con_verdad, "lista": [hallazgo(0.9, True)] * bloqueantes}


def banco_de(etiquetas: list[str], vulnerables: dict, limpios: dict) -> dict:
    return {"modelos": {e: {"modelo": e, "proyectos": {n: proyecto_de_banco(b) for n, b in vulnerables.items()},
                            "limpio": {n: proyecto_de_banco(b) for n, b in limpios.items()}} for e in etiquetas}}


class UnirBancos(unittest.TestCase):
    def test_une_proyectos_de_dos_corridas(self):
        a = banco_de(["m@0.5"], {"v1": 5}, {"c1": 1})
        b = banco_de(["m@0.5"], {"v2": 6}, {"c2": 0})
        unido = dp.unir_bancos([a, b])["modelos"]["m@0.5"]
        self.assertEqual(set(unido["proyectos"]), {"v1", "v2"})
        self.assertEqual(set(unido["limpio"]), {"c1", "c2"})

    def test_no_acepta_proyectos_repetidos_ni_modelos_distintos(self):
        with self.assertRaises(ValueError):
            dp.unir_bancos([banco_de(["m@0.5"], {"v1": 5}, {"c1": 1}), banco_de(["m@0.5"], {"v1": 6}, {"c2": 0})])
        with self.assertRaises(ValueError):
            dp.unir_bancos([banco_de(["m@0.5"], {"v1": 5}, {"c1": 1}), banco_de(["m@0.8"], {"v2": 6}, {"c2": 0})])
        with self.assertRaises(ValueError):  # el mismo nombre no puede ser vulnerable en una corrida y limpio en otra
            dp.unir_bancos([banco_de(["m@0.5"], {"x": 5}, {"c1": 1}), banco_de(["m@0.5"], {"v2": 6}, {"x": 0})])

    def test_los_vulnerables_sin_verdad_por_lineas_no_cuentan_verdaderos(self):
        banco = banco_de(["m@0.5"], {"v1": 5, "v2": 6}, {"c1": 1, "c2": 0})
        banco["modelos"]["m@0.5"]["proyectos"]["v2"]["con_verdad"] = False
        hechos = dp.analizar(banco, [])["modelos"]["m@0.5"]["hechos_vulnerables"]
        self.assertEqual(set(hechos), {"v1"})


class EleccionDeLaCombinacion(unittest.TestCase):
    """El criterio está escrito en docs/modelo/ampliacion_banco.md: balanceada al dejar uno fuera, AUC, orden de reglas, modelo, umbral."""

    def resultado(self, por_etiqueta: dict) -> dict:
        """`por_etiqueta`: etiqueta → {regla: (balanceada, auc)}; todas con los mismos 4 proyectos."""
        nombres = {"v1": True, "v2": True, "c1": False, "c2": False}
        modelos = {}
        for etiqueta, reglas in por_etiqueta.items():
            modelos[etiqueta] = {"proyectos": {n: {"vulnerable": e, "lineas": 1000, "puntajes": {r: (9.0 if e else 1.0) for r in dp.REGLAS}}
                                               for n, e in nombres.items()},
                                 "reglas": {r: {"auc": reglas.get(r, (0.5, 0.5))[1], "dejar_uno_fuera": {"balanceada": reglas.get(r, (0.5, 0.5))[0]}}
                                            for r in dp.REGLAS}}
        return {"modelos": modelos}

    def test_gana_la_mayor_exactitud_balanceada(self):
        r = self.resultado({"a@0.5": {"bloqueantes": (0.9, 0.9)}, "a@0.8": {"top5_confianza": (0.95, 0.6)}})
        e = dp.elegir_combinacion(r)
        self.assertEqual((e["combinacion"], e["regla"]), ("a@0.8", "top5_confianza"))
        self.assertTrue(e["pasa_la_puerta"])

    def test_empate_se_decide_por_auc_y_despues_por_orden(self):
        r = self.resultado({"a@0.5": {"bloqueantes": (0.9, 0.80), "hallazgos_por_kloc": (0.9, 0.95)}})
        self.assertEqual(dp.elegir_combinacion(r)["regla"], "hallazgos_por_kloc")  # mayor AUC
        r = self.resultado({"a@0.5": {"bloqueantes": (0.9, 0.9), "hallazgos_por_kloc": (0.9, 0.9), "bloqueantes_por_kloc": (0.9, 0.9)}})
        self.assertEqual(dp.elegir_combinacion(r)["regla"], "bloqueantes_por_kloc")  # primero en ORDEN_DE_REGLAS

    def test_empate_total_prefiere_el_primer_modelo_y_el_umbral_mas_bajo(self):
        iguales = {"bloqueantes_por_kloc": (0.9, 0.9)}
        r = self.resultado({"cli@0.8": iguales, "cli@0.6": iguales, "candidato@0.5": iguales})
        self.assertEqual(dp.elegir_combinacion(r)["combinacion"], "cli@0.6")
        r = self.resultado({"candidato@0.5": iguales, "cli@0.7": iguales})  # «cli» se pasó primero al banco... aquí el primero es el candidato
        self.assertEqual(dp.elegir_combinacion(r)["combinacion"], "candidato@0.5")

    def test_puerta_y_corte(self):
        e = dp.elegir_combinacion(self.resultado({"a@0.5": {"bloqueantes_por_kloc": (0.70, 0.8)}}))
        self.assertFalse(e["pasa_la_puerta"])
        self.assertEqual(e["puerta"], dp.PUERTA_DE_DESARROLLO)
        self.assertTrue(1.0 < e["corte"] < 9.0)

    def test_exactitud_balanceada(self):
        filas = [{"es_vulnerable": True, "acierta": True}, {"es_vulnerable": True, "acierta": False},
                 {"es_vulnerable": False, "acierta": True}, {"es_vulnerable": False, "acierta": True}]
        self.assertEqual(dp.exactitud_balanceada(filas), 0.75)

    def test_analizar_incluye_la_eleccion_con_seis_o_mas_proyectos(self):
        banco = banco_de(["m@0.5", "m@0.8"], {f"v{i}": 5 + i for i in range(3)}, {f"c{i}": i for i in range(3)})
        r = dp.analizar(banco, [])
        self.assertEqual(r["eleccion"]["proyectos"], 6)
        self.assertTrue(r["eleccion"]["pasa_la_puerta"])
        self.assertIsNone(dp.analizar(banco_de(["m@0.5"], {"v1": 5}, {"c1": 1}), [])["eleccion"])


class ReglaFijada(unittest.TestCase):
    """Aplicar la regla ya elegida a proyectos nuevos: sin ajustar nada."""

    ELECCION = {"combinacion": "candidato@0.8", "regla": "bloqueantes_por_kloc", "corte": 1.0}

    def banco(self, vulnerables: dict, limpios: dict, modelo="candidato.joblib", umbral=0.8) -> dict:
        def p(b): return {"lineas": 1000, "lista": [hallazgo(0.9, True)] * b}
        return {"modelos": {f"candidato@{umbral:g}": {"modelo": modelo, "umbral_cli": umbral,
                                                      "proyectos": {n: p(b) for n, b in vulnerables.items()},
                                                      "limpio": {n: p(b) for n, b in limpios.items()}}}}

    def test_wilson(self):
        bajo, alto = dp.wilson(12, 13)
        self.assertAlmostEqual(bajo, 0.667, places=2)
        self.assertAlmostEqual(alto, 0.986, places=2)
        self.assertAlmostEqual(dp.wilson(30, 30)[0], 0.886, places=2)
        self.assertEqual(dp.wilson(0, 0), (0.0, 1.0))
        self.assertEqual(dp.wilson(5, 5)[1], 1.0)

    def test_aplica_el_corte_tal_cual(self):
        banco = self.banco({"v1": 5, "v2": 1, "v3": 0}, {"c1": 0, "c2": 2})  # 5; 1,0; 0 y 0; 2,0 por 1000 líneas
        r = dp.aplicar_regla_fijada(banco, self.ELECCION, {"v1": "aplicacion", "v2": "aplicacion", "v3": "aplicacion", "c1": "biblioteca", "c2": "biblioteca"})
        dicen = {f["proyecto"]: f["dice_vulnerable"] for f in r["filas"]}
        self.assertEqual(dicen, {"v1": True, "v2": True, "v3": False, "c1": False, "c2": True})  # el corte es «mayor o igual»
        self.assertEqual(r["fallan"], ["v3", "c2"])
        self.assertEqual((r["aciertos"], r["proyectos"]), (3, 5))
        self.assertEqual(r["por_tipo"], {"aplicacion": {"aciertos": 2, "de": 3, "fallan": ["v3"]}, "biblioteca": {"aciertos": 1, "de": 2, "fallan": ["c2"]}})
        self.assertFalse(r["cumple_el_criterio"])

    def test_el_criterio_es_el_fijado(self):
        banco = self.banco({f"v{i}": 5 for i in range(6)}, {f"c{i}": 0 for i in range(7)})
        self.assertTrue(dp.aplicar_regla_fijada(banco, self.ELECCION)["cumple_el_criterio"])  # 13 de 13
        mal = self.banco({f"v{i}": 5 for i in range(6)}, {**{f"c{i}": 0 for i in range(5)}, "c5": 9, "c6": 9})  # 11 de 13
        r = dp.aplicar_regla_fijada(mal, self.ELECCION)
        self.assertEqual(r["aciertos"], 11)
        self.assertFalse(r["cumple_el_criterio"])
        self.assertTrue(dp.aplicar_regla_fijada(mal, self.ELECCION, minimo_aciertos=11)["cumple_el_criterio"])

    def test_busca_la_corrida_por_modelo_y_umbral_no_por_la_etiqueta(self):
        banco = self.banco({"v1": 5}, {"c1": 0}, modelo="candidato.joblib", umbral=0.8)
        banco["modelos"]["etiqueta_rara"] = banco["modelos"].pop("candidato@0.8")  # con un solo umbral la etiqueta no lleva «@»
        self.assertEqual(dp.aplicar_regla_fijada(banco, self.ELECCION)["proyectos"], 2)
        with self.assertRaises(ValueError):
            dp.aplicar_regla_fijada(self.banco({"v1": 5}, {"c1": 0}, umbral=0.5), self.ELECCION)

    def test_el_informe_dice_si_se_cumple(self):
        banco = self.banco({"v1": 5}, {"c1": 9})
        texto = dp.markdown_fijada(dp.aplicar_regla_fijada(banco, self.ELECCION))
        self.assertIn("No se cumple", texto)
        self.assertIn("**Aciertos: 1 de 2**", texto)


class RegistroDelBanco(unittest.TestCase):
    """`banco_fiabilidad` lee el registro: solo el grupo pedido, solo clones en su commit fijado, vulnerables solo con etiqueta."""

    REGISTRO = {"proyectos": [
        {"nombre": "v1", "clase": "vulnerable", "grupo": "desarrollo", "commit": "a" * 40},
        {"nombre": "v2", "clase": "vulnerable", "grupo": "reservado", "commit": "b" * 40},
        {"nombre": "c1", "clase": "limpio", "grupo": "desarrollo", "commit": "c" * 40},
        {"nombre": "c2", "clase": "limpio", "grupo": "desarrollo", "commit": "d" * 40}]}

    def con_registro(self):
        import json
        import tempfile
        from unittest import mock
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ruta = Path(tmp.name) / "banco.json"
        ruta.write_text(json.dumps(self.REGISTRO), encoding="utf-8")
        return ruta, mock

    def test_solo_el_grupo_pedido_y_vulnerables_con_etiqueta(self):
        ruta, mock = self.con_registro()
        pegados = {"v1": "a" * 40, "v2": "b" * 40, "c1": "c" * 40, "c2": "d" * 40}
        with mock.patch.object(banco, "commit_de", side_effect=lambda r: pegados[Path(r).name]):
            vulnerables, limpios = banco.proyectos_del_registro(ruta, Path("/clones"), "desarrollo")
        self.assertEqual(list(vulnerables), ["v1"])
        self.assertTrue(vulnerables["v1"][1]["solo_etiqueta"] and vulnerables["v1"][1]["analizar_todo"])
        self.assertEqual([p.name for p in limpios], ["c1", "c2"])

    def test_un_clon_en_otro_commit_o_ausente_se_omite_con_aviso(self):
        import contextlib
        import io
        ruta, mock = self.con_registro()
        pegados = {"v1": "z" * 40, "v2": "b" * 40, "c1": None, "c2": "d" * 40}
        error = io.StringIO()
        with mock.patch.object(banco, "commit_de", side_effect=lambda r: pegados[Path(r).name]), contextlib.redirect_stderr(error):
            vulnerables, limpios = banco.proyectos_del_registro(ruta, Path("/clones"), "desarrollo")
        self.assertEqual(vulnerables, {})
        self.assertEqual([p.name for p in limpios], ["c2"])
        self.assertIn("se omite v1", error.getvalue())
        self.assertIn("se omite c1", error.getvalue())

    def test_reservado_exige_confirmacion(self):
        import contextlib
        import io
        ruta, mock = self.con_registro()
        error = io.StringIO()
        with mock.patch("sys.argv", ["banco", "--registro", str(ruta), "--banco-dir", "x", "--grupo", "reservado"]), \
                contextlib.redirect_stderr(error), self.assertRaises(SystemExit) as salida:
            banco.main()
        self.assertEqual(salida.exception.code, 2)
        self.assertIn("--abrir-reservado", error.getvalue())

    def test_el_registro_necesita_carpeta_y_grupo(self):
        import contextlib
        import io
        ruta, mock = self.con_registro()
        with mock.patch("sys.argv", ["banco", "--registro", str(ruta)]), contextlib.redirect_stderr(io.StringIO()), \
                self.assertRaises(SystemExit):
            banco.main()


class EtiquetaDeHallazgos(unittest.TestCase):
    PROYECTO = {"vulnerabilidades": [{"id": "V1", "archivo": "a.py", "lineas": [10, 12], "categorias": ["A05"]}]}

    @staticmethod
    def hallazgo_de(id_, archivo, inicio, fin, owasp):
        return {"id": id_, "archivo": archivo, "linea_inicio": inicio, "linea_fin": fin, "categorias_owasp_2025": owasp,
                "categorias_api_2023": [], "severidad": "alta", "estado_verificacion": "potencial", "microservicio": "m",
                "confianza_modelo": 0.9, "indicadores_estaticos": []}

    def test_distingue_verdadero_otra_categoria_y_sin_verdad(self):
        hs = [self.hallazgo_de("x", "a.py", 8, 11, ["A05"]), self.hallazgo_de("y", "a.py", 11, 14, ["A02"]),
              self.hallazgo_de("z", "a.py", 50, 60, ["A05"]), self.hallazgo_de("w", "b.py", 10, 12, ["A05"])]
        self.assertEqual(banco.etiquetar_hallazgos(hs, self.PROYECTO),
                         {"x": "verdadero", "y": "otra_categoria", "z": "sin_verdad", "w": "sin_verdad"})

    def test_un_corpus_limpio_no_tiene_verdad(self):
        hs = [self.hallazgo_de("x", "a.py", 8, 11, ["A05"])]
        self.assertEqual(banco.etiquetar_hallazgos(hs, None), {"x": "limpio"})

    def test_un_vulnerable_solo_con_etiqueta_no_localiza_nada(self):
        hs = [self.hallazgo_de("x", "a.py", 8, 11, ["A05"])]
        self.assertEqual(banco.etiquetar_hallazgos(hs, {"solo_etiqueta": True}), {"x": "no_localizado"})

    def test_compactar_no_guarda_codigo_ni_rutas_absolutas(self):
        h = self.hallazgo_de("x", "a.py", 8, 11, ["A05"])
        h["fragmento"] = "secreto = 1"
        compacto = banco.compactar_hallazgos({"hallazgos": [h]}, self.PROYECTO)[0]
        self.assertNotIn("fragmento", compacto)
        self.assertEqual((compacto["archivo"], compacto["etiqueta"], compacto["bloqueante"]), ("a.py", "verdadero", True))


if __name__ == "__main__":
    unittest.main()
