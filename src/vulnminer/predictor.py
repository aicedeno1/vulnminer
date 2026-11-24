"""Carga y ejecuta el modelo baseline serializado."""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np


class Predictor:
    def __init__(self, ruta: Path, umbral: float = 0.5):
        artefacto = joblib.load(ruta)
        self.pipeline = artefacto["pipeline"]
        self.binarizador = artefacto["binarizador"]
        self.version = artefacto.get("version", "desconocida")
        self.umbral = umbral

    def predecir(self, codigo: str) -> tuple[list[str], float]:
        if hasattr(self.pipeline, "predict_proba"):
            probabilidades = self.pipeline.predict_proba([codigo])[0]
        else:
            # LinearSVC no expone probabilidades; se transforma su margen a una
            # escala [0, 1] solo para reportar una confianza aproximada.
            margen = self.pipeline.decision_function([codigo])[0]
            probabilidades = 1 / (1 + np.exp(-np.asarray(margen)))
        etiquetas = [
            clase for clase, probabilidad in zip(self.binarizador.classes_, probabilidades)
            if probabilidad >= self.umbral
        ]
        return etiquetas, float(max(probabilidades, default=0.0))
