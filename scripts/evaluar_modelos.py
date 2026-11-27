#!/usr/bin/env python3
"""Z4 y Z6 · Evaluación final en `test` (una sola vez) y artefacto v0.3.0 para la CLI.

Parte de lo que decidió `scripts/ajustar_modelo.py` SIN mirar test (docs/informe/ajuste_modelo.json):
representación, mejor configuración de cada algoritmo, compuerta y modelo elegido.

  1. Cada algoritmo (su mejor configuración) se entrena en train, su umbral por categoría se ajusta en val y se mide
     en test: tabla comparativa.
  2. El modelo elegido y la compuerta se reentrenan con train + val, con los umbrales de val, y se miden en test.
     Ese es el artefacto que se guarda en models/vulnminer_baseline.joblib (versión 0.3.0).
  3. Referencia: el artefacto anterior (0.2.0-evaluado) sobre el mismo test. Ojo: entrenó con filas del v0 que en v1
     pueden estar en test, así que su cifra es optimista.

Escribe docs/informe/evaluacion_modelos.{json,md}. Uso:  python scripts/evaluar_modelos.py
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import brier_score_loss, precision_recall_fscore_support

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "scripts"))
from ajustar_modelo import EVALUADAS, ajustar_umbrales, cargar, medir  # noqa: E402
from vulnminer.modelos import construir_artefacto, construir_pipeline  # noqa: E402
from vulnminer.predictor import puntuar  # noqa: E402

AJUSTE = RAIZ / "docs" / "informe" / "ajuste_modelo.json"
JSON_SALIDA = RAIZ / "docs" / "informe" / "evaluacion_modelos.json"
MD_SALIDA = RAIZ / "docs" / "informe" / "evaluacion_modelos.md"
MODELO_SALIDA = RAIZ / "models" / "vulnminer_baseline.joblib"
VERSION = "0.3.0"
UMBRAL_COMPUERTA = 0.5
warnings.filterwarnings("ignore")


def config(clave: str) -> tuple[str, dict]:
    alg, hp = clave.split(" ", 1)
    return alg, json.loads(hp)


def tabla_categorias(Y, pred, clases) -> dict:
    p, r, f, s = precision_recall_fscore_support(Y, pred, zero_division=0)
    salida = {}
    for j, c in enumerate(clases):
        tp = int(((Y[:, j] == 1) & (pred[:, j] == 1)).sum())
        fp = int(((Y[:, j] == 0) & (pred[:, j] == 1)).sum())
        fn = int(((Y[:, j] == 1) & (pred[:, j] == 0)).sum())
        salida[c] = {"precision": round(float(p[j]), 4), "recall": round(float(r[j]), 4), "f1": round(float(f[j]), 4),
                     "soporte": int(s[j]), "tp": tp, "fp": fp, "fn": fn, "tn": int(len(Y) - tp - fp - fn)}
    return salida


def predecir(P, umbrales, g):
    pred = (P >= np.asarray(umbrales)).astype(int)
    if g is not None:
        pred[g < UMBRAL_COMPUERTA] = 0
    return pred


def deteccion(Y, pred) -> dict:
    real, prev = Y.any(axis=1).astype(int), pred.any(axis=1).astype(int)
    p, r, f, s = precision_recall_fscore_support(real, prev, labels=[0, 1], zero_division=0)
    return {n: {"precision": round(float(p[i]), 4), "recall": round(float(r[i]), 4), "f1": round(float(f[i]), 4),
                "soporte": int(s[i])} for i, n in enumerate(("no vulnerable", "vulnerable"))} | {
        "matriz": {"vn": int(((real == 0) & (prev == 0)).sum()), "fp": int(((real == 0) & (prev == 1)).sum()),
                   "fn": int(((real == 1) & (prev == 0)).sum()), "vp": int(((real == 1) & (prev == 1)).sum())}}


def main():
    ajuste = json.loads(AJUSTE.read_text(encoding="utf-8"))
    rep = ajuste["mejor_representacion"]
    for parte_rep in (rep["tfidf"], rep["caracteres"] or {}):  # JSON guarda las tuplas como listas
        if "ngram_range" in parte_rep:
            parte_rep["ngram_range"] = tuple(parte_rep["ngram_range"])
    df, Y, binarizador = cargar()
    clases = list(binarizador.classes_)
    parte = {p: (df.particion == p).to_numpy() for p in ("train", "val", "test")}
    textos = df.codigo.to_numpy()
    tv = parte["train"] | parte["val"]
    Yte, Xte = Y[parte["test"]], textos[parte["test"]]
    ybin = Y.any(axis=1).astype(int)
    anterior = joblib.load(MODELO_SALIDA) if MODELO_SALIDA.exists() else None  # antes de sobrescribirlo

    nombre_g = ajuste["compuerta"]["mejor"] if ajuste["compuerta"]["se_usa"] else None

    def compuerta(mascara):
        if nombre_g is None:
            return None
        alg, hp = config(nombre_g)
        return construir_pipeline(alg, rep["tfidf"], rep["caracteres"], **hp).fit(textos[mascara], ybin[mascara])

    g_train = compuerta(parte["train"])
    gva = puntuar(g_train, textos[parte["val"]])[:, -1] if g_train is not None else None
    gte = puntuar(g_train, Xte)[:, -1] if g_train is not None else None

    print("== 1. Comparación (train → umbrales en val → test) ==")
    comparacion, umbrales_por = {}, {}
    for alg, fila in ajuste["mejor_por_algoritmo"].items():
        a, hp = config(fila["configuracion"])
        if a == "rf":
            hp["n_jobs"] = 4
        modelo = construir_pipeline(a, rep["tfidf"], rep["caracteres"], **hp).fit(textos[parte["train"]], Y[parte["train"]])
        t = ajustar_umbrales(Y[parte["val"]], puntuar(modelo, textos[parte["val"]]), compuerta=gva)
        P = puntuar(modelo, Xte)
        m = medir(Yte, P, umbrales=t, compuerta=gte)
        m["brier_medio"] = round(float(np.mean([brier_score_loss(Yte[:, j], P[:, j]) for j in range(len(clases))])), 4)
        comparacion[fila["configuracion"]] = m
        umbrales_por[fila["configuracion"]] = t
        print(f"  {fila['configuracion']:60s} puntaje {m['puntaje']:.3f} · macro {m['f1_macro']:.3f} · nv {m['f1_no_vulnerable']:.3f}")

    print("== 2. Artefacto final (train + val) ==")
    elegido = ajuste["validacion"]["modelo"]
    a, hp = config(elegido)
    final = construir_pipeline(a, rep["tfidf"], rep["caracteres"], **hp).fit(textos[tv], Y[tv])
    g_final = compuerta(tv)
    umbrales = umbrales_por[elegido]
    P = puntuar(final, Xte)
    g = puntuar(g_final, Xte)[:, -1] if g_final is not None else None
    pred = predecir(P, umbrales, g)
    resultado_final = {**medir(Yte, P, umbrales=umbrales, compuerta=g), "por_categoria_detalle": tabla_categorias(Yte, pred, clases),
                       "deteccion": deteccion(Yte, pred),
                       "brier_medio": round(float(np.mean([brier_score_loss(Yte[:, j], P[:, j]) for j in range(len(clases))])), 4)}
    por_lenguaje = {}
    for leng in ("python", "javascript", "config"):
        fam = df.lenguaje[parte["test"]].replace({"typescript": "javascript", "dockerfile": "config",
                                                   "docker-compose": "config"}).to_numpy() == leng
        if fam.any():
            por_lenguaje[leng] = {k: v for k, v in medir(Yte[fam], P[fam], umbrales=umbrales,
                                                          compuerta=None if g is None else g[fam]).items() if k != "por_categoria"}
    resultado_final["por_lenguaje"] = por_lenguaje
    print(f"  final: puntaje {resultado_final['puntaje']:.3f} · macro {resultado_final['f1_macro']:.3f} · "
          f"nv {resultado_final['f1_no_vulnerable']:.3f}")

    referencia = None
    if anterior is not None:
        cl_ant = list(anterior["binarizador"].classes_)
        comunes = [c for c in clases if c in cl_ant]
        Pa = puntuar(anterior["pipeline"], Xte)
        pred_a = np.zeros_like(Yte)
        for c in comunes:
            pred_a[:, clases.index(c)] = (Pa[:, cl_ant.index(c)] >= 0.5).astype(int)
        cols = [clases.index(c) for c in comunes]
        referencia = {"version": anterior.get("version"), "categorias_comunes": comunes,
                      "f1_macro_comunes": round(float(np.mean([tabla_categorias(Yte, pred_a, clases)[c]["f1"] for c in comunes])), 4),
                      "f1_macro_comunes_final": round(float(np.mean([resultado_final["por_categoria"][c] for c in comunes])), 4),
                      "deteccion": deteccion(Yte[:, cols], pred_a[:, cols])}
        print(f"  anterior {referencia['version']}: F1 macro (categorías comunes) {referencia['f1_macro_comunes']:.3f} · "
              f"nv {referencia['deteccion']['no vulnerable']['f1']:.3f}")

    artefacto = construir_artefacto(final, binarizador, VERSION, int(tv.sum()), elegido)
    artefacto.update({"umbrales": [float(x) for x in umbrales], "compuerta": g_final, "umbral_compuerta": UMBRAL_COMPUERTA,
                      "dataset": "data/processed/dataset_v1.csv", "representacion": rep["nombre"],
                      # Para la explicación SHAP lineal de la CLI (Predictor.explicar_tokens).
                      "media_tfidf": np.asarray(final.named_steps["tfidf"].transform(textos[tv]).mean(axis=0)).ravel()})
    joblib.dump(artefacto, MODELO_SALIDA, compress=3)

    resultados = {"version": VERSION, "dataset": {"registros": len(df), "train": int(parte["train"].sum()),
                  "val": int(parte["val"].sum()), "test": int(parte["test"].sum())},
                  "categorias": clases, "representacion": rep["nombre"], "modelo": elegido, "compuerta": nombre_g,
                  "umbrales": dict(zip(clases, umbrales)), "umbral_compuerta": UMBRAL_COMPUERTA,
                  "comparacion_test": comparacion, "final_test": resultado_final, "referencia_anterior": referencia,
                  "artefacto": {"ruta": MODELO_SALIDA.relative_to(RAIZ).as_posix(), "registros_entrenamiento": int(tv.sum())}}
    JSON_SALIDA.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    MD_SALIDA.write_text(markdown(resultados), encoding="utf-8")
    print(f"\nEscrito {MODELO_SALIDA.relative_to(RAIZ)} y {MD_SALIDA.relative_to(RAIZ)}")


def markdown(r: dict) -> str:
    f = r["final_test"]
    l = ["# Evaluación en test y modelo final (Z4, Z6) · v" + r["version"], "",
         "Generado por `python scripts/evaluar_modelos.py`. Las decisiones salen de `docs/informe/ajuste_modelo.md` "
         "(validación cruzada en train y val); **test se usa una sola vez, aquí**.", "",
         f"- Dataset v1: {r['dataset']['registros']} filas (train {r['dataset']['train']} · val {r['dataset']['val']} · "
         f"test {r['dataset']['test']}).",
         f"- Representación: {r['representacion']}.",
         f"- Modelo: `{r['modelo']}` (OneVsRest) con compuerta `{r['compuerta']}` (umbral {r['umbral_compuerta']}).",
         f"- Artefacto: `{r['artefacto']['ruta']}`, versión {r['version']}, entrenado con train + val "
         f"({r['artefacto']['registros_entrenamiento']} registros).", "",
         "## 1. Comparación de algoritmos en test", "",
         "Cada uno con su mejor configuración de la CV, entrenado en train, con su umbral por categoría ajustado en val "
         "y la misma compuerta.", "",
         "| Configuración | Puntaje | F1 macro | F1 no vulnerable | F1 vulnerable | F1 micro | Brier |",
         "|---|---:|---:|---:|---:|---:|---:|"]
    for k, m in r["comparacion_test"].items():
        l.append(f"| `{k}` | {m['puntaje']:.3f} | {m['f1_macro']:.3f} | {m['f1_no_vulnerable']:.3f} | "
                 f"{m['f1_vulnerable']:.3f} | {m['f1_micro']:.3f} | {m['brier_medio']:.4f} |")
    l += ["", "## 2. Modelo final (train + val) en test", "",
          f"Puntaje {f['puntaje']:.3f} · F1 macro {f['f1_macro']:.3f} · F1 no vulnerable {f['f1_no_vulnerable']:.3f} · "
          f"F1 vulnerable {f['f1_vulnerable']:.3f} · F1 micro {f['f1_micro']:.3f} · Brier medio {f['brier_medio']:.4f}.", "",
          "| Categoría | Umbral | Precisión | Recall | F1 | Soporte | VP | FP | FN |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for c, m in f["por_categoria_detalle"].items():
        l.append(f"| {c} | {r['umbrales'][c]:.2f} | {m['precision']:.2f} | {m['recall']:.2f} | {m['f1']:.2f} | "
                 f"{m['soporte']} | {m['tp']} | {m['fp']} | {m['fn']} |")
    d = f["deteccion"]
    l += ["", "Detección vulnerable / no vulnerable (un fragmento es «vulnerable» si recibe alguna categoría):", "",
          "| | Precisión | Recall | F1 | Soporte |", "|---|---:|---:|---:|---:|"]
    for n in ("no vulnerable", "vulnerable"):
        l.append(f"| {n} | {d[n]['precision']:.2f} | {d[n]['recall']:.2f} | {d[n]['f1']:.2f} | {d[n]['soporte']} |")
    mz = d["matriz"]
    l += ["", "| real \\ predicho | no vulnerable | vulnerable |", "|---|---:|---:|",
          f"| no vulnerable | {mz['vn']} | {mz['fp']} |", f"| vulnerable | {mz['fn']} | {mz['vp']} |", "",
          "Por lenguaje:", "", "| Lenguaje | F1 macro | F1 no vulnerable | F1 vulnerable |", "|---|---:|---:|---:|"]
    for leng, m in f["por_lenguaje"].items():
        l.append(f"| {leng} | {m['f1_macro']:.3f} | {m['f1_no_vulnerable']:.3f} | {m['f1_vulnerable']:.3f} |")
    ref = r["referencia_anterior"]
    if ref:
        l += ["", "## 3. Referencia: artefacto anterior sobre el mismo test", "",
              f"`{ref['version']}` (TF-IDF + LinearSVC, dataset v0). En las {len(ref['categorias_comunes'])} categorías "
              f"comunes: F1 macro {ref['f1_macro_comunes']:.3f} frente a {ref['f1_macro_comunes_final']:.3f} del nuevo; "
              f"F1 no vulnerable {ref['deteccion']['no vulnerable']['f1']:.3f} frente a {f['f1_no_vulnerable']:.3f}. "
              "Es optimista para el anterior: entrenó con filas del v0 que en v1 pueden estar en test."]
    return "\n".join(l) + "\n"


if __name__ == "__main__":
    main()
