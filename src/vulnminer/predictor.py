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
    * `media_tfidf`: media de las columnas TF-IDF en el entrenamiento, para la explicación SHAP lineal por tokens.

    Un artefacto sin esas claves (v0.2.0) se comporta exactamente igual que antes.
    """

    # Valores por defecto de clase: un Predictor armado sin __init__ (p. ej. en pruebas) se porta como v0.2.0.
    umbrales = None
    compuerta = None
    umbral_compuerta = 0.5
    media_tfidf = None

    def __init__(self, ruta: Path, umbral: float = 0.5):
        artefacto = joblib.load(ruta)
        # `dataset` es relativo a la raíz del repo (models/<artefacto> → raíz); solo lo usa `cwe_similares`.
        self.dataset = Path(ruta).resolve().parents[1] / artefacto["dataset"] if artefacto.get("dataset") else None
        self.pipeline = artefacto["pipeline"]
        self.binarizador = artefacto["binarizador"]
        self.version = artefacto.get("version", "desconocida")
        self.umbral = umbral
        base = np.asarray(artefacto.get("umbrales", [0.5] * len(self.binarizador.classes_)), dtype=float)
        self.umbrales = np.clip(base + (umbral - 0.5), 0.0, 1.0)
        self.compuerta = artefacto.get("compuerta")
        self.umbral_compuerta = float(artefacto.get("umbral_compuerta", 0.5))
        self.media_tfidf = artefacto.get("media_tfidf")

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

    def margen(self, codigo: str, etiquetas: list[str]) -> float:
        """Menor distancia entre la puntuación de una categoría asignada y su umbral (cuánto le sobra a la más justa)."""
        probabilidades = puntuar(self.pipeline, [codigo])[0]
        umbrales = self.umbrales if self.umbrales is not None else [self.umbral] * len(probabilidades)
        clases = list(self.binarizador.classes_)
        return float(min((probabilidades[clases.index(e)] - umbrales[clases.index(e)]
                          for e in etiquetas if e in clases), default=0.0))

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

    def cwe_similares(self, codigo: str, etiquetas: list[str], k: int = 5, maximo: int = 2) -> list[str]:
        """CWE de los `k` fragmentos vulnerables de entrenamiento (train + val) más parecidos que comparten alguna de
        las `etiquetas`, ordenados por similitud acumulada (coseno sobre el mismo TF-IDF del modelo).

        Así el CWE sale del fragmento y no de la categoría. Devuelve [] si el artefacto no dice de qué dataset salió o
        el CSV no está; la CLI usa entonces los CWE de la categoría (`hallazgos.completar`).
        """
        vectorizador = getattr(self.pipeline, "named_steps", {}).get("tfidf")
        if vectorizador is None or not getattr(self, "dataset", None) or not self.dataset.exists():
            return []
        if getattr(self, "_vecinos", None) is None:  # una vez por Predictor (~1 s)
            import pandas as pd  # import tardío: solo hace falta si hay hallazgos
            df = pd.read_csv(self.dataset, keep_default_na=False)
            df = df[df.particion.isin(["train", "val"]) & (df.vulnerable == 1) & (df.cwe != "")]
            self._vecinos = (vectorizador.transform(df.codigo.tolist()).tocsr(), df.cwe.str.split(";").tolist(),
                             [set(f"{o};{a}".split(";")) for o, a in zip(df.owasp_2025, df.api_2023)])
        matriz, cwes, categorias = self._vecinos
        sim = (matriz @ vectorizador.transform([codigo]).T).toarray().ravel()
        candidatos = [i for i in np.argsort(-sim) if categorias[i] & set(etiquetas)][:k]
        votos: dict[str, float] = {}
        for i in candidatos:
            for cwe in cwes[i]:
                votos[cwe] = votos.get(cwe, 0.0) + float(sim[i])
        return sorted(votos, key=lambda c: -votos[c])[:maximo]

    def _indices(self, etiquetas: list[str]) -> list[int]:
        return [i for i, clase in enumerate(self.binarizador.classes_) if clase in set(etiquetas)]

    def explicar_tokens(self, codigo: str, etiquetas: list[str], n: int = 5) -> list[dict]:
        """Tokens del fragmento que más empujaron hacia `etiquetas`: SHAP lineal exacto del modelo de categorías.

        Para una regresión logística, el valor SHAP de la columna i en log-odds es coef_i · (x_i − media_i) (columnas
        independientes; es lo mismo que da `shap.LinearExplainer`). Se suman las categorías asignadas y se listan solo
        columnas presentes en el fragmento con aporte positivo. `media_tfidf` (opcional en el artefacto) es la media
        de train + val; sin ella se usa 0. Si el modelo no es lineal (sin `coef_`) devuelve [].
        """
        vectorizador = getattr(self.pipeline, "named_steps", {}).get("tfidf")
        clasificador = getattr(self.pipeline, "named_steps", {}).get("clasificador")
        estimadores = [clasificador.estimators_[i] for i in self._indices(etiquetas)] if clasificador else []
        if vectorizador is None or not estimadores or not all(hasattr(e, "coef_") for e in estimadores):
            return []
        x = vectorizador.transform([codigo]).tocsr()
        presentes = x.indices
        coef = sum(np.ravel(e.coef_) for e in estimadores)
        media = getattr(self, "media_tfidf", None)
        aporte = coef[presentes] * (x.data - (media[presentes] if media is not None else 0.0))
        if getattr(self, "_nombres", None) is None:  # 70 000+ nombres: se calculan una vez por Predictor
            self._nombres = vectorizador.get_feature_names_out()
        orden = [k for k in np.argsort(-aporte) if aporte[k] > 0][:n]
        tokens = []
        for k in orden:
            # «palabras__x» / «caracteres__x» en un FeatureUnion; sin prefijo si es un solo vectorizador. La
            # representación v2 suma «reglas__x»: indicadores binarios de seguridad (reglas y estructura).
            nombre = str(self._nombres[presentes[k]])
            tipo = next((p for p in ("palabras", "caracteres", "reglas") if nombre.startswith(p + "__")), "palabras")
            token = nombre[len(tipo) + 2:] if nombre.startswith(tipo + "__") else nombre
            tokens.append({"token": token, "tipo": {"caracteres": "caracteres", "reglas": "indicador"}.get(tipo, "palabra"),
                           "peso": round(float(aporte[k]), 4)})
        return tokens

    def explicar_lime(self, codigo: str, etiquetas: list[str], n: int = 5, muestras: int = 500) -> list[dict]:
        """Lo mismo con LIME (`LimeTextExplainer`, semilla fija): perturba quitando palabras y ajusta un modelo local.

        Es lento (`muestras` predicciones por fragmento) y necesita `lime` instalado; la CLI solo lo usa con
        `--explain lime`. Los pesos son de probabilidad (no log-odds), sumados sobre las categorías asignadas.
        """
        from lime.lime_text import LimeTextExplainer  # import tardío: lime es opcional

        indices = self._indices(etiquetas)
        if not indices:
            return []
        explicador = LimeTextExplainer(class_names=list(self.binarizador.classes_), random_state=0)
        exp = explicador.explain_instance(codigo, lambda textos: puntuar(self.pipeline, textos), labels=indices,
                                          num_features=n, num_samples=muestras)
        pesos: dict[str, float] = {}
        for i in indices:
            for token, peso in exp.as_list(label=i):
                pesos[token] = pesos.get(token, 0.0) + peso
        orden = sorted((t for t in pesos if pesos[t] > 0), key=lambda t: -pesos[t])[:n]
        return [{"token": str(t), "tipo": "palabra", "peso": round(pesos[t], 4)} for t in orden]
