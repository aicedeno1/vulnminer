#!/usr/bin/env python3
"""B · ¿Ayuda la representación v2? Experimento por ablación en validación cruzada agrupada. NO usa `test`.

Compara, con el MISMO protocolo que `scripts/ajustar_modelo.py` (regresión logística, 9 categorías, umbral por categoría
ajustado fuera de pliegue, métrica = media de F1 macro y F1 de «no vulnerable»), la representación del modelo 0.3.0
con la de `src/vulnminer/representacion_v2.py` y con cada una de sus partes por separado:

  1. CV agrupada en train (5 pliegues, mismos pliegues que el ajuste del v1).
  2. Validación: se entrena en train y se mide en val con los umbrales que salieron de train.
  3. Leave-one-source-out sobre train + val: se retira una FUENTE entera (CodeQL, KICS, CVEfixes, CrossVul, casos
     controlados, librerías) y se mide en ella. Es el diagnóstico más cercano al código real, que viene de fuentes que
     el modelo no vio.

Escribe docs/modelo/representacion_v2.{json,md}. Uso:  python scripts/experimentar_representacion.py [--rapido]
"""
from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed
from sklearn.base import clone
from sklearn.model_selection import StratifiedGroupKFold

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "scripts"))
from ajustar_modelo import PLIEGUES, ajustar_umbrales, cargar, estratos, medir  # noqa: E402
from vulnminer.modelos import SEMILLA, construir_pipeline  # noqa: E402
from vulnminer.predictor import puntuar  # noqa: E402
from vulnminer.representacion_v2 import RepresentacionV2, construir_pipeline_v2  # noqa: E402

warnings.filterwarnings("ignore")
SALIDA_JSON = RAIZ / "docs" / "modelo" / "representacion_v2.json"
SALIDA_MD = RAIZ / "docs" / "modelo" / "representacion_v2.md"
FUENTES_LOSO = ("codeql", "controlado", "crossvul", "cvefixes", "kics", "libreria")  # las de ≥ 30 filas
TFIDF_V1 = dict(ngram_range=(1, 2), min_df=2, sublinear_tf=True)  # la representación del 0.3.0
CARACTERES_V1 = dict(max_features=50000)


def configuraciones(C: float = 10):
    """(nombre, descripción, constructor del pipeline, columna de grupos del vocabulario o None)."""
    def v2(**rep):
        return lambda: construir_pipeline_v2("lr", RepresentacionV2(**rep), C=C)

    return [
        ("v1_base", "Representación del 0.3.0 (palabras 1-2 + caracteres 3-5)",
         lambda: construir_pipeline("lr", TFIDF_V1, CARACTERES_V1, C=C), None),
        ("v2_credenciales", "+ docstrings y valores de credenciales fuera",
         v2(min_grupos=1, reglas=False, estructura=False), None),
        ("v2_grupos3", "+ vocabulario: palabras de ≥ 3 grupos",
         v2(min_grupos=3, reglas=False, estructura=False), "grupo_particion"),
        ("v2_proyectos2", "+ vocabulario: palabras de ≥ 2 proyectos",
         v2(min_grupos=2, reglas=False, estructura=False), "proyecto_origen"),
        ("v2_proyectos3", "+ vocabulario: palabras de ≥ 3 proyectos",
         v2(min_grupos=3, reglas=False, estructura=False), "proyecto_origen"),
        ("v2_reglas", "+ las reglas de reglas.py como columnas", v2(min_grupos=1, reglas=True, estructura=False), None),
        ("v2_estructura", "+ indicadores estructurales (entrada, sumidero, contraparte segura)",
         v2(min_grupos=1, reglas=False, estructura=True), None),
        ("v2_indicadores", "+ reglas + estructura", v2(min_grupos=1, reglas=True, estructura=True), None),
        ("v2_indicadores_x3", "+ reglas + estructura, peso 3", v2(min_grupos=1, peso_indicadores=3.0), None),
        ("v2_grupos3_indicadores", "vocabulario ≥ 3 grupos + reglas + estructura",
         v2(min_grupos=3), "grupo_particion"),
        ("v2_grupos3_indicadores_x3", "vocabulario ≥ 3 grupos + reglas + estructura, peso 3",
         v2(min_grupos=3, peso_indicadores=3.0), "grupo_particion"),
        ("v2_proyectos2_indicadores", "vocabulario ≥ 2 proyectos + reglas + estructura",
         v2(min_grupos=2), "proyecto_origen"),
        # Segunda ronda, tras ver que el vocabulario por grupos empeora y que `hgfedcba` seguía entrando como valor
        # posicional (createHmac('sha256', 'hgfedcba')): solo los LITERALES de una palabra que salen de pocos grupos.
        ("v2_literales2_indicadores_x3", "reglas + estructura (peso 3) y literales de una palabra de < 2 grupos vaciados",
         v2(min_grupos_literales=2, peso_indicadores=3.0), "grupo_particion"),
        ("v2_literales3_indicadores_x3", "reglas + estructura (peso 3) y literales de una palabra de < 3 grupos vaciados",
         v2(min_grupos_literales=3, peso_indicadores=3.0), "grupo_particion"),
    ]


