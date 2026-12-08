# Representación v2: ablación en validación cruzada agrupada · dataset v1

Generado por `python scripts/experimentar_representacion.py`. **No usa `test`.**

- Regresión logística (C = 10, pesos balanceados), 9 categorías, umbral por categoría ajustado fuera de pliegue.
- Puntaje = media de (F1 macro de las 9 categorías, F1 de «no vulnerable»), igual que `ajustar_modelo.py`.
- CV: 5 pliegues agrupados en train (1337 filas). Val: train → val con los umbrales de train (288 filas). LOSO: se retira una fuente entera de train + val.
- Los desvíos entre pliegues son del orden de 0,02–0,04: **diferencias menores son ruido.**

## Resumen

| Configuración | CV puntaje ± | CV macro | CV no vuln. | Val puntaje | Val macro | LOSO puntaje | LOSO macro | LOSO no vuln. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `v1_base` | 0.557 ± 0.048 | 0.469 | 0.644 | 0.528 | 0.492 | 0.315 | 0.073 | 0.557 |
| `v2_credenciales` | 0.560 ± 0.045 | 0.474 | 0.645 | 0.510 | 0.493 | 0.312 | 0.072 | 0.552 |
| `v2_grupos3` | 0.530 ± 0.057 | 0.430 | 0.630 | 0.513 | 0.458 | 0.303 | 0.049 | 0.558 |
| `v2_proyectos2` | 0.536 ± 0.060 | 0.426 | 0.646 | 0.544 | 0.484 | 0.305 | 0.049 | 0.560 |
| `v2_proyectos3` | 0.526 ± 0.054 | 0.434 | 0.617 | 0.508 | 0.453 | 0.309 | 0.059 | 0.559 |
| `v2_reglas` | 0.565 ± 0.029 | 0.481 | 0.648 | 0.589 | 0.581 | 0.360 | 0.153 | 0.568 |
| `v2_estructura` | 0.567 ± 0.049 | 0.483 | 0.652 | 0.556 | 0.548 | 0.341 | 0.126 | 0.555 |
| `v2_indicadores` | 0.568 ± 0.045 | 0.482 | 0.653 | 0.559 | 0.556 | 0.363 | 0.157 | 0.569 |
| `v2_indicadores_x3` | 0.560 ± 0.043 | 0.471 | 0.648 | 0.581 | 0.593 | 0.367 | 0.150 | 0.584 |
| `v2_grupos3_indicadores` | 0.549 ± 0.050 | 0.462 | 0.636 | 0.577 | 0.568 | 0.353 | 0.130 | 0.576 |
| `v2_grupos3_indicadores_x3` | 0.549 ± 0.057 | 0.454 | 0.644 | 0.585 | 0.571 | 0.359 | 0.156 | 0.562 |
| `v2_proyectos2_indicadores` | 0.562 ± 0.050 | 0.469 | 0.655 | 0.568 | 0.545 | 0.357 | 0.128 | 0.585 |
| `v2_literales2_indicadores_x3` | 0.555 ± 0.038 | 0.459 | 0.652 | 0.572 | 0.592 | 0.364 | 0.151 | 0.578 |
| `v2_literales3_indicadores_x3` | 0.553 ± 0.034 | 0.456 | 0.651 | 0.576 | 0.583 | 0.363 | 0.157 | 0.569 |

Qué cambia en cada una:

- `v1_base`: Representación del 0.3.0 (palabras 1-2 + caracteres 3-5).
- `v2_credenciales`: + docstrings y valores de credenciales fuera.
- `v2_grupos3`: + vocabulario: palabras de ≥ 3 grupos.
- `v2_proyectos2`: + vocabulario: palabras de ≥ 2 proyectos.
- `v2_proyectos3`: + vocabulario: palabras de ≥ 3 proyectos.
- `v2_reglas`: + las reglas de reglas.py como columnas.
- `v2_estructura`: + indicadores estructurales (entrada, sumidero, contraparte segura).
- `v2_indicadores`: + reglas + estructura.
- `v2_indicadores_x3`: + reglas + estructura, peso 3.
- `v2_grupos3_indicadores`: vocabulario ≥ 3 grupos + reglas + estructura.
- `v2_grupos3_indicadores_x3`: vocabulario ≥ 3 grupos + reglas + estructura, peso 3.
- `v2_proyectos2_indicadores`: vocabulario ≥ 2 proyectos + reglas + estructura.
- `v2_literales2_indicadores_x3`: reglas + estructura (peso 3) y literales de una palabra de < 2 grupos vaciados.
- `v2_literales3_indicadores_x3`: reglas + estructura (peso 3) y literales de una palabra de < 3 grupos vaciados.

## F1 por categoría (CV agrupada en train)

