"""Algoritmos de la fase Model (Z1/Z2): regresión logística, SVM (calibrada y la de la CLI) y Random Forest.

Todos tienen la misma forma que el artefacto que lee la CLI (`predictor.Predictor`):

    texto del fragmento -> TF-IDF -> OneVsRest(clasificador) -> una puntuación por categoría

Así cualquiera de ellos se puede serializar (Z6, `construir_artefacto`) y la CLI lo usa sin cambios. La CLI acepta
`predict_proba` o, si el modelo no lo tiene (LinearSVC), `decision_function` pasada por una sigmoide. Esa regla es
`predictor.puntuar`, que se usa en la CLI, en `scripts/evaluar_modelos.py` y en el notebook para medir todos igual. Los hiperparámetros están en `HIPERPARAMETROS` y
`docs/modelo/model_algoritmos.md` los explica; el ajuste (Z3) parte de aquí.

Desde el dataset v1 el TF-IDF usa `fragmentos.normalizar_codigo` como `preprocessor` (borra nombres que delatan la
etiqueta y reduce espacios) y puede sumar n-gramas de caracteres (`caracteres=`). Va dentro del pipeline: la CLI aplica
lo mismo sin cambios.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.svm import SVC, LinearSVC

from .fragmentos import normalizar_codigo
from .predictor import puntuar  # noqa: F401  (se reexporta: la regla de puntuación vive en predictor.py, que es la que usa la CLI)

RAIZ = Path(__file__).resolve().parents[2]
RUTA_DATASET = RAIZ / "data" / "processed" / "dataset_v0.csv"
RUTA_DATASET_V1 = RAIZ / "data" / "processed" / "dataset_v1.csv"
SEMILLA = 0

# Mismo patrón de tokens que `scripts/entrenar_modelo.py` y `scripts/evaluar_modelos.py` (los de la CLI):
# conserva `os.system`, `verify=False`, etc.
# Con `preprocessor`, `lowercase` y `strip_accents` no se aplican (las minúsculas las hace normalizar_codigo).
TFIDF = dict(preprocessor=normalizar_codigo, token_pattern=r"(?u)\b\w[\w.$:/-]*\b", min_df=1)
CARACTERES = dict(preprocessor=normalizar_codigo, analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)


def _svm_calibrado(C=1.0, metodo="sigmoid", cv=3, **resto):
    """SVM lineal con probabilidades calibradas (Platt). Reemplaza a `SVC(probability=True)`, obsoleto en sklearn 1.9."""
    return CalibratedClassifierCV(LinearSVC(C=C, **resto), method=metodo, cv=cv)


ALGORITMOS = {"lr": LogisticRegression, "svm": SVC, "linearsvc": LinearSVC, "rf": RandomForestClassifier,
              "svmcal": _svm_calibrado}

HIPERPARAMETROS: dict[str, dict] = {
    "lr": dict(C=1.0, class_weight="balanced", max_iter=1000),
    # probability=True: SVC calibra las probabilidades con Platt (más lento, pero el umbral 0,5 tiene sentido).
    "svm": dict(kernel="linear", C=1.0, class_weight="balanced", probability=True, random_state=SEMILLA),
    # El SVM que usa la CLI hoy (`scripts/evaluar_modelos.py`, semilla 42): sin calibrar; se decide con margen >= 0.
    "linearsvc": dict(C=1.0, class_weight="balanced", random_state=42),
    "svmcal": dict(C=1.0, class_weight="balanced", random_state=SEMILLA),
    "rf": dict(n_estimators=300, max_depth=None, min_samples_leaf=1, max_features="sqrt",
               class_weight="balanced", random_state=SEMILLA, n_jobs=-1),
}
NOMBRES = {"lr": "Regresión logística", "svm": "SVM lineal (SVC + Platt)", "linearsvc": "LinearSVC",
           "svmcal": "SVM lineal calibrado (LinearSVC + Platt)", "rf": "Random Forest"}


def representacion(tfidf: dict | None = None, caracteres: dict | None = None):
    """TF-IDF de «palabras» de código y, si `caracteres` no es None, unido a n-gramas de caracteres."""
    palabras = TfidfVectorizer(**{**TFIDF, **(tfidf or {})})
    if caracteres is None:
        return palabras
    return FeatureUnion([("palabras", palabras), ("caracteres", TfidfVectorizer(**{**CARACTERES, **caracteres}))])


def construir_pipeline(algoritmo: str, tfidf: dict | None = None, caracteres: dict | None = None,
                       **hiperparametros) -> Pipeline:
    """Pipeline sin entrenar. `hiperparametros` reemplaza valores de `HIPERPARAMETROS[algoritmo]`."""
    if algoritmo not in HIPERPARAMETROS:
        raise ValueError(f"Algoritmo desconocido: {algoritmo!r} (válidos: {', '.join(HIPERPARAMETROS)})")
    base = ALGORITMOS[algoritmo](**{**HIPERPARAMETROS[algoritmo], **hiperparametros})
    return Pipeline([
        ("tfidf", representacion(tfidf, caracteres)),
        # OneVsRest en todos: la salida siempre es una matriz (n, n_categorías). Un RandomForest multietiqueta
        # "nativo" devolvería una lista de matrices, que la CLI no sabe leer. El paso se llama `clasificador`
        # igual que en el artefacto de la CLI.
        ("clasificador", OneVsRestClassifier(base)),
    ])


def construir_artefacto(pipeline: Pipeline, binarizador: MultiLabelBinarizer, version: str,
                        registros_entrenamiento: int, modelo: str) -> dict:
    """Diccionario que se guarda con joblib y lee la CLI. Claves mínimas según `docs/GUIA_INICIO_Y_PENDIENTES_TECNICOS.md`."""
    return {
        "pipeline": pipeline,
        "binarizador": binarizador,
        "version": version,
        "columnas_entrada": ["codigo"],
        "categorias": list(binarizador.classes_),
        "registros_entrenamiento": int(registros_entrenamiento),
        "modelo": modelo,
    }


def cargar_dataset(ruta: Path | None = None) -> tuple[pd.DataFrame, np.ndarray, MultiLabelBinarizer]:
    """Lee el CSV y arma la matriz multietiqueta. Un fragmento no vulnerable queda con todo en 0."""
    datos = pd.read_csv(ruta or RUTA_DATASET, keep_default_na=False)
    listas = [
        sorted({e for e in f"{o};{a}".split(";") if e})
        for o, a in zip(datos["owasp_2025"], datos["api_2023"])
    ]
    binarizador = MultiLabelBinarizer()
    Y = binarizador.fit_transform(listas)
    return datos, Y, binarizador
