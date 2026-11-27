"""Carga y ejecuta el modelo serializado (el que guarda `scripts/evaluar_modelos.py`)."""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np


def puntuar(pipeline, textos) -> np.ndarray:
    """Puntuación en [0, 1] por categoría (una fila por texto). `>= umbral` es «categoría asignada».

    Con `predict_proba` es la probabilidad. Sin ella (LinearSVC) es la sigmoide del margen: una confianza
    aproximada, no una probabilidad calibrada; `>= 0,5` equivale a «margen >= 0».

    Una categoría que no tuvo **ningún** ejemplo positivo al entrenar queda en OneVsRest como predictor constante
    con margen 0, y `sigmoide(0) = 0,5` la daría como positiva en TODOS los fragmentos. Se le da su puntuación
    constante real (0). Con `predict_proba` esto ya sale bien (probabilidad 0).
    """
    if hasattr(pipeline, "predict_proba"):
        return np.asarray(pipeline.predict_proba(textos))
    margenes = np.asarray(pipeline.decision_function(textos), dtype=float)
    puntos = 1 / (1 + np.exp(-np.clip(margenes, -500, 500)))
    final = pipeline.steps[-1][1] if hasattr(pipeline, "steps") else pipeline
    for i, estimador in enumerate(getattr(final, "estimators_", [])):
        if type(estimador).__name__ == "_ConstantPredictor":
            puntos[:, i] = float(np.ravel(estimador.y_)[0])
    return puntos


class Predictor:
    """Lee el artefacto. Claves obligatorias: `pipeline`, `binarizador`, `version` (más `categorias`,
    `registros_entrenamiento` y `columnas_entrada` para documentar). Opcionales desde v0.3.0:

    * `umbrales`: umbral de cada categoría (mismo orden que `binarizador.classes_`), ajustado en validación. El
      `umbral` de la CLI (`--threshold`, 0,5 por defecto) se SUMA como desplazamiento: umbral efectivo =
      umbrales[c] + (umbral − 0,5). Con el valor por defecto se usan los ajustados; subirlo sigue dando menos hallazgos.
    * `compuerta` y `umbral_compuerta`: clasificador binario vulnerable / no vulnerable. Si su probabilidad de
      «vulnerable» es menor que `umbral_compuerta`, el fragmento no recibe categorías.

    Un artefacto sin esas claves (v0.2.0) se comporta exactamente igual que antes.
    """

    # Valores por defecto de clase: un Predictor armado sin __init__ (p. ej. en pruebas) se porta como v0.2.0.
    umbrales = None
    compuerta = None
    umbral_compuerta = 0.5

    def __init__(self, ruta: Path, umbral: float = 0.5):
        artefacto = joblib.load(ruta)
        self.pipeline = artefacto["pipeline"]
        self.binarizador = artefacto["binarizador"]
        self.version = artefacto.get("version", "desconocida")
        self.umbral = umbral
        base = np.asarray(artefacto.get("umbrales", [0.5] * len(self.binarizador.classes_)), dtype=float)
        self.umbrales = np.clip(base + (umbral - 0.5), 0.0, 1.0)
        self.compuerta = artefacto.get("compuerta")
        self.umbral_compuerta = float(artefacto.get("umbral_compuerta", 0.5))

    def probabilidad_vulnerable(self, codigo: str) -> float | None:
        """Probabilidad de «vulnerable» según la compuerta (None si el artefacto no tiene compuerta)."""
        if self.compuerta is None:
            return None
        return float(puntuar(self.compuerta, [codigo])[0][-1])

    def predecir(self, codigo: str) -> tuple[list[str], float]:
        probabilidades = puntuar(self.pipeline, [codigo])[0]
        confianza = float(max(probabilidades, default=0.0))
        compuerta = self.probabilidad_vulnerable(codigo)
        if compuerta is not None and compuerta < self.umbral_compuerta:
            return [], confianza
        etiquetas = [
            clase for clase, probabilidad, umbral in zip(
                self.binarizador.classes_, probabilidades,
                self.umbrales if self.umbrales is not None else [self.umbral] * len(probabilidades))
            if probabilidad >= umbral
        ]
        return etiquetas, confianza

    def explicar_lineas(self, lineas: list[str], etiquetas: list[str]) -> list[float]:
        """Peso de cada línea del fragmento en la predicción de `etiquetas` (mayor = pesó más para el modelo).

        Se calcula por oclusión: se vuelve a puntuar el fragmento quitando una línea a la vez y se mide cuánto baja
        la puntuación de las categorías asignadas. No reentrena ni usa reglas, y sirve para cualquier modelo del
        artefacto. Si ninguna línea baja la puntuación (p. ej. un fragmento de una sola línea), el peso es la
        puntuación de cada línea por separado.
        """
        buscadas = set(etiquetas)
        indices = [i for i, clase in enumerate(self.binarizador.classes_) if clase in buscadas]
        if not indices or not lineas:
            return [0.0] * len(lineas)
        textos = ["\n".join(lineas)] + ["\n".join(lineas[:k] + lineas[k + 1:]) for k in range(len(lineas))]
        puntos = puntuar(self.pipeline, textos)[:, indices]
        caidas = (puntos[0] - puntos[1:]).sum(axis=1)
        if len(lineas) > 1 and float(caidas.max()) > 1e-9:
            return [float(c) for c in caidas]
        return [float(c) for c in puntuar(self.pipeline, lineas)[:, indices].sum(axis=1)]
