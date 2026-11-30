#!/usr/bin/env python3
"""Comprobaciones sobre data/processed/dataset_v1.csv: integridad, fugas entre particiones y tokens sospechosos.

Sale con código 1 si falla alguna comprobación de integridad o de fuga. La sección de tokens es INFORMATIVA: sirve
para ver si el modelo puede aprender la procedencia (estilo de librería, nombres) en vez del patrón vulnerable.
Uso:  python scripts/validar_dataset_v1.py
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "scripts"))
from construir_dataset_v1 import COLUMNAS, EVALUADAS, SIMILITUD_CASI_DUPLICADO, TOKENS  # noqa: E402
from vulnminer.fragmentos import normalizar_codigo  # noqa: E402

CSV = RAIZ / "data" / "processed" / "dataset_v1.csv"
MIN_POSITIVOS = 5  # por categoría evaluada en val y en test


def comprobar(nombre, ok, detalle=""):
    print(f"[{'OK ' if ok else 'FALLA'}] {nombre}{(' — ' + detalle) if detalle else ''}")
    return ok


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # en Windows, con la salida redirigida, la consola usa cp1252 y falla con «—» o «→»
    df = pd.read_csv(CSV, keep_default_na=False)
    cats = df.owasp_2025.str.cat(df.api_2023, sep=";").str.strip(";")
    lista = cats.str.split(";").map(lambda l: [c for c in l if c])
    print(f"{len(df)} filas, {df.shape[1]} columnas\n== integridad ==")
    ok = comprobar("columnas esperadas y en orden", list(df.columns) == COLUMNAS)
    ok &= comprobar("id único", df.id.is_unique)
    ok &= comprobar("sin duplicados exactos (hash_codigo único)", df.hash_codigo.is_unique)
    ok &= comprobar("vulnerable=1 ⇔ tiene categoría", bool(((cats != "") == (df.vulnerable == 1)).all()))
    fuera = {c for l in lista for c in l} - set(EVALUADAS)
    ok &= comprobar("solo categorías evaluadas", not fuera, str(fuera) if fuera else "")
    ok &= comprobar("código no vacío", bool((df.codigo.str.strip() != "").all()))
    ok &= comprobar("particiones train/val/test", set(df.particion) == {"train", "val", "test"})
    n_part = df.groupby("grupo_particion").particion.nunique()
    ok &= comprobar("ningún grupo (proyecto/archivo) repartido entre particiones", bool((n_part == 1).all()),
                    f"{int((n_part > 1).sum())} partidos")
    pares = df[df.par_id != ""].groupby("par_id").particion.nunique()
    ok &= comprobar("cada par vulnerable/corregido en una sola partición", bool((pares == 1).all()))
    for p in ("val", "test"):
        cortas = [f"{c}={sum(c in l for l in lista[df.particion == p])}" for c in EVALUADAS
                  if sum(c in l for l in lista[df.particion == p]) < MIN_POSITIVOS]
        ok &= comprobar(f"≥{MIN_POSITIVOS} positivos por categoría en {p}", not cortas, ", ".join(cortas))

    print("\n== fuga entre particiones (coseno TF-IDF con el texto normalizado del modelo) ==")
    X = TfidfVectorizer(preprocessor=normalizar_codigo, token_pattern=TOKENS, sublinear_tf=True).fit_transform(df.codigo)
    tr = np.where(df.particion == "train")[0]
    for p in ("val", "test"):
        idx = np.where(df.particion == p)[0]
        mejor = (X[idx] @ X[tr].T).max(axis=1).toarray().ravel()
        ok &= comprobar(f"{p}: ningún casi-duplicado (≥{SIMILITUD_CASI_DUPLICADO}) en train",
                        bool((mejor < SIMILITUD_CASI_DUPLICADO).all()),
                        f"≥0,70: {np.mean(mejor >= .70):.0%} · mediana {np.median(mejor):.2f}")

    print("\n== tokens con más peso (regresión logística sobre train, INFORMATIVO) ==")
    warnings.filterwarnings("ignore")
    vec = TfidfVectorizer(preprocessor=normalizar_codigo, token_pattern=TOKENS, sublinear_tf=True, min_df=2)
    Xt = vec.fit_transform(df.codigo[tr])
    nombres = np.array(vec.get_feature_names_out())
    y = df.vulnerable.to_numpy()[tr]
    coef = LogisticRegression(max_iter=2000, class_weight="balanced", C=1.0).fit(Xt, y).coef_[0]
    print("  → vulnerable:   ", ", ".join(nombres[np.argsort(-coef)[:20]]))
    print("  → no vulnerable:", ", ".join(nombres[np.argsort(coef)[:20]]))
    for c in EVALUADAS:
        yc = np.array([c in l for l in lista.iloc[tr]], dtype=int)
        coef = LogisticRegression(max_iter=2000, class_weight="balanced").fit(Xt, yc).coef_[0]
        print(f"  {c:10s}", ", ".join(nombres[np.argsort(-coef)[:12]]))
    print(f"\nfragmentos con nombres delatores (se borran al normalizar): {int(df.nombre_delata_etiqueta.sum())} filas "
          f"({int(df.nombre_delata_etiqueta[df.vulnerable == 1].sum())} vulnerables)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
