#!/usr/bin/env python3
"""Compara modelos multilabel sin mezclar grupos entre particiones.

Usa la partición provisional ya versionada en `dataset_v0.csv`; antes de evaluar
verifica que ningún `grupo_particion` aparezca en dos conjuntos. La selección se
hace por F1 macro en validación y el conjunto de prueba se usa solo al final.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.svm import LinearSVC

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from vulnminer.predictor import puntuar  # noqa: E402  (la misma regla que usa la CLI)

CSV = RAIZ / "data" / "processed" / "dataset_v0.csv"
JSON_SALIDA = RAIZ / "docs" / "informe" / "evaluacion_modelos.json"
MD_SALIDA = RAIZ / "docs" / "informe" / "evaluacion_modelos.md"
MODELO_SALIDA = RAIZ / "models" / "vulnminer_baseline.joblib"


def etiquetas(fila: pd.Series) -> list[str]:
    salida = []
    for columna in ("owasp_2025", "api_2023"):
        valor = fila.get(columna, "")
        if pd.isna(valor):
            continue
        salida.extend(x.strip() for x in str(valor).split(";") if x.strip())
    return sorted(set(salida))


def modelo(nombre: str) -> Pipeline:
    clasificador = {
        "logistic_regression": OneVsRestClassifier(
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        "linear_svm": OneVsRestClassifier(LinearSVC(class_weight="balanced", random_state=42)),
    }[nombre]
    return Pipeline([
        ("tfidf", TfidfVectorizer(lowercase=True, strip_accents="unicode",
                                  token_pattern=r"(?u)\b\w[\w.$:/-]*\b", min_df=1)),
        ("clasificador", clasificador),
    ])


def predicciones(pipeline: Pipeline, textos: pd.Series) -> tuple:
    """Misma decisión que la CLI (umbral 0,5 sobre `puntuar`).

    Antes el SVM decidía con `decision_function >= 0` directo: una categoría sin positivos en `train` (API3) queda
    como predictor constante con margen 0 y se asignaba a TODOS los fragmentos, lo que hundía su precisión.
    """
    return (puntuar(pipeline, textos) >= 0.5).astype(int)


def medir(real, pred, binarizador: MultiLabelBinarizer) -> dict:
    por_categoria = {}
    precision = precision_score(real, pred, average=None, zero_division=0)
    recall = recall_score(real, pred, average=None, zero_division=0)
    f1 = f1_score(real, pred, average=None, zero_division=0)
    for categoria, p, r, f in zip(binarizador.classes_, precision, recall, f1):
        por_categoria[categoria] = {"precision": round(float(p), 4), "recall": round(float(r), 4),
                                    "f1": round(float(f), 4)}
    return {
        "precision_micro": round(float(precision_score(real, pred, average="micro", zero_division=0)), 4),
        "recall_micro": round(float(recall_score(real, pred, average="micro", zero_division=0)), 4),
        "f1_micro": round(float(f1_score(real, pred, average="micro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(real, pred, average="macro", zero_division=0)), 4),
        "por_categoria": por_categoria,
    }


def comprobar_grupos(datos: pd.DataFrame) -> None:
    grupos = {particion: set(datos.loc[datos["particion_v0"] == particion, "grupo_particion"])
              for particion in ("train", "val", "test")}
    for izquierda, uno in grupos.items():
        for derecha, dos in grupos.items():
            if izquierda < derecha and uno & dos:
                raise ValueError(f"filtración entre {izquierda} y {derecha}: {uno & dos}")


def evaluar(csv: Path = CSV, guardar: bool = True) -> dict:
    datos = pd.read_csv(csv)
    datos["codigo"] = datos["codigo"].fillna("")
    comprobar_grupos(datos)
    binarizador = MultiLabelBinarizer()
    etiquetas_lista = datos.apply(etiquetas, axis=1).tolist()
    binarizador.fit(etiquetas_lista)
    resultados = {"dataset": {"registros": len(datos), "particiones": datos["particion_v0"].value_counts().to_dict(),
                               "grupos": datos["grupo_particion"].nunique()},
                  "categorias": list(binarizador.classes_), "modelos": {}}
    conjuntos = {p: datos[datos["particion_v0"] == p] for p in ("train", "val", "test")}
    y_train = binarizador.transform(conjuntos["train"].apply(etiquetas, axis=1).tolist())
    resultados["dataset"]["ejemplos_train_por_categoria"] = {
        categoria: int(n) for categoria, n in zip(binarizador.classes_, y_train.sum(axis=0))}
    for nombre in ("logistic_regression", "linear_svm"):
        pipeline = modelo(nombre)
        train = conjuntos["train"]
        pipeline.fit(train["codigo"], binarizador.transform(train.apply(etiquetas, axis=1).tolist()))
        por_particion = {}
        for nombre_particion in ("val", "test"):
            conjunto = conjuntos[nombre_particion]
            reales = binarizador.transform(conjunto.apply(etiquetas, axis=1).tolist())
            predichas = predicciones(pipeline, conjunto["codigo"])
            por_particion[nombre_particion] = medir(reales, predichas, binarizador)
        resultados["modelos"][nombre] = por_particion

    mejor = max(resultados["modelos"], key=lambda n: resultados["modelos"][n]["val"]["f1_macro"])
    resultados["seleccion"] = {"modelo": mejor, "criterio": "mayor F1 macro en validación"}
    if guardar:
        combinado = pd.concat([conjuntos["train"], conjuntos["val"]])
        final = modelo(mejor)
        final.fit(combinado["codigo"], binarizador.transform(combinado.apply(etiquetas, axis=1).tolist()))
        joblib.dump({"pipeline": final, "binarizador": binarizador, "version": "0.2.0-evaluado",
                     "columnas_entrada": ["codigo"], "categorias": list(binarizador.classes_),
                     "registros_entrenamiento": len(combinado), "modelo": mejor}, MODELO_SALIDA)
        resultados["artefacto_final"] = {"ruta": MODELO_SALIDA.relative_to(RAIZ).as_posix(), "registros": len(combinado)}
    return resultados


def markdown(resultados: dict) -> str:
    lineas = ["# Evaluación comparativa de modelos", "", "Ejecución reproducible de `scripts/evaluar_modelos.py`.", "",
              f"- Registros: {resultados['dataset']['registros']}",
              f"- Particiones: {resultados['dataset']['particiones']}",
              f"- Grupos: {resultados['dataset']['grupos']}",
              f"- Selección: `{resultados['seleccion']['modelo']}` por mayor F1 macro en validación.", "",
              "| Modelo | Partición | Precision micro | Recall micro | F1 micro | F1 macro |",
              "|---|---:|---:|---:|---:|---:|"]
    for nombre, particiones in resultados["modelos"].items():
        for particion, m in particiones.items():
            lineas.append(f"| {nombre} | {particion} | {m['precision_micro']:.4f} | {m['recall_micro']:.4f} | "
                          f"{m['f1_micro']:.4f} | {m['f1_macro']:.4f} |")
    lineas += ["", "Las métricas de prueba se muestran solo después de seleccionar por validación.",
               "El artefacto final se reentrena con train + validación; test no participa en el ajuste."]
    sin_train = [c for c, n in resultados["dataset"]["ejemplos_train_por_categoria"].items() if n == 0]
    if sin_train:
        lineas += ["", f"Categorías sin ejemplos en train: {', '.join(sin_train)}. Reciben puntuación 0 "
                   "(`vulnminer.predictor.puntuar`) y su desempeño no puede estimarse con esta partición; si tienen muy "
                   "pocos ejemplos en todo el dataset, ninguna partición lo arregla y hacen falta más datos. "
                   "Una versión anterior de este informe asignaba esas categorías a todos los fragmentos con "
                   "`linear_svm`, y su precisión salía artificialmente baja."]
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-guardar", action="store_true")
    args = parser.parse_args()
    resultado = evaluar(guardar=not args.no_guardar)
    JSON_SALIDA.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    MD_SALIDA.write_text(markdown(resultado), encoding="utf-8")
    print(json.dumps(resultado["seleccion"], ensure_ascii=False))
