#!/usr/bin/env python3
"""Z3 y Z5 · Ajuste de hiperparámetros, compuerta binaria, umbrales por categoría y calibración (dataset v1).

NO usa `test`. Orden:
  1. Validación cruzada agrupada (StratifiedGroupKFold, 5 pliegues, por `grupo_particion`) SOLO sobre train:
     a) representación TF-IDF (palabras, n-gramas, min_df, max_features, sublinear_tf, n-gramas de caracteres),
        con LinearSVC y regresión logística a C = 1;
     b) algoritmos (LR, LinearSVC, SVM calibrado, Random Forest) con la mejor representación.
     c) compuerta binaria vulnerable / no vulnerable delante del multietiqueta.
  2. Con la configuración elegida, se entrena en train y se mide en val: calibración (Brier) y umbral por categoría.

Métrica de selección: media de (F1 macro de las 9 categorías evaluadas, F1 de «no vulnerable»). La segunda es la que
mide los falsos positivos que ve la CLI sobre código normal. Los algoritmos se comparan con su umbral por categoría
ajustado fuera de pliegue (`ajustar_umbrales`): con 0,5 fijo, un modelo calibrado (cuyas probabilidades siguen la
frecuencia real de cada categoría) queda en desventaja sin ser peor. Escribe docs/informe/ajuste_modelo.{json,md}.
Uso:  python scripts/ajustar_modelo.py
"""
from __future__ import annotations

import json
import platform
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from joblib import Parallel, delayed
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MultiLabelBinarizer

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from vulnminer.modelos import SEMILLA, construir_pipeline, representacion  # noqa: E402
from vulnminer.modelos import _svm_calibrado  # noqa: E402
from vulnminer.predictor import puntuar  # noqa: E402

CSV = RAIZ / "data" / "processed" / "dataset_v1.csv"
SALIDA_JSON = RAIZ / "docs" / "informe" / "ajuste_modelo.json"
SALIDA_MD = RAIZ / "docs" / "informe" / "ajuste_modelo.md"
EVALUADAS = ["A01:2025", "A02:2025", "A04:2025", "A05:2025", "A07:2025",
             "API2:2023", "API4:2023", "API7:2023", "API8:2023"]
PLIEGUES = 5
UMBRALES = np.round(np.arange(0.10, 0.91, 0.05), 2)
warnings.filterwarnings("ignore")

GRILLA_TFIDF = (
    [dict(nombre=f"palabras {ng[0]}-{ng[1]} · min_df {md} · sublinear {sl} · max {mf}",
          tfidf=dict(ngram_range=ng, min_df=md, sublinear_tf=sl, max_features=mf), caracteres=None)
     for ng in ((1, 1), (1, 2)) for md in (1, 2) for sl in (False, True) for mf in (None, 20000)]
    + [dict(nombre=f"palabras 1-{n} + caracteres 3-5 · max car {mc}",
            tfidf=dict(ngram_range=(1, n), min_df=2, sublinear_tf=True),
            caracteres=dict(max_features=mc)) for n in (1, 2) for mc in (None, 50000)]
)
GRILLA_ALGORITMOS = (
    [("lr", dict(C=c)) for c in (0.1, 1, 10, 100)]
    + [("lr", dict(C=c, class_weight=None)) for c in (1, 10)]
    + [("linearsvc", dict(C=c)) for c in (0.01, 0.1, 1, 10)]
    + [("svmcal", dict(C=c)) for c in (0.1, 1, 10)]
    + [("rf", dict(n_estimators=300, min_samples_leaf=m, max_features=f)) for m in (1, 2) for f in ("sqrt", "log2")]
)


# ------------------------------------------------------------------------------------------------- datos
def cargar():
    df = pd.read_csv(CSV, keep_default_na=False)
    listas = [[c for c in f"{o};{a}".split(";") if c] for o, a in zip(df.owasp_2025, df.api_2023)]
    binarizador = MultiLabelBinarizer(classes=sorted(EVALUADAS)).fit(listas)
    return df, binarizador.transform(listas), binarizador


def estratos(df, Y, clases):
    totales = Y.sum(axis=0)
    salida = []
    for fila, leng in zip(Y, df.lenguaje):
        idx = np.where(fila)[0]
        salida.append(clases[idx[np.argmin(totales[idx])]] if len(idx) else
                      "nv:" + ("javascript" if leng in ("javascript", "typescript") else leng))
    return np.array(salida)


