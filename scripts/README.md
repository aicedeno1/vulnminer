# scripts/

Scripts reproducibles de cada fase (semilla 0). Se ejecutan desde la **raíz del repositorio**:
`python scripts/<nombre>.py`. Cada uno documenta al inicio del archivo qué lee y qué escribe.

## Para reentrenar el modelo (lo habitual)

| Orden | Script | Lee | Escribe |
|---|---|---|---|
| 1 | `ajustar_modelo.py` | `data/processed/dataset_v1.csv` (solo train y val) | `docs/modelo/ajuste_modelo.{json,md}` |
| 2 | `evaluar_modelos.py` | lo anterior + test (una sola vez) | `models/vulnminer_baseline.joblib`, `docs/modelo/evaluacion_modelos.{json,md}` |

Paso a paso en [`../models/README.md`](../models/README.md).

## Fiabilidad y representación v2 (candidato, no pisa el modelo 0.3.0)

| Script | Qué hace |
|---|---|
| `experimentar_representacion.py` | Ablación de la representación v2 (`src/vulnminer/representacion_v2.py`) frente a la del 0.3.0, con CV agrupada, validación y leave-one-source-out. **No usa test.** Escribe `docs/modelo/representacion_v2.{json,md}`. Tarda unos 8 minutos |
| `construir_candidato_v2.py --config <nombre> --salida <ruta>` | Entrena un artefacto candidato con una de esas configuraciones. Solo escribe donde le digas: no toca `models/vulnminer_baseline.joblib` |
| `banco_fiabilidad.py --modelo <a.joblib> [--modelo <b.joblib>] [--limpio <carpeta>]` | Escanea con la CLI proyectos con vulnerabilidades documentadas (`data/fiabilidad/verdad_conocida.json`) y código limpio: recall, hallazgos por 1000 líneas, pendientes y bloqueantes. Compara varios modelos lado a lado. Con `--hallazgos` guarda además la lista compacta de hallazgos de cada proyecto. Con `--registro --banco-dir <carpeta> --grupo desarrollo` escanea los proyectos de ese grupo del banco de decisión (`banco_decision.json`) con `--analyze-all`, comprobando que cada clon esté en su commit fijado; los vulnerables entran solo con la etiqueta. `--grupo reservado` exige `--abrir-reservado` (se escanea una sola vez, con la regla ya elegida) |
| `comprobar_independencia.py [--repo <url>]` | Comprueba que los proyectos del banco (`banco_decision.json`, `verdad_conocida.json`) y los que pases con `--repo` **no estén en `dataset_v1.csv`**: un proyecto que el modelo vio al entrenar no sirve como prueba fuera de muestra (`express` estaba). Sale con código 1 si hay alguno. No puede comprobar CrossVul, que no trae repositorio |
| `decision_proyecto.py --banco <banco.json> [--banco <otro.json>] [--sin demo_microservices]` | Resume cada proyecto en un número (bloqueantes por 1000 líneas, cantidad de bloqueantes, hallazgos por 1000 líneas, confianza de los 5 mejores) y mide si separa los proyectos vulnerables de los limpios: AUC, p exacto de permutación y «dejar un proyecto fuera». Lee la salida de `banco_fiabilidad.py --hallazgos` (varias corridas se unen) y elige UNA combinación modelo-umbral-regla con un criterio mecánico (`elegir_combinacion`, ver `docs/modelo/ampliacion_banco.md`) y su puerta de 0,75; no escanea ni entrena. Escribe `docs/modelo/decision_proyecto.{json,md}` |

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
