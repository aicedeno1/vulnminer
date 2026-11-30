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

Es la versión `0.3.0`: regresión logística (C = 10) en `OneVsRestClassifier` sobre TF-IDF de palabras
(1-2) y caracteres (3-5), con una compuerta binaria vulnerable / no vulnerable y un umbral por
categoría ajustado en validación. Se entrenó con train + val del dataset v1 (1625 registros). Para
reconstruirlo desde los datos crudos (semilla 0 en todo):

```bash
python scripts/construir_dataset_v1.py --datos <carpeta con python/ y javascript/>
python scripts/validar_dataset_v1.py
python scripts/ajustar_modelo.py      # Z3/Z5: CV agrupada en train, compuerta y umbrales en val
python scripts/evaluar_modelos.py     # Z4/Z6: test una sola vez y artefacto 0.3.0
```

Los CSV crudos (`data/python`, `data/javascript`, `data/dataset_files`, `data/vul4j_*`) no se versionan
porque superan el límite de GitHub; están en `.gitignore`. El dataset procesado
(`data/processed/dataset_v1.csv`) sí está versionado, así que los dos últimos scripts funcionan sin
los crudos. Detalle del dataset en `docs/datos/dataset_v1.md`.

> **No uses `python scripts/entrenar_modelo.py` para esto:** guarda en la misma ruta la regresión
> logística `0.1.0` del dataset v0 y pisaría el modelo; además `tests/test_cli.py` espera la
> versión `0.3.0`.

Claves del artefacto: las del contrato (`pipeline`, `binarizador`, `version`, `categorias`,
`registros_entrenamiento`, `columnas_entrada`) y las opcionales `umbrales`, `compuerta`,
`umbral_compuerta` y `media_tfidf` (para la explicación SHAP). Un artefacto sin las opcionales
(como el `0.2.0`) sigue funcionando igual que antes.

Categorías evaluadas:

```text
A01:2025, A02:2025, A04:2025, A05:2025, A07:2025,
API2:2023, API4:2023, API7:2023, API8:2023
```

API3:2023 pasa a «no evaluada (sin datos)»: el dataset v0 tenía un solo ejemplo y las fuentes nuevas
no aportan más.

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

Un umbral mayor produce menos hallazgos y exige mayor confianza del modelo. Desde el modelo
`0.3.0`, `--threshold` se suma como desplazamiento al umbral ajustado de cada categoría: con el valor
por defecto (0.5) se usan los umbrales ajustados.

Cada hallazgo trae un campo opcional `explicacion_tokens` con los tokens que más empujaron la
predicción (SHAP lineal, instantáneo). Con `--explain lime` se calcula con LIME en su lugar; es unas
150 veces más lento y necesita `pip install lime` (o `pip install -e .[explicabilidad]`):

```bash
vulnminer scan . --format json,html --explain lime --output ./reportes
```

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

## 7. Estado del modelo (fase Model, Z1–Z7)

Resultados completos en `docs/modelo/ajuste_modelo.md`, `docs/modelo/evaluacion_modelos.md` y en
los notebooks `04b_model_v1.ipynb` (Z3–Z7) y `05_explicabilidad.ipynb` (SHAP y LIME). El notebook
`04_model.ipynb` queda como registro del dataset v0 y del modelo `0.2.0`.

### Z1 — Algoritmos e hiperparámetros — hecho

`docs/modelo/model_algoritmos.md`: regresión logística, LinearSVC, SVM con calibración de Platt
(`CalibratedClassifierCV`, sustituye a `SVC(probability=True)`) y Random Forest.

### Z2 — Notebook de Model — hecho

`notebooks/04_model.ipynb` (dataset v0) y `notebooks/04b_model_v1.ipynb` (dataset v1).

### Z3 — Partición y ajuste — hecho

Dataset v1: 1919 fragmentos (train 1337 · val 288 · test 294), partición agrupada por proyecto o
archivo, con los casi duplicados (coseno ≥ 0,90) en el mismo grupo y 40 % de no vulnerables en cada
partición. Grilla de representaciones y algoritmos con `StratifiedGroupKFold` de 5 pliegues solo
en train; puntaje = media de F1 macro y F1 «no vulnerable». Semilla 0; Python 3.14.7,
scikit-learn 1.8.0.

### Z4 — Comparación y selección — hecho

En test (cada algoritmo entrenado en train con su umbral ajustado en val):

| Modelo | Puntaje | F1 macro | F1 no vulnerable | Brier |
|---|---|---|---|---|
| Regresión logística (C = 10) | 0,587 | 0,453 | 0,721 | 0,042 |
| LinearSVC (C = 0,1) | 0,578 | 0,414 | 0,741 | 0,124 |
| SVM calibrado (C = 0,1) | 0,552 | 0,392 | 0,713 | 0,048 |
| Random Forest | 0,547 | 0,354 | 0,739 | 0,049 |