# ----------------------------------------------------------------------------------------------- medir
def medir(Y, P, umbrales=0.5, compuerta=None, umbral_compuerta=0.5) -> dict:
    pred = (P >= np.asarray(umbrales)).astype(int)
    if compuerta is not None:
        pred[compuerta < umbral_compuerta] = 0
    real_nv, pred_nv = ~Y.any(axis=1), ~pred.any(axis=1)
    f1_cat = f1_score(Y, pred, average=None, zero_division=0)
    f1_nv = f1_score(real_nv, pred_nv, zero_division=0)
    macro = float(np.mean(f1_cat))
    return {"puntaje": round((macro + f1_nv) / 2, 4), "f1_macro": round(macro, 4), "f1_no_vulnerable": round(float(f1_nv), 4),
            "f1_vulnerable": round(float(f1_score(~real_nv, ~pred_nv, zero_division=0)), 4),
            "f1_micro": round(float(f1_score(Y, pred, average="micro", zero_division=0)), 4),
            "por_categoria": {c: round(float(f), 4) for c, f in zip(sorted(EVALUADAS), f1_cat)}}


def ajustar_umbrales(Y, P, compuerta=None) -> list[float]:
    """Umbral por categoría que maximiza el puntaje GLOBAL (F1 macro + F1 no vulnerable): bajar un umbral mejora su
    categoría pero puede crear falsos positivos en código no vulnerable. Ascenso por coordenadas, dos pasadas."""
    t = np.full(Y.shape[1], 0.5)
    for _ in range(2):
        for j in range(Y.shape[1]):
            def con(u, j=j):
                prueba = t.copy()
                prueba[j] = u
                return medir(Y, P, umbrales=prueba, compuerta=compuerta)["puntaje"]
            t[j] = max(UMBRALES, key=con)
    return [float(x) for x in t]


def _pliegue(modelo, textos, Y, tr, te):
    m = clone(modelo).fit(textos[tr], Y[tr])
    return te, puntuar(m, textos[te])


def fuera_de_pliegue(modelo, textos, Y, pliegues) -> np.ndarray:
    """Puntuaciones de cada fila de train predichas por el modelo que NO la vio (validación cruzada agrupada)."""
    P = np.zeros(Y.shape if Y.ndim == 2 else (len(Y), 1))
    for te, p in Parallel(n_jobs=PLIEGUES)(delayed(_pliegue)(modelo, textos, Y, tr, te) for tr, te in pliegues):
        P[te] = p if p.ndim == 2 and P.shape[1] > 1 else p[:, -1:]
    return P


def por_pliegue(Y, P, pliegues):
    return [medir(Y[te], P[te])["puntaje"] for _, te in pliegues]