def entrenar(modelo, X, Y, grupos):
    m = clone(modelo)
    rep = m.named_steps["tfidf"]
    if isinstance(rep, RepresentacionV2) and ((rep.min_grupos or 1) > 1 or (rep.min_grupos_literales or 1) > 1):
        return m.fit(X, Y, tfidf__groups=grupos)
    return m.fit(X, Y)


def _pliegue(modelo, X, Y, grupos, tr, te):
    return te, puntuar(entrenar(modelo, X[tr], Y[tr], grupos[tr]), X[te])


def fuera_de_pliegue(modelo, X, Y, grupos, pliegues, n_jobs):
    P = np.zeros(Y.shape)
    for te, p in Parallel(n_jobs=n_jobs)(delayed(_pliegue)(modelo, X, Y, grupos, tr, te) for tr, te in pliegues):
        P[te] = p
    return P


def por_fuente(Y, P, umbrales, fuentes) -> dict:
    """Detección (cualquier categoría) por fuente retirada: recall de vulnerables, falsos positivos en no vulnerables."""
    pred = (P >= np.asarray(umbrales)).astype(int)
    real_v, pred_v = Y.any(axis=1), pred.any(axis=1)
    salida = {}
    for s in sorted(set(fuentes)):
        m = fuentes == s
        v, nv = m & real_v, m & ~real_v
        etiquetas = int(Y[m].sum())
        salida[s] = {"filas": int(m.sum()), "vulnerables": int(v.sum()),
                     "recall_deteccion": round(float(pred_v[v].mean()), 3) if v.any() else None,
                     "recall_categorias": round(float(((pred[m] == 1) & (Y[m] == 1)).sum() / etiquetas), 3) if etiquetas else None,
                     "fpr_no_vulnerables": round(float(pred_v[nv].mean()), 3) if nv.any() else None}
    return salida


def evaluar(nombre, descripcion, construir, columna, datos, n_jobs) -> dict:
    df, Y, X, tr, va, pliegues = datos
    inicio = time.time()
    modelo = construir()
    grupos = df[columna].to_numpy() if columna else df.grupo_particion.to_numpy()
    Ytr = Y[tr]
    # 1. CV agrupada en train
    P = fuera_de_pliegue(modelo, X[tr], Ytr, grupos[tr], pliegues, n_jobs)
    t = ajustar_umbrales(Ytr, P)
    cv = medir(Ytr, P, umbrales=t)
    desvio = float(np.std([medir(Ytr[te], P[te], umbrales=t)["puntaje"] for _, te in pliegues]))
    # 2. train -> val con los umbrales de train
    final = entrenar(modelo, X[tr], Ytr, grupos[tr])
    Pva = puntuar(final, X[va])
    val = medir(Y[va], Pva, umbrales=t)
    # 3. leave-one-source-out sobre train + val
    tv = tr | va
    idx = np.where(tv)[0]
    fuentes = df.fuente.to_numpy()[tv]
    pliegues_loso = [(np.where(fuentes != s)[0], np.where(fuentes == s)[0]) for s in FUENTES_LOSO]
    Ptv = np.zeros((len(idx), Y.shape[1]))
    filas_cubiertas = np.zeros(len(idx), dtype=bool)
    for te, p in Parallel(n_jobs=n_jobs)(delayed(_pliegue)(modelo, X[idx], Y[idx], grupos[idx], a, b) for a, b in pliegues_loso):
        Ptv[te] = p
        filas_cubiertas[te] = True
    Ytv = Y[idx]
    t_loso = ajustar_umbrales(Ytv[filas_cubiertas], Ptv[filas_cubiertas])
    loso = medir(Ytv[filas_cubiertas], Ptv[filas_cubiertas], umbrales=t_loso)
    detalle = por_fuente(Ytv[filas_cubiertas], Ptv[filas_cubiertas], t_loso, fuentes[filas_cubiertas])
    resumen = lambda m: {k: m[k] for k in ("puntaje", "f1_macro", "f1_no_vulnerable", "f1_vulnerable")}
    return {"nombre": nombre, "descripcion": descripcion, "vocabulario_por": columna,
            "cv": {**resumen(cv), "desvio_entre_pliegues": round(desvio, 4), "por_categoria": cv["por_categoria"]},
            "val": {**resumen(val), "por_categoria": val["por_categoria"]},
            "loso": {**resumen(loso), "por_categoria": loso["por_categoria"], "por_fuente": detalle},
            "segundos": round(time.time() - inicio)}