Se eligió regresión logística porque da probabilidades calibradas y sus pesos se leen directamente
(SHAP lineal exacto). En la validación cruzada, las diferencias entre algoritmos estaban dentro del
desvío entre pliegues.

### Z5 — Etiquetas y confianza — hecho

Una compuerta binaria decide si el fragmento es vulnerable (umbral 0,5) y, si lo es, se asigna
cada categoría cuya probabilidad supera su umbral ajustado en val. `confianza_modelo` es la mayor
probabilidad de categoría, que en este modelo es una probabilidad real (Brier medio en test 0,040).
`estado_verificacion` aplica la variante B, acordada con Stefany el 2026-11-30 (`hallazgos.estado`): queda
`pendiente de revisión (evidencia insuficiente)` si el modelo duda (compuerta < 0,7 o una categoría a menos de 0,15
de su umbral) **y** ninguna regla estática de su categoría lo confirma; si no, `potencial (requiere verificación)`.
En el demo deja pendientes 2 de 7 errores y ningún acierto. Pruebas: `tests/test_estado.py`.

### Z6 — Serialización y contrato — hecho

Ver la sección 4. Pruebas: `tests/test_modelos.py` (umbrales, compuerta, SHAP) y
`tests/test_formato_salida.py` (13 campos y campo opcional de explicación).

### Z7 — Alcance de categorías — hecho

Las 9 categorías evaluadas tienen soporte en val y test. A07, API2 y API7 quedan evaluadas, pero con
desempeño bajo declarado (F1 en test 0,24, 0,22 y 0,17). API4 sale sobre todo de 40 pares de casos
controlados (`data/controlados/api4.py`).

### Resultado final en test (modelo 0.3.0, train + val)

- F1 macro 0,484 · F1 «no vulnerable» 0,744 · F1 «vulnerable» 0,746 · Brier 0,040.
- Detección: 11 de 120 no vulnerables reciben alguna categoría (9 %); 64 de 174 vulnerables no
  reciben ninguna (recall 0,63).
- Frente al `0.2.0` en el mismo test, el F1 de «no vulnerable» pasa de 0,528 a 0,744. En F1 macro de
  las 8 categorías comunes el `0.2.0` queda algo por encima (0,515 frente a 0,492), pero tiene
  ventaja: entrenó con filas del v0 que ahora están en test.

### Prueba con la CLI (27 de noviembre de 2026)

| Proyecto | Fragmentos | Hallazgos con 0.2.0 | Hallazgos con 0.3.0 |
|---|---|---|---|
| `samples/demo_microservices` | 7 | 4 (3 A02/API8 falsos y el A05 real) | 2 (el A05 real con 0,73 y un A05 dudoso con 0,39) |
| Código propio de vulnminer (`src` y `scripts` como dos servicios, sin vulnerabilidades) | 274 | 44 (16 %) | 16 (5,8 %), 13 de ellos con confianza < 0,5 |

Ejecutar vulnminer en la raíz de este repositorio analiza solo el demo, porque la CLI solo recorre
microservicios.

### Limitaciones conocidas (notebook 05)

- **Memorización:** en 7 de 9 categorías, la mayoría de los 10 tokens con más peso salen de 1 o 2
  proyectos. `hgfedcba` es el token n.º 1 de A07/API2. A02/API8 aprenden el Dockerfile de ejemplo
  de KICS (`alpine:2.6`, `npm install`) y API7 las pruebas de CodeQL (`user_input`).
- **Docstrings:** la limpieza quita `#` y `//` pero no los docstrings de Python. Varios falsos
  positivos (en el notebook 05 y en el código propio) se explican por palabras de docstrings.
- **Recall:** se priorizó no marcar código normal; el 37 % de los vulnerables de test pasa sin categoría.

## 8. Entregables que aún faltan

- Reducir la memorización (propuestas del notebook 05; requieren reentrenar y decidir con val):
  enmascarar literales que parecen credenciales y limitar las filas por archivo de KICS y CodeQL.
- Quitar docstrings en la limpieza (cambia la CLI; decidir con Stefany).

## 9. Coordinación recomendada

El modelo puede mejorarse sin rehacer la CLI siempre que se conserve el contrato de
`src/vulnminer/predictor.py`. Si modifica el formato del artefacto, debe entregar en
el mismo commit el cambio del predictor y las pruebas correspondientes.

Después de integrar sus cambios, ejecutar:

```bash
python -m unittest discover -s tests -v
vulnminer scan . --standards owasp2025,api2023 --format json,html --output ./reportes
```
