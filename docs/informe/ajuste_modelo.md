# Ajuste de hiperparámetros y selección (Z3, Z5) · dataset v1

Generado por `python scripts/ajustar_modelo.py`. **No usa `test`.**

- Estrategia: StratifiedGroupKFold por grupo_particion, solo train (5 pliegues, semilla 0).
- Métrica de selección: media(F1 macro de 9 categorías, F1 no vulnerable) con umbral 0,5.
- Registros: train 1284 · val 277.
- Versiones: python 3.14.7, scikit-learn 1.8.0, numpy 2.3.3, pandas 2.3.3.

## 1a. Representación (CV agrupada en train, C = 1)

| Representación | Algoritmo | Puntaje | F1 macro | F1 no vulnerable | Desvío entre pliegues |
|---|---|---:|---:|---:|---:|
| palabras 1-2 + caracteres 3-5 · max car 50000 | linearsvc | 0.521 | 0.388 | 0.655 | 0.048 |
| palabras 1-2 + caracteres 3-5 · max car None | linearsvc | 0.521 | 0.386 | 0.656 | 0.050 |
| palabras 1-1 + caracteres 3-5 · max car None | linearsvc | 0.514 | 0.392 | 0.637 | 0.050 |
| palabras 1-1 + caracteres 3-5 · max car 50000 | linearsvc | 0.510 | 0.388 | 0.631 | 0.051 |
| palabras 1-2 · min_df 2 · sublinear True · max None | linearsvc | 0.499 | 0.372 | 0.625 | 0.028 |
| palabras 1-2 · min_df 2 · sublinear True · max 20000 | linearsvc | 0.499 | 0.372 | 0.625 | 0.028 |
| palabras 1-1 + caracteres 3-5 · max car 50000 | lr | 0.498 | 0.390 | 0.606 | 0.045 |
| palabras 1-1 + caracteres 3-5 · max car None | lr | 0.497 | 0.388 | 0.607 | 0.046 |
| palabras 1-2 + caracteres 3-5 · max car 50000 | lr | 0.497 | 0.379 | 0.615 | 0.054 |
| palabras 1-2 + caracteres 3-5 · max car None | lr | 0.495 | 0.372 | 0.619 | 0.053 |
| palabras 1-1 · min_df 1 · sublinear True · max None | linearsvc | 0.491 | 0.374 | 0.608 | 0.047 |
| palabras 1-1 · min_df 1 · sublinear True · max 20000 | linearsvc | 0.491 | 0.374 | 0.608 | 0.047 |
| palabras 1-2 · min_df 2 · sublinear False · max None | linearsvc | 0.487 | 0.361 | 0.613 | 0.037 |
| palabras 1-2 · min_df 2 · sublinear False · max 20000 | linearsvc | 0.487 | 0.361 | 0.613 | 0.037 |
| palabras 1-2 · min_df 1 · sublinear True · max 20000 | linearsvc | 0.485 | 0.349 | 0.622 | 0.044 |
| palabras 1-1 · min_df 2 · sublinear False · max None | linearsvc | 0.485 | 0.394 | 0.577 | 0.036 |
| palabras 1-1 · min_df 2 · sublinear False · max 20000 | linearsvc | 0.485 | 0.394 | 0.577 | 0.036 |
| palabras 1-1 · min_df 1 · sublinear False · max None | linearsvc | 0.483 | 0.384 | 0.583 | 0.050 |
| palabras 1-1 · min_df 1 · sublinear False · max 20000 | linearsvc | 0.483 | 0.384 | 0.583 | 0.050 |
| palabras 1-1 · min_df 2 · sublinear True · max None | linearsvc | 0.483 | 0.377 | 0.588 | 0.029 |
| palabras 1-1 · min_df 2 · sublinear True · max 20000 | linearsvc | 0.483 | 0.377 | 0.588 | 0.029 |
| palabras 1-2 · min_df 1 · sublinear False · max 20000 | linearsvc | 0.476 | 0.340 | 0.613 | 0.051 |
| palabras 1-2 · min_df 1 · sublinear True · max None | linearsvc | 0.474 | 0.339 | 0.609 | 0.047 |
| palabras 1-2 · min_df 1 · sublinear False · max None | linearsvc | 0.471 | 0.339 | 0.603 | 0.058 |
| palabras 1-1 · min_df 2 · sublinear True · max None | lr | 0.465 | 0.393 | 0.537 | 0.038 |
| palabras 1-1 · min_df 2 · sublinear True · max 20000 | lr | 0.465 | 0.393 | 0.537 | 0.038 |
| palabras 1-2 · min_df 1 · sublinear True · max None | lr | 0.463 | 0.352 | 0.574 | 0.046 |
| palabras 1-2 · min_df 1 · sublinear True · max 20000 | lr | 0.460 | 0.349 | 0.570 | 0.049 |
| palabras 1-1 · min_df 1 · sublinear True · max None | lr | 0.458 | 0.370 | 0.547 | 0.036 |
| palabras 1-1 · min_df 1 · sublinear True · max 20000 | lr | 0.458 | 0.370 | 0.547 | 0.036 |
| palabras 1-2 · min_df 1 · sublinear False · max 20000 | lr | 0.454 | 0.351 | 0.556 | 0.045 |
| palabras 1-2 · min_df 2 · sublinear True · max None | lr | 0.453 | 0.350 | 0.556 | 0.041 |
| palabras 1-2 · min_df 2 · sublinear True · max 20000 | lr | 0.453 | 0.350 | 0.556 | 0.041 |
| palabras 1-2 · min_df 2 · sublinear False · max None | lr | 0.453 | 0.355 | 0.551 | 0.037 |
| palabras 1-2 · min_df 2 · sublinear False · max 20000 | lr | 0.453 | 0.355 | 0.551 | 0.037 |
| palabras 1-2 · min_df 1 · sublinear False · max None | lr | 0.452 | 0.353 | 0.551 | 0.048 |
| palabras 1-1 · min_df 2 · sublinear False · max None | lr | 0.448 | 0.378 | 0.517 | 0.025 |
| palabras 1-1 · min_df 2 · sublinear False · max 20000 | lr | 0.448 | 0.378 | 0.517 | 0.025 |
| palabras 1-1 · min_df 1 · sublinear False · max None | lr | 0.447 | 0.368 | 0.526 | 0.034 |
| palabras 1-1 · min_df 1 · sublinear False · max 20000 | lr | 0.447 | 0.368 | 0.526 | 0.034 |