# ----------------------------------------------------------------------------------------------- main
def main():
    inicio = time.time()
    df, Y, binarizador = cargar()
    clases = list(binarizador.classes_)
    tr_mask, va_mask = (df.particion == "train").to_numpy(), (df.particion == "val").to_numpy()
    textos, Ytr = df.codigo.to_numpy()[tr_mask], Y[tr_mask]
    pliegues = list(StratifiedGroupKFold(PLIEGUES, shuffle=True, random_state=SEMILLA)
                    .split(textos, estratos(df[tr_mask], Ytr, clases), groups=df.grupo_particion[tr_mask]))
    res = {"semilla": SEMILLA, "pliegues": PLIEGUES, "estrategia": "StratifiedGroupKFold por grupo_particion, solo train",
           "metrica": "media(F1 macro de 9 categorías, F1 no vulnerable) con umbral 0,5",
           "versiones": {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                         "numpy": np.__version__, "pandas": pd.__version__},
           "registros": {"train": int(tr_mask.sum()), "val": int(va_mask.sum())}}

    print("== 1a. Representación (CV agrupada en train) ==")
    filas = []
    for cfg in GRILLA_TFIDF:
        for alg in ("linearsvc", "lr"):
            P = fuera_de_pliegue(construir_pipeline(alg, cfg["tfidf"], cfg["caracteres"], C=1.0), textos, Ytr, pliegues)
            m = medir(Ytr, P)
            filas.append({"representacion": cfg["nombre"], "algoritmo": alg, **{k: m[k] for k in
                          ("puntaje", "f1_macro", "f1_no_vulnerable")}, "desvio": round(float(np.std(por_pliegue(Ytr, P, pliegues))), 4)})
            print(f"  {alg:9s} {cfg['nombre']:55s} {m['puntaje']:.3f} (macro {m['f1_macro']:.3f} · nv {m['f1_no_vulnerable']:.3f})")
    tabla = pd.DataFrame(filas)
    media = tabla.groupby("representacion").puntaje.mean().sort_values(ascending=False)
    mejor_rep = next(c for c in GRILLA_TFIDF if c["nombre"] == media.index[0])
    res["grilla_representacion"] = filas
    res["mejor_representacion"] = {"nombre": mejor_rep["nombre"], "tfidf": mejor_rep["tfidf"],
                                   "caracteres": mejor_rep["caracteres"], "puntaje_medio_lr_svm": round(float(media.iloc[0]), 4)}
    print(f"  → elegida: {mejor_rep['nombre']}")

    print("== 1b. Algoritmos (CV agrupada en train) ==")
    filas, oof = [], {}
    for alg, hp in GRILLA_ALGORITMOS:
        if alg == "rf":
            hp = {**hp, "n_jobs": 4}
        P = fuera_de_pliegue(construir_pipeline(alg, mejor_rep["tfidf"], mejor_rep["caracteres"], **hp), textos, Ytr, pliegues)
        m05 = medir(Ytr, P)
        t = ajustar_umbrales(Ytr, P)
        m = medir(Ytr, P, umbrales=t)
        clave = f"{alg} {json.dumps({k: v for k, v in hp.items() if k != 'n_jobs'})}"
        oof[clave] = (P, t)
        punt = [medir(Ytr[te], P[te], umbrales=t)["puntaje"] for _, te in pliegues]
        filas.append({"configuracion": clave, "algoritmo": alg, **{k: m[k] for k in ("puntaje", "f1_macro", "f1_no_vulnerable",
                      "f1_micro")}, "puntaje_umbral_0_5": m05["puntaje"], "desvio": round(float(np.std(punt)), 4),
                      "umbrales": t, "por_categoria": m["por_categoria"]})
        print(f"  {clave:60s} {m['puntaje']:.3f} ± {np.std(punt):.3f} (macro {m['f1_macro']:.3f} · "
              f"nv {m['f1_no_vulnerable']:.3f}) · a 0,5: {m05['puntaje']:.3f}")
    res["grilla_algoritmos"] = filas
    mejor_por_alg = {}
    for f in filas:
        if f["algoritmo"] not in mejor_por_alg or f["puntaje"] > mejor_por_alg[f["algoritmo"]]["puntaje"]:
            mejor_por_alg[f["algoritmo"]] = f
    res["mejor_por_algoritmo"] = mejor_por_alg
    mejor = max(filas, key=lambda f: f["puntaje"])
    print(f"  → mejor: {mejor['configuracion']}")

    print("== 1c. Compuerta binaria (CV agrupada en train) ==")
    ybin = Ytr.any(axis=1).astype(int)
    P_multi, t_multi = oof[mejor["configuracion"]]
    compuertas = {}
    for alg, hp in [("lr", dict(C=c)) for c in (0.1, 1, 10)] + [("svmcal", dict(C=c)) for c in (0.1, 1)]:
        g = fuera_de_pliegue(construir_pipeline(alg, mejor_rep["tfidf"], mejor_rep["caracteres"], **hp),
                             textos, ybin, pliegues)[:, 0]
        clave = f"{alg} {json.dumps(hp)}"
        m = medir(Ytr, P_multi, umbrales=ajustar_umbrales(Ytr, P_multi, compuerta=g), compuerta=g)
        compuertas[clave] = {"f1_no_vulnerable_sola": round(float(f1_score(1 - ybin, (g < 0.5).astype(int))), 4),
                             **{k: m[k] for k in ("puntaje", "f1_macro", "f1_no_vulnerable")}, "_g": g}
        print(f"  {clave:30s} compuerta sola F1 nv {compuertas[clave]['f1_no_vulnerable_sola']:.3f} · "
              f"multietiqueta + compuerta {m['puntaje']:.3f} (macro {m['f1_macro']:.3f} · nv {m['f1_no_vulnerable']:.3f})")
    mejor_g = max(compuertas, key=lambda k: compuertas[k]["puntaje"])
    sin = medir(Ytr, P_multi, umbrales=t_multi)
    usar_compuerta = compuertas[mejor_g]["puntaje"] > sin["puntaje"]
    res["compuerta"] = {"candidatas": {k: {a: b for a, b in v.items() if a != "_g"} for k, v in compuertas.items()},
                        "sin_compuerta": {k: sin[k] for k in ("puntaje", "f1_macro", "f1_no_vulnerable")},
                        "mejor": mejor_g, "se_usa": bool(usar_compuerta)}
    print(f"  → {'se usa' if usar_compuerta else 'NO se usa'} la compuerta ({mejor_g})")

    print("== 2. Validación: calibración y umbrales (train → val) ==")
    alg, hp = mejor["configuracion"].split(" ", 1)
    hp = json.loads(hp)
    final = construir_pipeline(alg, mejor_rep["tfidf"], mejor_rep["caracteres"], **hp).fit(textos, Ytr)
    Yva, textos_va = Y[va_mask], df.codigo.to_numpy()[va_mask]
    Pva = puntuar(final, textos_va)
    gva = None
    if usar_compuerta:
        galg, ghp = mejor_g.split(" ", 1)
        gmod = construir_pipeline(galg, mejor_rep["tfidf"], mejor_rep["caracteres"], **json.loads(ghp)).fit(textos, ybin)
        gva = puntuar(gmod, textos_va)[:, -1]
    # Calibración: el elegido frente a las variantes calibradas de los mejores lineales, en val.
    brier = {}
    for nombre, modelo in [("elegido", final)] + [
            (f"{a} calibrado", construir_pipeline("svmcal", mejor_rep["tfidf"], mejor_rep["caracteres"], C=json.loads(
                mejor_por_alg[a]["configuracion"].split(" ", 1)[1])["C"]).fit(textos, Ytr))
            for a in ("linearsvc",) if a in mejor_por_alg]:
        P = Pva if nombre == "elegido" else puntuar(modelo, textos_va)
        brier[nombre] = {"brier_medio": round(float(np.mean([brier_score_loss(Yva[:, j], P[:, j]) for j in range(Y.shape[1])])), 4),
                         **{k: v for k, v in medir(Yva, P).items() if k != "por_categoria"}}
        print(f"  {nombre:22s} Brier {brier[nombre]['brier_medio']:.4f} · puntaje val {brier[nombre]['puntaje']:.3f}")
    res["calibracion_val"] = brier
    g_oof = compuertas[mejor_g]["_g"] if usar_compuerta else None
    t_oof = ajustar_umbrales(Ytr, P_multi, compuerta=g_oof) if usar_compuerta else t_multi
    t_val = ajustar_umbrales(Yva, Pva, compuerta=gva)
    variantes = {"umbral 0,5": medir(Yva, Pva, compuerta=gva),
                 "umbrales de train (fuera de pliegue)": medir(Yva, Pva, umbrales=t_oof, compuerta=gva),
                 "umbrales ajustados en val (optimista)": medir(Yva, Pva, umbrales=t_val, compuerta=gva)}
    res["validacion"] = {"modelo": mejor["configuracion"], "compuerta": mejor_g if usar_compuerta else None,
                         "variantes": variantes, "umbrales_train": dict(zip(clases, t_oof)),
                         "umbrales_val": dict(zip(clases, t_val)),
                         "nota": "con umbrales ajustados en val la cifra de val es optimista; la honesta será la de test"}
    for k, m in variantes.items():
        print(f"  val {k}: puntaje {m['puntaje']:.3f} (macro {m['f1_macro']:.3f} · nv {m['f1_no_vulnerable']:.3f})")
    print(f"  umbrales train: {dict(zip(clases, t_oof))}")
    print(f"  umbrales val:   {dict(zip(clases, t_val))}")
    res["segundos"] = round(time.time() - inicio)
    SALIDA_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    SALIDA_MD.write_text(markdown(res), encoding="utf-8")
    print(f"\nEscrito {SALIDA_JSON.relative_to(RAIZ)} y {SALIDA_MD.relative_to(RAIZ)} ({res['segundos']} s)")


