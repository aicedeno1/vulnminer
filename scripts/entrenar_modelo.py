#!/usr/bin/env python3
"""Entrena y serializa el baseline definitivo de vulnminer.

Entrada: data/processed/dataset_v0.csv
Salida: models/vulnminer_baseline.joblib

El modelo clasifica cada fragmento con etiquetas multilabel OWASP. La etiqueta
de vulnerabilidad se conserva como metadato de evaluación, pero no se usa como
entrada para evitar que la CLI dependa de una columna que no existe en código
real.
"""
from __future__ import annotations

import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MultiLabelBinarizer

RAIZ = Path(__file__).resolve().parents[1]
CSV = RAIZ / "data" / "processed" / "dataset_v0.csv"
SALIDA = RAIZ / "models" / "vulnminer_baseline.joblib"


def etiquetas(fila: pd.Series) -> list[str]:
    resultado = []
    for columna in ("owasp_2025", "api_2023"):
        valor = fila.get(columna, "")
        if pd.isna(valor):
            valor = ""
        valor = str(valor)
        resultado.extend(x.strip() for x in valor.split(";") if x.strip())
    return sorted(set(resultado))


def entrenar(csv: Path = CSV, salida: Path = SALIDA) -> dict:
    datos = pd.read_csv(csv)
    datos["codigo"] = datos["codigo"].fillna("")
    y_listas = datos.apply(etiquetas, axis=1).tolist()
    binarizador = MultiLabelBinarizer()
    y = binarizador.fit_transform(y_listas)
    if not len(binarizador.classes_):
        raise ValueError("El dataset no contiene etiquetas OWASP para entrenar")

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(lowercase=True, strip_accents="unicode",
                                  token_pattern=r"(?u)\b\w[\w.$:/-]*\b", min_df=1)),
        ("clasificador", OneVsRestClassifier(
            LogisticRegression(max_iter=1000, class_weight="balanced"))),
    ])
    pipeline.fit(datos["codigo"], y)
    artefacto = {
        "pipeline": pipeline,
        "binarizador": binarizador,
        "version": "0.1.0-baseline",
        "columnas_entrada": ["codigo"],
        "categorias": list(binarizador.classes_),
        "registros_entrenamiento": len(datos),
    }
    salida.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artefacto, salida)
    return {"salida": str(salida), "registros": len(datos), "categorias": list(binarizador.classes_)}


if __name__ == "__main__":
    print(entrenar())
