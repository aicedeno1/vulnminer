# scripts/

Scripts reproducibles de cada fase (semilla 0). Se ejecutan desde la **raíz del repositorio**:
`python scripts/<nombre>.py`. Cada uno documenta al inicio del archivo qué lee y qué escribe.

## Para reentrenar el modelo (lo habitual)

| Orden | Script | Lee | Escribe |
|---|---|---|---|
| 1 | `ajustar_modelo.py` | `data/processed/dataset_v1.csv` (solo train y val) | `docs/modelo/ajuste_modelo.{json,md}` |
| 2 | `evaluar_modelos.py` | lo anterior + test (una sola vez) | `models/vulnminer_baseline.joblib`, `docs/modelo/evaluacion_modelos.{json,md}` |

Paso a paso en [`../models/README.md`](../models/README.md).

## Dataset v1 (si cambian los datos)

| Script | Qué hace |
|---|---|
| `construir_dataset_v1.py --datos <carpeta>` | Une el v0, CVEfixes, CrossVul, los casos controlados y el código de librerías npm; limpia, deduplica, agrupa los casi duplicados y reparte train/val/test por grupos. Escribe `data/processed/dataset_v1.csv` y `dataset_v1_resumen.json` |
| `validar_dataset_v1.py` | Integridad, fugas entre particiones y tokens sospechosos. Sale con código 1 si algo falla |

Qué datos necesita: [`../data/README.md`](../data/README.md).

## Dataset v0 y tablas (fase Sample, histórico)

| Orden | Script | Qué hace |
|---|---|---|
| 1 | `descargar_fuentes.py` | Clona Bandit, VAmPI, KICS y CodeQL en `data/external/` (requiere `git`) |
| 2 | `inventario_a3.py` | Inventario de archivos candidatos → `data/raw/inventario_a3.csv` |
| 3 | `construir_tabla_cwe_owasp.py` | Tabla CWE → OWASP 2025 / API 2023 → `docs/owasp/tabla_cwe_owasp.csv` (la usan el dataset y la CLI) |
| 4 | `construir_dataset_v0.py` | Fragmenta y etiqueta → `data/processed/dataset_v0*.csv` |
| 5 | `validar_dataset_v0.py` | Comprobaciones del v0 |
| 6 | `generar_diccionario_datos.py` | `docs/datos/diccionario_datos.{md,csv}` (v0) |
| 7 | `generar_diccionario_datos_v1.py` | `docs/datos/diccionario_datos_v1.{md,csv}` (v1) |

## No usar para el modelo actual

- `entrenar_modelo.py`: baseline 0.1.0 entrenado con el dataset v0. Escribe en la misma ruta que el modelo 0.3.0 y lo
  pisaría. Queda como registro.
