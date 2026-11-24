# Guía de inicio y pendientes técnicos

Este documento explica cómo preparar `vulnminer`, ejecutar la CLI y continuar el
trabajo del modelo. Está escrito para trabajar desde la raíz del repositorio.

## 1. Requisitos

- Python 3.10 o superior.
- Git.
- Acceso al repositorio.

Comprobar versiones:

```bash
python --version
git --version
```

## 2. Inicializar el entorno

Crear un entorno virtual local:

```bash
python -m venv .venv
```

Activarlo en Linux/macOS:

```bash
source .venv/bin/activate
```

Activarlo en Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Instalar el proyecto y sus dependencias:

```bash
python -m pip install -e .
```

Si no se activa el entorno virtual, usar directamente `.venv/bin/python` y
`.venv/bin/vulnminer` en Linux/macOS.

## 3. Verificar el proyecto

Ejecutar todas las pruebas:

```bash
python -m unittest discover -s tests -v
```

La suite actual valida fragmentación, limpieza de comentarios, catálogo,
predicción, estructura de hallazgos y reporte HTML.

## 4. Reconstruir el modelo

El modelo está versionado en:

```text
models/vulnminer_baseline.joblib
```

Es la versión `0.2.0-evaluado` (SVM lineal entrenado con train + validación, 522 registros). Para
reconstruirlo desde el dataset y regenerar `docs/informe/evaluacion_modelos.*`:

```bash
python scripts/evaluar_modelos.py
```

> **No uses `python scripts/entrenar_modelo.py` para esto:** guarda en la misma ruta la regresión
> logística `0.1.0` (el baseline inicial, entrenado con los 619 registros) y pisaría el modelo
> evaluado; además `tests/test_cli.py` espera la versión `0.2.0-evaluado`. Sirve solo para volver
> al baseline.

El script usa `data/processed/dataset_v0.csv` y genera un pipeline compuesto por:

- `TfidfVectorizer` para representar el código.
- `LinearSVC` balanceado (SVM lineal).
- `OneVsRestClassifier` para clasificación multilabel.
- `MultiLabelBinarizer` para las categorías OWASP.

El artefacto actual cubre las categorías:

```text
A01:2025, A02:2025, A04:2025, A05:2025, A07:2025,
API2:2023, API3:2023, API7:2023, API8:2023
```

## 5. Ejecutar la CLI

Desde la raíz del proyecto:

```bash
vulnminer scan . \
  --standards owasp2025,api2023 \
  --format json,html \
  --output ./reportes
```

También se puede analizar otro proyecto:

```bash
vulnminer scan /ruta/al/proyecto \
  --standards owasp2025,api2023 \
  --format json,html \
  --output ./reportes
```

Archivos generados:

```text
reportes/reporte.json
reportes/reporte.html
```

El umbral de aceptación de etiquetas se puede cambiar con `--threshold`:

```bash
vulnminer scan . --threshold 0.6 --format json,html --output ./reportes
```

Un umbral mayor produce menos hallazgos y exige mayor confianza del modelo.

## 6. Flujo actual de la CLI

1. Descubre archivos Python, JavaScript/TypeScript y configuraciones soportadas.
2. Ignora `.git`, entornos virtuales, `node_modules`, `build` y `dist`.
3. Divide los archivos usando la misma lógica de fragmentación del dataset.
4. Elimina comentarios antes de aplicar el modelo.
5. Carga `models/vulnminer_baseline.joblib` sin reentrenar.
6. Predice categorías OWASP multilabel y calcula confianza.
7. Añade CWE candidatos, severidad estimada, recomendación y estado de revisión.
8. Genera reportes JSON y HTML.

La severidad no es CVSS y los hallazgos tienen estado potencial; requieren revisión
humana antes de considerarse vulnerabilidades confirmadas.

## 7. Estado y pendientes técnicos del modelo

El baseline ya fue ejecutado y conectado con la CLI. La evaluación comparó
regresión logística y SVM lineal, seleccionó SVM lineal por F1 macro en validación
y generó el artefacto `0.2.0-evaluado` entrenado con train + validación.

