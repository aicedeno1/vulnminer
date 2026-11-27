# Ajuste de hiperparámetros y selección (Z3, Z5) · dataset v1

Generado por `python scripts/ajustar_modelo.py`. **No usa `test`.**

- Estrategia: StratifiedGroupKFold por grupo_particion, solo train (5 pliegues, semilla 0).
- Métrica de selección: media(F1 macro de 9 categorías, F1 no vulnerable) con umbral 0,5.
- Registros: train 1337 · val 288.
- Versiones: python 3.14.7, scikit-learn 1.8.0, numpy 2.3.3, pandas 2.3.3.

## 1a. Representación (CV agrupada en train, C = 1)

| Representación | Algoritmo | Puntaje | F1 macro | F1 no vulnerable | Desvío entre pliegues |
|---|---|---:|---:|---:|---:|
| palabras 1-2 + caracteres 3-5 · max car 50000 | linearsvc | 0.524 | 0.408 | 0.639 | 0.051 |
| palabras 1-2 + caracteres 3-5 · max car None | linearsvc | 0.522 | 0.405 | 0.639 | 0.058 |
| palabras 1-2 + caracteres 3-5 · max car 50000 | lr | 0.520 | 0.406 | 0.634 | 0.051 |
| palabras 1-1 + caracteres 3-5 · max car None | linearsvc | 0.519 | 0.409 | 0.630 | 0.052 |
| palabras 1-1 + caracteres 3-5 · max car 50000 | linearsvc | 0.519 | 0.411 | 0.628 | 0.047 |
| palabras 1-2 + caracteres 3-5 · max car None | lr | 0.519 | 0.405 | 0.633 | 0.050 |
| palabras 1-1 + caracteres 3-5 · max car 50000 | lr | 0.519 | 0.423 | 0.615 | 0.048 |
| palabras 1-1 + caracteres 3-5 · max car None | lr | 0.514 | 0.418 | 0.611 | 0.046 |
| palabras 1-2 · min_df 2 · sublinear True · max None | linearsvc | 0.507 | 0.386 | 0.628 | 0.056 |
| palabras 1-2 · min_df 2 · sublinear True · max 20000 | linearsvc | 0.507 | 0.386 | 0.628 | 0.056 |
| palabras 1-2 · min_df 1 · sublinear True · max 20000 | linearsvc | 0.502 | 0.375 | 0.629 | 0.061 |
| palabras 1-1 · min_df 1 · sublinear True · max None | linearsvc | 0.498 | 0.384 | 0.612 | 0.045 |
| palabras 1-1 · min_df 1 · sublinear True · max 20000 | linearsvc | 0.498 | 0.384 | 0.612 | 0.045 |
| palabras 1-1 · min_df 1 · sublinear True · max None | lr | 0.496 | 0.409 | 0.584 | 0.052 |
| palabras 1-1 · min_df 1 · sublinear True · max 20000 | lr | 0.496 | 0.409 | 0.584 | 0.052 |
| palabras 1-2 · min_df 2 · sublinear False · max None | linearsvc | 0.495 | 0.370 | 0.620 | 0.057 |
| palabras 1-2 · min_df 2 · sublinear False · max 20000 | linearsvc | 0.495 | 0.370 | 0.620 | 0.057 |
| palabras 1-2 · min_df 1 · sublinear True · max None | linearsvc | 0.494 | 0.366 | 0.623 | 0.060 |
| palabras 1-1 · min_df 1 · sublinear False · max None | linearsvc | 0.493 | 0.387 | 0.600 | 0.063 |
| palabras 1-1 · min_df 1 · sublinear False · max 20000 | linearsvc | 0.493 | 0.387 | 0.600 | 0.063 |
| palabras 1-1 · min_df 2 · sublinear True · max None | linearsvc | 0.493 | 0.384 | 0.602 | 0.033 |
| palabras 1-1 · min_df 2 · sublinear True · max 20000 | linearsvc | 0.493 | 0.384 | 0.602 | 0.033 |
| palabras 1-1 · min_df 2 · sublinear True · max None | lr | 0.493 | 0.418 | 0.568 | 0.042 |
| palabras 1-1 · min_df 2 · sublinear True · max 20000 | lr | 0.493 | 0.418 | 0.568 | 0.042 |
| palabras 1-2 · min_df 1 · sublinear False · max None | linearsvc | 0.489 | 0.360 | 0.618 | 0.068 |
| palabras 1-2 · min_df 2 · sublinear True · max None | lr | 0.488 | 0.383 | 0.593 | 0.051 |
| palabras 1-2 · min_df 2 · sublinear True · max 20000 | lr | 0.488 | 0.383 | 0.593 | 0.051 |
| palabras 1-2 · min_df 1 · sublinear False · max 20000 | linearsvc | 0.488 | 0.361 | 0.615 | 0.065 |
| palabras 1-1 · min_df 1 · sublinear False · max None | lr | 0.486 | 0.409 | 0.562 | 0.054 |
| palabras 1-1 · min_df 1 · sublinear False · max 20000 | lr | 0.486 | 0.409 | 0.562 | 0.054 |
| palabras 1-2 · min_df 1 · sublinear True · max 20000 | lr | 0.486 | 0.378 | 0.594 | 0.054 |
| palabras 1-2 · min_df 1 · sublinear True · max None | lr | 0.484 | 0.374 | 0.595 | 0.058 |
| palabras 1-2 · min_df 1 · sublinear False · max 20000 | lr | 0.482 | 0.374 | 0.590 | 0.054 |
| palabras 1-2 · min_df 2 · sublinear False · max None | lr | 0.478 | 0.380 | 0.576 | 0.035 |
| palabras 1-2 · min_df 2 · sublinear False · max 20000 | lr | 0.478 | 0.380 | 0.576 | 0.035 |
| palabras 1-1 · min_df 2 · sublinear False · max None | linearsvc | 0.477 | 0.367 | 0.588 | 0.038 |
| palabras 1-1 · min_df 2 · sublinear False · max 20000 | linearsvc | 0.477 | 0.367 | 0.588 | 0.038 |
| palabras 1-2 · min_df 1 · sublinear False · max None | lr | 0.475 | 0.374 | 0.577 | 0.054 |
| palabras 1-1 · min_df 2 · sublinear False · max None | lr | 0.472 | 0.400 | 0.545 | 0.035 |
| palabras 1-1 · min_df 2 · sublinear False · max 20000 | lr | 0.472 | 0.400 | 0.545 | 0.035 |

