#!/usr/bin/env python3
"""B · Construye un artefacto CANDIDATO con la representación v2 para probarlo en el banco de fiabilidad.

NO usa `test` y NO escribe en `models/` salvo que se lo pidas con --salida: nunca pisa `vulnminer_baseline.joblib`.
Misma receta que `scripts/evaluar_modelos.py` para el 0.3.0, con estas diferencias:

  * la representación es una de las de `scripts/experimentar_representacion.py` (--config);
  * los umbrales por categoría salen de la validación cruzada agrupada sobre train + val (fuera de pliegue), no de val
    sola: así no se ajustan sobre los mismos datos con los que se entrena el modelo final;
  * la compuerta binaria (vulnerable / no vulnerable) se usa solo si mejora el puntaje fuera de pliegue.

Uso:  python scripts/construir_candidato_v2.py --config v2_grupos3_indicadores --salida RUTA/candidato.joblib
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import joblib
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "scripts"))
from ajustar_modelo import PLIEGUES, ajustar_umbrales, cargar, estratos, medir  # noqa: E402
from experimentar_representacion import configuraciones, entrenar, fuera_de_pliegue  # noqa: E402
from vulnminer.modelos import SEMILLA, construir_artefacto  # noqa: E402
from vulnminer.predictor import puntuar  # noqa: E402

warnings.filterwarnings("ignore")
UMBRAL_COMPUERTA = 0.5


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="nombre de una configuración de experimentar_representacion.py")
    ap.add_argument("--salida", required=True, type=Path)
    ap.add_argument("--version", default="0.4.0-candidato")
    ap.add_argument("--C", type=float, default=10)
    a = ap.parse_args()
    cfg = {c[0]: c for c in configuraciones(a.C)}.get(a.config)
    if cfg is None:
        sys.exit(f"configuración desconocida: {a.config} (válidas: {', '.join(c[0] for c in configuraciones(a.C))})")
    nombre, descripcion, construir, columna = cfg
    df, Y, binarizador = cargar()
    clases = list(binarizador.classes_)
    tv = df.particion.isin(["train", "val"]).to_numpy()
    X, Ytv = df.codigo.to_numpy()[tv], Y[tv]
    grupos = (df[columna] if columna else df.grupo_particion).to_numpy()[tv]
    ybin = Ytv.any(axis=1).astype(int)
    pliegues = list(StratifiedGroupKFold(PLIEGUES, shuffle=True, random_state=SEMILLA)
                    .split(X, estratos(df[tv], Ytv, clases), groups=df.grupo_particion[tv]))

    print(f"[{nombre}] validación cruzada agrupada sobre train + val ({int(tv.sum())} filas)…")
    modelo = construir()
    P = fuera_de_pliegue(modelo, X, Ytv, grupos, pliegues, n_jobs=6)
    # La compuerta es un clasificador binario (vulnerable / no vulnerable) con la misma representación.
    g_oof = np.zeros(len(X))
    for tr_i, te_i in pliegues:
        g = entrenar(construir(), X[tr_i], ybin[tr_i], grupos[tr_i])
        g_oof[te_i] = puntuar(g, X[te_i])[:, -1]
    sin = ajustar_umbrales(Ytv, P)
    con = ajustar_umbrales(Ytv, P, compuerta=g_oof)
    m_sin, m_con = medir(Ytv, P, umbrales=sin), medir(Ytv, P, umbrales=con, compuerta=g_oof)
    usar_compuerta = m_con["puntaje"] > m_sin["puntaje"]
    umbrales = con if usar_compuerta else sin
    print(f"  fuera de pliegue: sin compuerta {m_sin['puntaje']:.3f} · con compuerta {m_con['puntaje']:.3f} "
          f"→ {'se usa' if usar_compuerta else 'NO se usa'} la compuerta")

    print("  entrenando el modelo final con train + val…")
    final = entrenar(modelo, X, Ytv, grupos)
    compuerta = entrenar(construir(), X, ybin, grupos) if usar_compuerta else None
    en_models = args_en_models(a.salida)
    artefacto = construir_artefacto(final, binarizador, a.version, int(tv.sum()), f"{nombre}: {descripcion}")
    artefacto.update({"umbrales": [float(u) for u in umbrales], "compuerta": compuerta, "umbral_compuerta": UMBRAL_COMPUERTA,
                      "dataset": "data/processed/dataset_v1.csv" if en_models else str(RAIZ / "data" / "processed" / "dataset_v1.csv"),
                      "representacion": descripcion,
                      "media_tfidf": np.asarray(final.named_steps["tfidf"].transform(X).mean(axis=0)).ravel()})
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artefacto, a.salida, compress=3)
    print(f"Escrito {a.salida} (versión {a.version}, umbrales {dict(zip(clases, [round(float(u), 2) for u in umbrales]))})")


def args_en_models(salida: Path) -> bool:
    """El artefacto guarda la ruta del dataset relativa a la raíz solo si va dentro de `models/` del repo."""
    return salida.resolve().parent == (RAIZ / "models").resolve()


if __name__ == "__main__":
    main()
