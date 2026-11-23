#!/usr/bin/env python3
"""A4 · Comprobaciones sobre data/processed/dataset_v0.csv (integridad, fugas entre particiones, humo).

Sale con código 1 si falla alguna comprobación de integridad. Las métricas de similitud y de humo son
INFORMATIVAS: el modelo de verdad lo hace Zaith (fase Model) y se evalúa en A16.
Uso:  python scripts/validar_dataset_v0.py
"""
import re
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.metrics.pairwise import cosine_similarity

RAIZ = Path(__file__).resolve().parents[1]
CSV = RAIZ / "data" / "processed" / "dataset_v0.csv"
CATEGORIAS = {"A01:2025", "A02:2025", "A04:2025", "A05:2025", "A07:2025", "API2:2023", "API3:2023", "API7:2023", "API8:2023"}
LENGUAJES = {"python", "javascript", "typescript", "dockerfile", "docker-compose"}


def comprobar(nombre, ok, detalle=""):
    print(f"[{'OK ' if ok else 'FALLA'}] {nombre}{(' — ' + detalle) if detalle else ''}")
    return ok


def main():
    df = pd.read_csv(CSV, keep_default_na=False)
    print(f"{len(df)} filas, {df.shape[1]} columnas\n== integridad ==")
    todo = True
    cats = df.owasp_2025.str.cat(df.api_2023, sep=";").str.strip(";")
    todo &= comprobar("id único", df.id.is_unique)
    todo &= comprobar("hash del código único (sin duplicados exactos)", df.hash_codigo.is_unique)
    todo &= comprobar("etiqueta vulnerable ∈ {0,1}", set(df.vulnerable) <= {0, 1})
    todo &= comprobar("vulnerable=1 ⇒ tiene categoría; vulnerable=0 ⇒ sin categoría",
                      bool(((cats != "") == (df.vulnerable == 1)).all()))
    fuera = {c for s in cats for c in s.split(";") if c} - CATEGORIAS
    todo &= comprobar("solo categorías acordadas (E1)", not fuera, str(fuera) if fuera else "")
    todo &= comprobar("lenguajes esperados", set(df.lenguaje) <= LENGUAJES, str(set(df.lenguaje) - LENGUAJES))
    todo &= comprobar("código no vacío y con ≥2 líneas", bool((df.n_lineas >= 2).all()))
    todo &= comprobar("sin restos de marcas de etiqueta en el código",
                      not df.codigo.str.contains(r"\$\s*(?:Alert|MISSING|SPURIOUS)|#\s*(?:bad|good|okay)\b|//\s*(?:BAD|GOOD|OK)\b",
                                                 flags=re.I, regex=True).any())
    n_part = df.groupby("grupo_particion").particion_v0.nunique()
    todo &= comprobar("ningún archivo repartido entre particiones", bool((n_part == 1).all()),
                      f"{int((n_part > 1).sum())} archivos partidos")
    todo &= comprobar("cada partición tiene ambas clases",
                      bool((df.groupby("particion_v0").vulnerable.nunique() == 2).all()))
    for col in ("url_fuente", "commit", "licencia", "ruta_original", "lenguaje", "tema", "cwe", "cwe_origen"):
        todo &= comprobar(f"sin vacíos en {col}", bool((df[col] != "").all()))

    print("\n== similitud entre particiones (coseno TF-IDF, INFORMATIVO) ==")
    vec = TfidfVectorizer(token_pattern=r"[A-Za-z_][A-Za-z0-9_]+", lowercase=False, sublinear_tf=True)
    X = vec.fit_transform(df.codigo)
    tr = (df.particion_v0 == "train").to_numpy()
    for p in ("val", "test"):
        idx = np.where((df.particion_v0 == p).to_numpy())[0]
        sim = cosine_similarity(X[idx], X[tr])
        mejor = sim.max(axis=1)
        vecino = np.where(tr)[0][sim.argmax(axis=1)]
        misma = (df.vulnerable.to_numpy()[idx] == df.vulnerable.to_numpy()[vecino])
        print(f"{p:5s}: {len(idx)} fragmentos | con vecino en train ≥0.90: {np.mean(mejor >= .90):.0%} | "
              f"≥0.70: {np.mean(mejor >= .70):.0%} | mediana {np.median(mejor):.2f} | el vecino tiene la misma etiqueta: {misma.mean():.0%}")

    print("\n== humo (NO es el modelo del laboratorio): TF-IDF + regresión logística, vulnerable sí/no ==")
    warnings.filterwarnings("ignore")
    y = df.vulnerable.to_numpy()
    te = (df.particion_v0 == "test").to_numpy()
    for nombre, mask_train in (("sin ponderar", None), ("class_weight=balanced", "balanced")):
        modelo = LogisticRegression(max_iter=2000, class_weight=mask_train).fit(X[tr], y[tr])
        pred = modelo.predict(X[te])
        print(f"{nombre:24s} test: precisión {precision_score(y[te], pred, zero_division=0):.2f} | "
              f"exhaustividad {recall_score(y[te], pred):.2f} | F1 {f1_score(y[te], pred):.2f} | "
              f"clase 'no vulnerable' exhaustividad {recall_score(1 - y[te], 1 - pred):.2f} (sobre {int((1 - y[te]).sum())})")
    print(f"referencia: predecir siempre «vulnerable» da exactitud {y[te].mean():.2f} en test")
    return 0 if todo else 1


if __name__ == "__main__":
    sys.exit(main())