**Elegida:** palabras 1-2 + caracteres 3-5 · max car 50000 (mejor media entre LinearSVC y LR).

## 1b. Algoritmos (CV agrupada en train, representación elegida)

Puntaje con el umbral por categoría ajustado fuera de pliegue; la última columna, con 0,5 fijo.

| Configuración | Puntaje | ± | F1 macro | F1 no vulnerable | F1 micro | Puntaje a 0,5 |
|---|---:|---:|---:|---:|---:|---:|
| `lr {"C": 10}` | 0.546 | 0.038 | 0.445 | 0.647 | 0.545 | 0.512 |
| `lr {"C": 100}` | 0.544 | 0.028 | 0.418 | 0.671 | 0.540 | 0.527 |
| `linearsvc {"C": 10}` | 0.541 | 0.046 | 0.430 | 0.652 | 0.536 | 0.518 |
| `linearsvc {"C": 1}` | 0.540 | 0.037 | 0.428 | 0.653 | 0.544 | 0.521 |
| `rf {"n_estimators": 300, "min_samples_leaf": 1, "max_features": "sqrt"}` | 0.539 | 0.032 | 0.417 | 0.661 | 0.523 | 0.442 |
| `lr {"C": 1}` | 0.531 | 0.046 | 0.428 | 0.635 | 0.547 | 0.497 |
| `linearsvc {"C": 0.1}` | 0.531 | 0.034 | 0.434 | 0.627 | 0.539 | 0.493 |
| `rf {"n_estimators": 300, "min_samples_leaf": 1, "max_features": "log2"}` | 0.530 | 0.035 | 0.406 | 0.654 | 0.550 | 0.374 |
| `svmcal {"C": 0.1}` | 0.529 | 0.051 | 0.408 | 0.649 | 0.547 | 0.440 |
| `rf {"n_estimators": 300, "min_samples_leaf": 2, "max_features": "sqrt"}` | 0.526 | 0.029 | 0.438 | 0.614 | 0.486 | 0.458 |
| `lr {"C": 10, "class_weight": null}` | 0.522 | 0.046 | 0.377 | 0.668 | 0.544 | 0.464 |
| `lr {"C": 0.1}` | 0.521 | 0.047 | 0.408 | 0.634 | 0.505 | 0.484 |
| `svmcal {"C": 10}` | 0.503 | 0.035 | 0.359 | 0.646 | 0.515 | 0.383 |
| `lr {"C": 1, "class_weight": null}` | 0.501 | 0.047 | 0.349 | 0.652 | 0.518 | 0.393 |
| `rf {"n_estimators": 300, "min_samples_leaf": 2, "max_features": "log2"}` | 0.500 | 0.043 | 0.383 | 0.618 | 0.532 | 0.469 |
| `svmcal {"C": 1}` | 0.499 | 0.046 | 0.345 | 0.654 | 0.534 | 0.419 |
| `linearsvc {"C": 0.01}` | 0.494 | 0.050 | 0.368 | 0.621 | 0.464 | 0.483 |

