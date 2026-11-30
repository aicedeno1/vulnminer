# Evaluación en test y modelo final (Z4, Z6) · v0.3.0

Generado por `python scripts/evaluar_modelos.py`. Las decisiones salen de `docs/informe/ajuste_modelo.md` (validación cruzada en train y val); **test se usa una sola vez, aquí**.

- Dataset v1: 1919 filas (train 1337 · val 288 · test 294).
- Representación: palabras 1-2 + caracteres 3-5 · max car 50000.
- Modelo: `lr {"C": 10}` (OneVsRest) con compuerta `lr {"C": 10}` (umbral 0.5).
- Artefacto: `models/vulnminer_baseline.joblib`, versión 0.3.0, entrenado con train + val (1625 registros).

## 1. Comparación de algoritmos en test

Cada uno con su mejor configuración de la CV, entrenado en train, con su umbral por categoría ajustado en val y la misma compuerta.

| Configuración | Puntaje | F1 macro | F1 no vulnerable | F1 vulnerable | F1 micro | Brier |
|---|---:|---:|---:|---:|---:|---:|
| `lr {"C": 10}` | 0.587 | 0.453 | 0.721 | 0.700 | 0.565 | 0.0424 |
| `linearsvc {"C": 0.1}` | 0.578 | 0.414 | 0.741 | 0.721 | 0.543 | 0.1238 |
| `svmcal {"C": 0.1}` | 0.552 | 0.392 | 0.713 | 0.664 | 0.497 | 0.0480 |
| `rf {"n_estimators": 300, "min_samples_leaf": 1, "max_features": "log2"}` | 0.547 | 0.354 | 0.739 | 0.757 | 0.509 | 0.0486 |

## 2. Modelo final (train + val) en test

Puntaje 0.614 · F1 macro 0.484 · F1 no vulnerable 0.744 · F1 vulnerable 0.746 · F1 micro 0.614 · Brier medio 0.0400.

| Categoría | Umbral | Precisión | Recall | F1 | Soporte | VP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A01:2025 | 0.60 | 0.87 | 0.49 | 0.63 | 55 | 27 | 4 | 28 |
| A02:2025 | 0.35 | 1.00 | 0.36 | 0.53 | 11 | 4 | 0 | 7 |
| A04:2025 | 0.20 | 0.75 | 0.86 | 0.80 | 14 | 12 | 4 | 2 |
| A05:2025 | 0.35 | 0.74 | 0.72 | 0.73 | 68 | 49 | 17 | 19 |
| A07:2025 | 0.25 | 0.50 | 0.15 | 0.24 | 13 | 2 | 2 | 11 |
| API2:2023 | 0.20 | 0.33 | 0.17 | 0.22 | 12 | 2 | 4 | 10 |
| API4:2023 | 0.45 | 0.75 | 0.30 | 0.43 | 10 | 3 | 1 | 7 |
| API7:2023 | 0.45 | 0.50 | 0.10 | 0.17 | 10 | 1 | 1 | 9 |
| API8:2023 | 0.40 | 1.00 | 0.44 | 0.62 | 9 | 4 | 0 | 5 |

Detección vulnerable / no vulnerable (un fragmento es «vulnerable» si recibe alguna categoría):

| | Precisión | Recall | F1 | Soporte |
|---|---:|---:|---:|---:|
| no vulnerable | 0.63 | 0.91 | 0.74 | 120 |
| vulnerable | 0.91 | 0.63 | 0.75 | 174 |

| real \ predicho | no vulnerable | vulnerable |
|---|---:|---:|
| no vulnerable | 109 | 11 |
| vulnerable | 64 | 110 |

Por lenguaje:

| Lenguaje | F1 macro | F1 no vulnerable | F1 vulnerable |
|---|---:|---:|---:|
| python | 0.408 | 0.655 | 0.586 |
| javascript | 0.263 | 0.807 | 0.830 |
| config | 0.167 | 0.750 | 0.750 |

## 3. Referencia: artefacto anterior sobre el mismo test

`0.2.0-evaluado` (TF-IDF + LinearSVC, dataset v0). En las 8 categorías comunes: F1 macro 0.515 frente a 0.491 del nuevo; F1 no vulnerable 0.528 frente a 0.744. Es optimista para el anterior: entrenó con filas del v0 que en v1 pueden estar en test.