| Configuración | A01:2025 | A02:2025 | A04:2025 | A05:2025 | A07:2025 | API2:2023 | API4:2023 | API7:2023 | API8:2023 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `v1_base` | 0.49 | 0.66 | 0.35 | 0.69 | 0.10 | 0.12 | 0.45 | 0.71 | 0.65 |
| `v2_credenciales` | 0.51 | 0.65 | 0.37 | 0.70 | 0.11 | 0.11 | 0.45 | 0.71 | 0.66 |
| `v2_grupos3` | 0.51 | 0.57 | 0.25 | 0.68 | 0.05 | 0.06 | 0.43 | 0.71 | 0.60 |
| `v2_proyectos2` | 0.49 | 0.54 | 0.31 | 0.67 | 0.06 | 0.05 | 0.43 | 0.69 | 0.59 |
| `v2_proyectos3` | 0.50 | 0.57 | 0.35 | 0.66 | 0.06 | 0.05 | 0.44 | 0.69 | 0.59 |
| `v2_reglas` | 0.49 | 0.64 | 0.56 | 0.71 | 0.12 | 0.13 | 0.34 | 0.69 | 0.64 |
| `v2_estructura` | 0.53 | 0.64 | 0.59 | 0.70 | 0.09 | 0.09 | 0.39 | 0.67 | 0.65 |
| `v2_indicadores` | 0.54 | 0.65 | 0.59 | 0.69 | 0.09 | 0.09 | 0.36 | 0.68 | 0.66 |
| `v2_indicadores_x3` | 0.51 | 0.65 | 0.62 | 0.67 | 0.10 | 0.11 | 0.29 | 0.64 | 0.65 |
| `v2_grupos3_indicadores` | 0.50 | 0.59 | 0.59 | 0.68 | 0.09 | 0.08 | 0.34 | 0.65 | 0.62 |
| `v2_grupos3_indicadores_x3` | 0.47 | 0.60 | 0.64 | 0.67 | 0.07 | 0.09 | 0.28 | 0.64 | 0.62 |
| `v2_proyectos2_indicadores` | 0.52 | 0.58 | 0.64 | 0.69 | 0.08 | 0.10 | 0.34 | 0.64 | 0.62 |
| `v2_literales2_indicadores_x3` | 0.52 | 0.64 | 0.62 | 0.67 | 0.06 | 0.04 | 0.28 | 0.62 | 0.67 |
| `v2_literales3_indicadores_x3` | 0.51 | 0.64 | 0.62 | 0.66 | 0.05 | 0.04 | 0.28 | 0.62 | 0.67 |

## Leave-one-source-out: detección en la fuente retirada

Recall de vulnerables / falsos positivos en no vulnerables (cualquier categoría), con umbrales ajustados en LOSO.

| Configuración | codeql recall · FPR | controlado recall · FPR | crossvul recall · FPR | cvefixes recall · FPR | kics recall · FPR | libreria recall · FPR |
|---|---:|---:|---:|---:|---:|---:|
| `v1_base` | 0.30 · 0.16 | 0.27 · 0.11 | 0.21 · 0.21 | 0.05 · 0.00 | 0.00 · 0.08 | – · 0.16 |
| `v2_credenciales` | 0.36 · 0.21 | 0.24 · 0.11 | 0.22 · 0.22 | 0.05 · 0.00 | 0.06 · 0.08 | – · 0.19 |
| `v2_grupos3` | 0.39 · 0.21 | 0.22 · 0.08 | 0.23 · 0.25 | 0.06 · 0.00 | 0.00 · 0.08 | – · 0.16 |
| `v2_proyectos2` | 0.38 · 0.27 | 0.24 · 0.14 | 0.22 · 0.23 | 0.07 · 0.00 | 0.00 · 0.08 | – · 0.14 |
| `v2_proyectos3` | 0.41 · 0.23 | 0.24 · 0.08 | 0.28 · 0.28 | 0.07 · 0.00 | 0.00 · 0.08 | – · 0.15 |
| `v2_reglas` | 0.47 · 0.30 | 0.27 · 0.14 | 0.29 · 0.26 | 0.09 · 0.00 | 0.00 · 0.04 | – · 0.16 |
| `v2_estructura` | 0.46 · 0.41 | 0.35 · 0.27 | 0.30 · 0.29 | 0.09 · 0.00 | 0.06 · 0.08 | – · 0.14 |
| `v2_indicadores` | 0.56 · 0.46 | 0.27 · 0.24 | 0.28 · 0.27 | 0.09 · 0.00 | 0.00 · 0.08 | – · 0.13 |
| `v2_indicadores_x3` | 0.56 · 0.48 | 0.35 · 0.38 | 0.21 · 0.21 | 0.07 · 0.00 | 0.00 · 0.00 | – · 0.09 |
| `v2_grupos3_indicadores` | 0.54 · 0.46 | 0.24 · 0.24 | 0.28 · 0.25 | 0.09 · 0.00 | 0.00 · 0.00 | – · 0.12 |
| `v2_grupos3_indicadores_x3` | 0.46 · 0.32 | 0.27 · 0.27 | 0.30 · 0.27 | 0.08 · 0.00 | 0.06 · 0.00 | – · 0.15 |
| `v2_proyectos2_indicadores` | 0.53 · 0.45 | 0.27 · 0.27 | 0.23 · 0.21 | 0.09 · 0.00 | 0.00 · 0.08 | – · 0.09 |
| `v2_literales2_indicadores_x3` | 0.54 · 0.48 | 0.35 · 0.38 | 0.23 · 0.23 | 0.07 · 0.00 | 0.00 · 0.00 | – · 0.09 |
| `v2_literales3_indicadores_x3` | 0.56 · 0.50 | 0.35 · 0.38 | 0.26 · 0.27 | 0.08 · 0.00 | 0.00 · 0.00 | – · 0.11 |