**Elegida:** palabras 1-2 + caracteres 3-5 · max car 50000 (mejor media entre LinearSVC y LR).

## 1b. Algoritmos (CV agrupada en train, representación elegida)

Puntaje con el umbral por categoría ajustado fuera de pliegue; la última columna, con 0,5 fijo.

| Configuración | Puntaje | ± | F1 macro | F1 no vulnerable | F1 micro | Puntaje a 0,5 |
|---|---:|---:|---:|---:|---:|---:|
| `lr {"C": 10}` | 0.556 | 0.048 | 0.469 | 0.643 | 0.541 | 0.522 |
| `lr {"C": 1}` | 0.554 | 0.056 | 0.467 | 0.642 | 0.553 | 0.520 |
| `lr {"C": 100}` | 0.553 | 0.048 | 0.447 | 0.659 | 0.538 | 0.529 |
| `linearsvc {"C": 0.1}` | 0.544 | 0.053 | 0.458 | 0.629 | 0.531 | 0.521 |
| `linearsvc {"C": 1}` | 0.541 | 0.059 | 0.445 | 0.638 | 0.519 | 0.524 |
| `rf {"n_estimators": 300, "min_samples_leaf": 1, "max_features": "log2"}` | 0.539 | 0.050 | 0.443 | 0.635 | 0.532 | 0.373 |
| `rf {"n_estimators": 300, "min_samples_leaf": 1, "max_features": "sqrt"}` | 0.535 | 0.059 | 0.447 | 0.623 | 0.502 | 0.449 |
| `linearsvc {"C": 10}` | 0.533 | 0.046 | 0.431 | 0.635 | 0.505 | 0.515 |
| `rf {"n_estimators": 300, "min_samples_leaf": 2, "max_features": "sqrt"}` | 0.530 | 0.049 | 0.421 | 0.639 | 0.480 | 0.454 |
| `svmcal {"C": 0.1}` | 0.530 | 0.057 | 0.413 | 0.646 | 0.532 | 0.421 |
| `lr {"C": 10, "class_weight": null}` | 0.529 | 0.058 | 0.403 | 0.655 | 0.526 | 0.453 |
| `lr {"C": 0.1}` | 0.523 | 0.057 | 0.429 | 0.617 | 0.515 | 0.501 |
| `lr {"C": 1, "class_weight": null}` | 0.517 | 0.055 | 0.390 | 0.644 | 0.532 | 0.354 |
| `rf {"n_estimators": 300, "min_samples_leaf": 2, "max_features": "log2"}` | 0.516 | 0.048 | 0.407 | 0.624 | 0.508 | 0.461 |
| `linearsvc {"C": 0.01}` | 0.513 | 0.044 | 0.394 | 0.632 | 0.466 | 0.505 |
| `svmcal {"C": 1}` | 0.508 | 0.069 | 0.379 | 0.638 | 0.521 | 0.396 |
| `svmcal {"C": 10}` | 0.507 | 0.051 | 0.383 | 0.630 | 0.500 | 0.371 |

