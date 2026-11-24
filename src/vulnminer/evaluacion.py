"""Métricas multietiqueta para las fases Model y Assess.

`Y` y `pred` son matrices 0/1 de forma (n_fragmentos, n_categorías). Un fragmento sin ninguna etiqueta es «no vulnerable»:
así se ve en el dataset (los 88 no vulnerables no llevan categoría).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, hamming_loss, precision_recall_fscore_support


def clases_evaluables(Y, clases, minimo: int = 10) -> list[str]:
    """Categorías con al menos `minimo` ejemplos en TODO el dataset. Las demás no entran en el F1 macro."""
    totales = np.asarray(Y).sum(axis=0)
    return [c for c, n in zip(clases, totales) if n >= minimo]


def metricas_por_clase(Y, pred, clases) -> pd.DataFrame:
    """Precisión, recall, F1 y soporte de cada categoría. Sin ejemplos predichos, precisión = 0."""
    p, r, f, s = precision_recall_fscore_support(Y, pred, zero_division=0)
    return pd.DataFrame({"precision": p, "recall": r, "f1": f, "soporte": s.astype(int)}, index=list(clases))


def f1_macro(tabla: pd.DataFrame, clases_macro) -> float:
    """Promedio simple del F1 de las categorías indicadas (no de todas las columnas)."""
    return float(tabla.loc[list(clases_macro), "f1"].mean())


def metricas_deteccion(Y, pred) -> pd.DataFrame:
    """Vulnerable / no vulnerable, deducido de «tiene alguna categoría». Filas: no vulnerable (0) y vulnerable (1)."""
    real = np.asarray(Y).any(axis=1).astype(int)
    previsto = np.asarray(pred).any(axis=1).astype(int)
    p, r, f, s = precision_recall_fscore_support(real, previsto, labels=[0, 1], zero_division=0)
    return pd.DataFrame({"precision": p, "recall": r, "f1": f, "soporte": s.astype(int)},
                        index=["no vulnerable", "vulnerable"])


def resumen_multietiqueta(Y, pred) -> dict:
    """Métricas globales: F1 micro, pérdida de Hamming y exactitud de subconjunto (todas las etiquetas bien)."""
    Y, pred = np.asarray(Y), np.asarray(pred)
    return {
        "f1_micro": float(f1_score(Y, pred, average="micro", zero_division=0)),
        "hamming": float(hamming_loss(Y, pred)),
        "subconjunto": float((Y == pred).all(axis=1).mean()),
    }