F1 por categoría (mejor configuración de cada algoritmo, CV en train):

| Algoritmo | A01:2025 | A02:2025 | A04:2025 | A05:2025 | A07:2025 | API2:2023 | API4:2023 | API7:2023 | API8:2023 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| lr | 0.47 | 0.65 | 0.57 | 0.71 | 0.07 | 0.10 | 0.17 | 0.65 | 0.62 |
| linearsvc | 0.49 | 0.71 | 0.40 | 0.67 | 0.07 | 0.03 | 0.20 | 0.63 | 0.68 |
| svmcal | 0.48 | 0.61 | 0.34 | 0.71 | 0.06 | 0.07 | 0.24 | 0.55 | 0.61 |
| rf | 0.44 | 0.66 | 0.53 | 0.66 | 0.11 | 0.05 | 0.00 | 0.64 | 0.67 |

## 1c. Compuerta binaria vulnerable / no vulnerable (CV en train)

Sin compuerta: puntaje 0.546 (F1 macro 0.445 · F1 no vulnerable 0.647).

| Compuerta | F1 no vulnerable (sola) | Puntaje con compuerta | F1 macro | F1 no vulnerable |
|---|---:|---:|---:|---:|
| `lr {"C": 0.1}` | 0.632 | 0.533 | 0.409 | 0.657 |
| `lr {"C": 1}` | 0.620 | 0.561 | 0.454 | 0.668 |
| `lr {"C": 10}` | 0.614 | 0.568 | 0.467 | 0.669 |
| `svmcal {"C": 0.1}` | 0.284 | 0.461 | 0.315 | 0.607 |
| `svmcal {"C": 1}` | 0.257 | 0.456 | 0.300 | 0.611 |

Decisión: **se usa** la compuerta (`lr {"C": 10}`).

## 2. Validación (train → val)

| Modelo | Brier medio | Puntaje | F1 macro | F1 no vulnerable |
|---|---:|---:|---:|---:|
| elegido | 0.0462 | 0.576 | 0.546 | 0.607 |
| linearsvc calibrado | 0.0518 | 0.418 | 0.237 | 0.599 |

Modelo: `lr {"C": 10}` con compuerta `lr {"C": 10}`.

| Val | Puntaje | F1 macro | F1 no vulnerable | F1 vulnerable | F1 micro |
|---|---:|---:|---:|---:|---:|
| umbral 0,5 | 0.566 | 0.515 | 0.616 | 0.684 | 0.582 |
| umbrales de train (fuera de pliegue) | 0.581 | 0.553 | 0.609 | 0.743 | 0.608 |
| umbrales ajustados en val (optimista) | 0.619 | 0.586 | 0.652 | 0.753 | 0.636 |

| Categoría | Umbral (train) | Umbral (val) | F1 val · umbral 0,5 | F1 val · umbrales de train (fuera de pliegue) | F1 val · umbrales ajustados en val (optimista) |
|---|---:|---:|---:|---:|---:|
| A01:2025 | 0.70 | 0.45 | 0.67 | 0.65 | 0.68 |
| A02:2025 | 0.20 | 0.10 | 0.50 | 0.64 | 0.64 |
| A04:2025 | 0.20 | 0.60 | 0.77 | 0.76 | 0.87 |
| A05:2025 | 0.35 | 0.40 | 0.52 | 0.63 | 0.62 |
| A07:2025 | 0.10 | 0.20 | 0.32 | 0.29 | 0.38 |
| API2:2023 | 0.15 | 0.20 | 0.33 | 0.40 | 0.42 |
| API4:2023 | 0.10 | 0.20 | 0.00 | 0.00 | 0.00 |
| API7:2023 | 0.30 | 0.35 | 1.00 | 0.95 | 1.00 |
| API8:2023 | 0.25 | 0.15 | 0.53 | 0.67 | 0.67 |

*con umbrales ajustados en val la cifra de val es optimista; la honesta será la de test*