def markdown(r: dict) -> str:
    l = ["# Ajuste de hiperparámetros y selección (Z3, Z5) · dataset v1", "",
         "Generado por `python scripts/ajustar_modelo.py`. **No usa `test`.**", "",
         f"- Estrategia: {r['estrategia']} ({r['pliegues']} pliegues, semilla {r['semilla']}).",
         f"- Métrica de selección: {r['metrica']}.",
         f"- Registros: train {r['registros']['train']} · val {r['registros']['val']}.",
         f"- Versiones: " + ", ".join(f"{k} {v}" for k, v in r["versiones"].items()) + ".", "",
         "## 1a. Representación (CV agrupada en train, C = 1)", "",
         "| Representación | Algoritmo | Puntaje | F1 macro | F1 no vulnerable | Desvío entre pliegues |", "|---|---|---:|---:|---:|---:|"]
    for f in sorted(r["grilla_representacion"], key=lambda f: -f["puntaje"]):
        l.append(f"| {f['representacion']} | {f['algoritmo']} | {f['puntaje']:.3f} | {f['f1_macro']:.3f} | {f['f1_no_vulnerable']:.3f} | {f['desvio']:.3f} |")
    l += ["", f"**Elegida:** {r['mejor_representacion']['nombre']} (mejor media entre LinearSVC y LR).", "",
          "## 1b. Algoritmos (CV agrupada en train, representación elegida)", "",
          "Puntaje con el umbral por categoría ajustado fuera de pliegue; la última columna, con 0,5 fijo.", "",
          "| Configuración | Puntaje | ± | F1 macro | F1 no vulnerable | F1 micro | Puntaje a 0,5 |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for f in sorted(r["grilla_algoritmos"], key=lambda f: -f["puntaje"]):
        l.append(f"| `{f['configuracion']}` | {f['puntaje']:.3f} | {f['desvio']:.3f} | {f['f1_macro']:.3f} | "
                 f"{f['f1_no_vulnerable']:.3f} | {f['f1_micro']:.3f} | {f['puntaje_umbral_0_5']:.3f} |")
    cats = sorted(EVALUADAS)
    l += ["", "F1 por categoría (mejor configuración de cada algoritmo, CV en train):", "",
          "| Algoritmo | " + " | ".join(cats) + " |", "|---|" + "---:|" * len(cats)]
    for a, f in r["mejor_por_algoritmo"].items():
        l.append(f"| {a} | " + " | ".join(f"{f['por_categoria'][c]:.2f}" for c in cats) + " |")
    c = r["compuerta"]
    l += ["", "## 1c. Compuerta binaria vulnerable / no vulnerable (CV en train)", "",
          f"Sin compuerta: puntaje {c['sin_compuerta']['puntaje']:.3f} (F1 macro {c['sin_compuerta']['f1_macro']:.3f} · "
          f"F1 no vulnerable {c['sin_compuerta']['f1_no_vulnerable']:.3f}).", "",
          "| Compuerta | F1 no vulnerable (sola) | Puntaje con compuerta | F1 macro | F1 no vulnerable |", "|---|---:|---:|---:|---:|"]
    for k, v in c["candidatas"].items():
        l.append(f"| `{k}` | {v['f1_no_vulnerable_sola']:.3f} | {v['puntaje']:.3f} | {v['f1_macro']:.3f} | {v['f1_no_vulnerable']:.3f} |")
    l += ["", f"Decisión: **{'se usa' if c['se_usa'] else 'no se usa'}** la compuerta (`{c['mejor']}`).", "",
          "## 2. Validación (train → val)", "", "| Modelo | Brier medio | Puntaje | F1 macro | F1 no vulnerable |", "|---|---:|---:|---:|---:|"]
    for k, v in r["calibracion_val"].items():
        l.append(f"| {k} | {v['brier_medio']:.4f} | {v['puntaje']:.3f} | {v['f1_macro']:.3f} | {v['f1_no_vulnerable']:.3f} |")
    v = r["validacion"]
    l += ["", f"Modelo: `{v['modelo']}`" + (f" con compuerta `{v['compuerta']}`." if v["compuerta"] else ", sin compuerta."), "",
          "| Val | Puntaje | F1 macro | F1 no vulnerable | F1 vulnerable | F1 micro |", "|---|---:|---:|---:|---:|---:|"]
    for nombre, m in v["variantes"].items():
        l.append(f"| {nombre} | {m['puntaje']:.3f} | {m['f1_macro']:.3f} | {m['f1_no_vulnerable']:.3f} | "
                 f"{m['f1_vulnerable']:.3f} | {m['f1_micro']:.3f} |")
    nombres = list(v["variantes"])
    l += ["", "| Categoría | Umbral (train) | Umbral (val) | " + " | ".join(f"F1 val · {n}" for n in nombres) + " |",
          "|---|---:|---:|" + "---:|" * len(nombres)]
    for k in v["umbrales_train"]:
        l.append(f"| {k} | {v['umbrales_train'][k]:.2f} | {v['umbrales_val'][k]:.2f} | "
                 + " | ".join(f"{v['variantes'][n]['por_categoria'][k]:.2f}" for n in nombres) + " |")
    l += ["", f"*{v['nota']}*"]
    return "\n".join(l) + "\n"


if __name__ == "__main__":
    main()