La evidencia está en `docs/informe/evaluacion_modelos.md` y se puede reproducir con
`python scripts/evaluar_modelos.py`.

### Z1 — Algoritmos e hiperparámetros — hecho

Descritos en `docs/model_algoritmos.md`: regresión logística, SVM lineal (`LinearSVC` y `SVC`
calibrado) y Random Forest, con sus hiperparámetros y una propuesta para Z3. Falta solo trasladar
un resumen al informe.

### Z2 — Notebook de Model — hecho

`notebooks/04_model.ipynb` carga el dataset, entrena y compara cuatro modelos (validación y
validación cruzada agrupada por archivo, sin tocar `test`) y comprueba que reproduce el artefacto
de la CLI. No guarda ningún modelo: `models/` solo cambia al decidir el modelo final (Z4).

### Z3 — Partición y ajuste de hiperparámetros

`API3:2023` no tiene ejemplos en train, y tampoco se arregla repartiendo de nuevo: el dataset v0
tiene **un solo** fragmento de API3, así que ninguna partición lo pone en train y a la vez lo
evalúa. Hacen falta más ejemplos (casos controlados, tarea A7). Con la partición definitiva (A9),
registrar:

- parámetros evaluados;
- estrategia de validación;
- métrica usada para seleccionar;
- mejor configuración;
- semilla y versión de las dependencias.

### Z4 — Comparación y selección — avanzado

Ya se compararon dos algoritmos con las mismas particiones y métricas. La selección
actual es SVM lineal por mayor F1 macro en validación. Falta completar la justificación
formal frente a interpretabilidad, tiempo de ejecución y facilidad de serialización.

### Z5 — Etiquetas OWASP y confianza — parcialmente avanzado

Verificar que las salidas del modelo correspondan únicamente a las nueve categorías
evaluadas. Documentar:

- cómo se transforma la salida multilabel;
- el umbral de aceptación;
- cómo se calcula la confianza; para SVM se usa una transformación logística del margen,
  por lo que debe documentarse como confianza aproximada y no como probabilidad calibrada;
- cuándo un resultado queda como `pendiente de revisión`;
- qué categorías quedan explícitamente como no evaluadas.

Si cambia los nombres o el formato del artefacto, debe actualizar
`src/vulnminer/predictor.py` y agregar pruebas de compatibilidad.

### Z6 — Serialización y contrato con la CLI — avanzado

Validar que el artefacto contenga, como mínimo:

```text
pipeline
binarizador
version
categorias
registros_entrenamiento
```

El contrato ya está integrado y probado. La función recibe textos de código y admite
tanto `predict_proba` como `decision_function`; en ningún caso reentrena durante la
ejecución de la CLI.

Debe probarse la secuencia completa:

```text
fragmento → pipeline → etiquetas → confianza → hallazgo JSON/HTML
```

### Z7 — Alcance de categorías — documentado, pendiente de confirmar con la nueva partición

Confirmar con evidencia del dataset y del modelo que las categorías evaluadas son:

```text
OWASP Top 10:2025: A01, A02, A04, A05, A07
API Security Top 10:2023: API2, API3, API7, API8
```

Las demás categorías deben aparecer en la documentación como `no evaluadas`, no como
categorías cubiertas por el modelo.

## 8. Entregables que aún faltan

- Más ejemplos de API3 (casos controlados, A7) y partición definitiva (A9).
- Ajuste de hiperparámetros con la nueva partición.
- Justificación formal de la selección del modelo.
- Calibración o explicación más rigurosa de la confianza del SVM.
- Confirmación final de categorías evaluadas y no evaluadas después de la nueva partición.

## 9. Coordinación recomendada

El modelo puede mejorarse sin rehacer la CLI siempre que se conserve el contrato de
`src/vulnminer/predictor.py`. Si modifica el formato del artefacto, debe entregar en
el mismo commit el cambio del predictor y las pruebas correspondientes.

Después de integrar sus cambios, ejecutar:

```bash
python -m unittest discover -s tests -v
vulnminer scan . --standards owasp2025,api2023 --format json,html --output ./reportes
```
