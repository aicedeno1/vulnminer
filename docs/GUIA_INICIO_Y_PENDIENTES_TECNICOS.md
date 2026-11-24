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

## 4. Entrenar nuevamente el baseline

El modelo baseline ya está versionado en:

```text
models/vulnminer_baseline.joblib
```

Para reconstruirlo desde el dataset:

```bash
python scripts/entrenar_modelo.py
```

El script usa `data/processed/dataset_v0.csv` y genera un pipeline compuesto por:

- `TfidfVectorizer` para representar el código.
- Regresión logística balanceada.
- `OneVsRestClassifier` para clasificación multilabel.
- `MultiLabelBinarizer` para las categorías OWASP.

El artefacto actual fue entrenado con 619 registros y las categorías:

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

## 7. Pendientes técnicos del modelo

El baseline funcional ya existe, pero todavía debe validarse y mejorarse la parte
de Model. Los pendientes concretos son los siguientes.

### Z1 — Algoritmos e hiperparámetros

Documentar al menos dos algoritmos supervisados, por ejemplo:

- regresión logística;
- Random Forest;
- SVM.

Debe explicar sus hiperparámetros y justificar por qué son adecuados para la
representación TF-IDF y la clasificación multilabel.

### Z2 — Notebook de Model

Crear el notebook de entrenamiento con:

- carga del dataset;
- separación de variables y etiquetas;
- entrenamiento del baseline;
- entrenamiento de al menos otro algoritmo;
- resultados reproducibles;
- guardado del modelo seleccionado.

El notebook debe poder reproducir el artefacto que usa la CLI.

### Z3 — Ajuste de hiperparámetros

Realizar validación adecuada usando el conjunto de entrenamiento/validación, sin
usar el conjunto de prueba para elegir parámetros. Registrar:

- parámetros evaluados;
- estrategia de validación;
- métrica usada para seleccionar;
- mejor configuración;
- semilla y versión de las dependencias.

### Z4 — Comparación y selección

Comparar al menos dos algoritmos con las mismas particiones y métricas. La selección
debe justificar el equilibrio entre desempeño, interpretabilidad, tiempo de ejecución
y facilidad de serialización para la CLI.

### Z5 — Etiquetas OWASP y confianza

Verificar que las salidas del modelo correspondan únicamente a las nueve categorías
evaluadas. Documentar:

- cómo se transforma la salida multilabel;
- el umbral de aceptación;
- cómo se calcula la confianza;
- cuándo un resultado queda como `pendiente de revisión`;
- qué categorías quedan explícitamente como no evaluadas.

Si cambia los nombres o el formato del artefacto, debe actualizar
`src/vulnminer/predictor.py` y agregar pruebas de compatibilidad.

### Z6 — Serialización y contrato con la CLI

Validar que el artefacto contenga, como mínimo:

```text
pipeline
binarizador
version
categorias
registros_entrenamiento
```

La función de predicción debe recibir una lista de textos de código y devolver
probabilidades compatibles con `predict_proba`. No debe reentrenar durante una
ejecución de la CLI.

Debe probarse la secuencia completa:

```text
fragmento → pipeline → etiquetas → confianza → hallazgo JSON/HTML
```

### Z7 — Alcance de categorías

Confirmar con evidencia del dataset y del modelo que las categorías evaluadas son:

```text
OWASP Top 10:2025: A01, A02, A04, A05, A07
API Security Top 10:2023: API2, API3, API7, API8
```

Las demás categorías deben aparecer en la documentación como `no evaluadas`, no como
categorías cubiertas por el modelo.

## 8. Entregables pendientes

- Notebook de Model versionado.
- Comparación de algoritmos y ajuste de hiperparámetros.
- Métricas y justificación del modelo final.
- Modelo y pipeline serializados.
- Documentación del contrato de predicción.
- Confirmación de que la CLI funciona con el artefacto final.

## 9. Coordinación recomendada

El modelo puede mejorarse sin rehacer la CLI siempre que se conserve el contrato de
`src/vulnminer/predictor.py`. Si modifica el formato del artefacto, debe entregar en
el mismo commit el cambio del predictor y las pruebas correspondientes.

Después de integrar sus cambios, ejecutar:

```bash
python -m unittest discover -s tests -v
vulnminer scan . --standards owasp2025,api2023 --format json,html --output ./reportes
```