def markdown(r: dict) -> str:
    c = r["configuraciones"]
    cats = sorted(c[0]["cv"]["por_categoria"])
    l = ["# Representación v2: ablación en validación cruzada agrupada · dataset v1", "",
         "Generado por `python scripts/experimentar_representacion.py`. **No usa `test`.**", "",
         f"- Regresión logística (C = {r['C']}, pesos balanceados), 9 categorías, umbral por categoría ajustado fuera de pliegue.",
         "- Puntaje = media de (F1 macro de las 9 categorías, F1 de «no vulnerable»), igual que `ajustar_modelo.py`.",
         f"- CV: {PLIEGUES} pliegues agrupados en train ({r['registros']['train']} filas). Val: train → val con los umbrales de train "
         f"({r['registros']['val']} filas). LOSO: se retira una fuente entera de train + val.",
         "- Los desvíos entre pliegues son del orden de 0,02–0,04: **diferencias menores son ruido.**", "",
         "## Resumen", "",
         "| Configuración | CV puntaje ± | CV macro | CV no vuln. | Val puntaje | Val macro | LOSO puntaje | LOSO macro | LOSO no vuln. |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for x in c:
        l.append(f"| `{x['nombre']}` | {x['cv']['puntaje']:.3f} ± {x['cv']['desvio_entre_pliegues']:.3f} | {x['cv']['f1_macro']:.3f} | "
                 f"{x['cv']['f1_no_vulnerable']:.3f} | {x['val']['puntaje']:.3f} | {x['val']['f1_macro']:.3f} | "
                 f"{x['loso']['puntaje']:.3f} | {x['loso']['f1_macro']:.3f} | {x['loso']['f1_no_vulnerable']:.3f} |")
    l += ["", "Qué cambia en cada una:", ""] + [f"- `{x['nombre']}`: {x['descripcion']}." for x in c]
    l += ["", "## F1 por categoría (CV agrupada en train)", "", "| Configuración | " + " | ".join(cats) + " |",
          "|---|" + "---:|" * len(cats)]
    for x in c:
        l.append(f"| `{x['nombre']}` | " + " | ".join(f"{x['cv']['por_categoria'][k]:.2f}" for k in cats) + " |")
    fuentes = list(c[0]["loso"]["por_fuente"])
    l += ["", "## Leave-one-source-out: detección en la fuente retirada",
          "", "Recall de vulnerables / falsos positivos en no vulnerables (cualquier categoría), con umbrales ajustados en LOSO.", "",
          "| Configuración | " + " | ".join(f"{s} recall · FPR" for s in fuentes) + " |", "|---|" + "---:|" * len(fuentes)]
    fmt = lambda v: "–" if v is None else f"{v:.2f}"
    for x in c:
        l.append(f"| `{x['nombre']}` | " + " | ".join(
            f"{fmt(x['loso']['por_fuente'][s]['recall_deteccion'])} · {fmt(x['loso']['por_fuente'][s]['fpr_no_vulnerables'])}"
            for s in fuentes) + " |")
    return "\n".join(l) + "\n"


def main():
    rapido = "--rapido" in sys.argv
    df, Y, binarizador = cargar()
    tr, va = (df.particion == "train").to_numpy(), (df.particion == "val").to_numpy()
    X = df.codigo.to_numpy()
    clases = list(binarizador.classes_)
    pliegues = list(StratifiedGroupKFold(PLIEGUES, shuffle=True, random_state=SEMILLA)
                    .split(X[tr], estratos(df[tr], Y[tr], clases), groups=df.grupo_particion[tr]))
    datos = (df, Y, X, tr, va, pliegues)
    C = 10
    cfgs = configuraciones(C)
    if rapido:
        cfgs = [c for c in cfgs if c[0] in ("v1_base", "v2_credenciales", "v2_indicadores")]
    for opcion in sys.argv[1:]:
        if opcion.startswith("--solo="):  # p. ej. --solo=v2_literales2_indicadores_x3,v2_literales3_indicadores_x3 (no escribe docs)
            elegidas = set(opcion.split("=", 1)[1].split(","))
            cfgs = [c for c in cfgs if c[0] in elegidas]
            rapido = True
    resultados = []
    for nombre, descripcion, construir, columna in cfgs:
        r = evaluar(nombre, descripcion, construir, columna, datos, n_jobs=6)
        resultados.append(r)
        print(f"{nombre:28s} CV {r['cv']['puntaje']:.3f} ± {r['cv']['desvio_entre_pliegues']:.3f} (macro {r['cv']['f1_macro']:.3f} "
              f"· nv {r['cv']['f1_no_vulnerable']:.3f}) | val {r['val']['puntaje']:.3f} | LOSO {r['loso']['puntaje']:.3f} "
              f"(macro {r['loso']['f1_macro']:.3f}) | {r['segundos']} s", flush=True)
    salida = {"semilla": SEMILLA, "C": C, "pliegues": PLIEGUES, "registros": {"train": int(tr.sum()), "val": int(va.sum())},
              "configuraciones": resultados}
    if not rapido:
        SALIDA_JSON.write_text(json.dumps(salida, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        SALIDA_MD.write_text(markdown(salida), encoding="utf-8")
        print(f"\nEscrito {SALIDA_JSON.relative_to(RAIZ)} y {SALIDA_MD.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