F1 por categoría (mejor configuración de cada algoritmo, CV en train):

| Algoritmo | A01:2025 | A02:2025 | A04:2025 | A05:2025 | A07:2025 | API2:2023 | API4:2023 | API7:2023 | API8:2023 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| lr | 0.49 | 0.66 | 0.35 | 0.69 | 0.10 | 0.12 | 0.45 | 0.71 | 0.65 |
| linearsvc | 0.48 | 0.64 | 0.34 | 0.70 | 0.13 | 0.12 | 0.41 | 0.65 | 0.63 |
| svmcal | 0.52 | 0.55 | 0.23 | 0.71 | 0.14 | 0.08 | 0.19 | 0.63 | 0.66 |
| rf | 0.45 | 0.59 | 0.38 | 0.68 | 0.03 | 0.04 | 0.47 | 0.72 | 0.62 |

## 1c. Compuerta binaria vulnerable / no vulnerable (CV en train)

Sin compuerta: puntaje 0.556 (F1 macro 0.469 · F1 no vulnerable 0.643).

| Compuerta | F1 no vulnerable (sola) | Puntaje con compuerta | F1 macro | F1 no vulnerable |
|---|---:|---:|---:|---:|
| `lr {"C": 0.1}` | 0.605 | 0.507 | 0.362 | 0.651 |
| `lr {"C": 1}` | 0.612 | 0.550 | 0.440 | 0.660 |
| `lr {"C": 10}` | 0.611 | 0.558 | 0.451 | 0.665 |
| `svmcal {"C": 0.1}` | 0.255 | 0.430 | 0.273 | 0.587 |
| `svmcal {"C": 1}` | 0.222 | 0.429 | 0.268 | 0.589 |

Decisión: **se usa** la compuerta (`lr {"C": 10}`).

## 2. Validación (train → val)

| Modelo | Brier medio | Puntaje | F1 macro | F1 no vulnerable |
|---|---:|---:|---:|---:|
| elegido | 0.0481 | 0.549 | 0.536 | 0.562 |
| linearsvc calibrado | 0.0512 | 0.405 | 0.268 | 0.543 |

Modelo: `lr {"C": 10}` con compuerta `lr {"C": 10}`.

| Val | Puntaje | F1 macro | F1 no vulnerable | F1 vulnerable | F1 micro |
|---|---:|---:|---:|---:|---:|
| umbral 0,5 | 0.548 | 0.509 | 0.587 | 0.601 | 0.522 |
| umbrales de train (fuera de pliegue) | 0.536 | 0.478 | 0.595 | 0.645 | 0.515 |
| umbrales ajustados en val (optimista) | 0.603 | 0.577 | 0.630 | 0.673 | 0.576 |

| Categoría | Umbral (train) | Umbral (val) | F1 val · umbral 0,5 | F1 val · umbrales de train (fuera de pliegue) | F1 val · umbrales ajustados en val (optimista) |
|---|---:|---:|---:|---:|---:|
| A01:2025 | 0.60 | 0.60 | 0.49 | 0.49 | 0.49 |
| A02:2025 | 0.20 | 0.35 | 0.71 | 0.64 | 0.71 |
| A04:2025 | 0.10 | 0.20 | 0.61 | 0.74 | 0.77 |
| A05:2025 | 0.45 | 0.35 | 0.53 | 0.57 | 0.63 |
| A07:2025 | 0.30 | 0.25 | 0.13 | 0.24 | 0.30 |
| API2:2023 | 0.35 | 0.20 | 0.17 | 0.17 | 0.35 |
| API4:2023 | 0.10 | 0.45 | 0.33 | 0.14 | 0.33 |
| API7:2023 | 0.25 | 0.45 | 1.00 | 0.82 | 1.00 |
| API8:2023 | 0.20 | 0.40 | 0.62 | 0.50 | 0.62 |

*con umbrales ajustados en val la cifra de val es optimista; la honesta será la de test*
