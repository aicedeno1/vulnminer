# Algoritmos de la fase Model (tarea Z1)

Se comparan **tres algoritmos de clasificación supervisada**: regresión logística (punto de partida), **SVM lineal** y **Random Forest**. El enunciado pide al menos dos; los dos últimos son los que eligió el equipo y la regresión logística es la referencia contra la que se mide.

El SVM lineal se prueba en **dos variantes**: `LinearSVC`, que es el modelo que la CLI usa hoy (artefacto `0.2.0-evaluado`, `scripts/evaluar_modelos.py`), y `SVC(kernel="linear")` calibrado, que da probabilidades de verdad. Son el mismo algoritmo con distinta implementación.

```powershell
python -m unittest discover -s tests          # incluye tests/test_modelos.py y tests/test_evaluacion.py
```

Para volver a ejecutar la comparación: abrir `notebooks/04_model.ipynb` en Jupyter o VS Code y «Ejecutar todo» (un par de minutos).

Código: `src/vulnminer/modelos.py` (algoritmos, hiperparámetros y `construir_artefacto`), `src/vulnminer/predictor.py` (`puntuar`, la regla de decisión de la CLI) y `src/vulnminer/evaluacion.py` (métricas). Resultados: `notebooks/04_model.ipynb`.

## 1. Cómo se plantea el problema

| | |
|---|---|
| **Entrada** | solo `codigo` (el texto del fragmento, sin comentarios). No se usan `tema`, `cwe`, `fuente` ni `lenguaje`. |
| **Representación** | TF-IDF sobre «palabras» de código (se conservan puntos y símbolos: `os.system`, `verify`, `req.body`). Es provisional hasta el pipeline de la fase Modify (A13/A15). |
| **Salida** | **multietiqueta**: una puntuación por categoría (9: A01, A02, A04, A05, A07, API2, API3, API7, API8). |
| **Decisión** | una categoría se asigna si su puntuación es ≥ 0,5 (el umbral por defecto de la CLI). Un fragmento sin ninguna categoría es «no vulnerable». |
| **Esquema** | `OneVsRest`: un clasificador binario por categoría, para todos los algoritmos. El paso se llama `clasificador`, igual que en el artefacto de la CLI. |

**Qué es la «puntuación».** Con regresión logística, SVM calibrado y Random Forest es la probabilidad (`predict_proba`). `LinearSVC` no la tiene: la CLI usa la sigmoide de su margen, de modo que `≥ 0,5` equivale a «margen ≥ 0». **Es una confianza aproximada, no una probabilidad calibrada.** `puntuar` (en `predictor.py`, reexportada por `modelos.py`) es esa misma regla, y la usan la CLI, `scripts/evaluar_modelos.py` y el notebook para que todos midan igual.

**Por qué `OneVsRest` también con Random Forest.** `RandomForestClassifier` sabe trabajar con varias etiquetas, pero entonces `predict_proba` devuelve una *lista* de matrices (una por etiqueta), no una matriz `(n, categorías)`. La CLI (`Predictor`) espera la matriz. Con `OneVsRest` todos devuelven la misma forma y cualquiera se puede serializar (Z6) sin tocar la CLI. `tests/test_modelos.py` comprueba que el `Predictor` de la CLI decide igual que `puntuar` y que no asigna categorías sin positivos.

**Relación con lo que ya había.** La regresión logística es la misma configuración que el baseline `0.1.0` (`scripts/entrenar_modelo.py`), pero entrenada solo con `train`: ese baseline entrenó con las 619 filas, incluida `test`, y no se puede evaluar con honestidad. El notebook reconstruye el `LinearSVC` entrenado con train + validación y comprueba que da las mismas etiquetas que `models/vulnminer_baseline.joblib` en los 619 fragmentos. **No guarda ningún modelo**: `models/` no cambia hasta decidir el modelo final (Z4); para guardarlo, `construir_artefacto` arma el diccionario con las claves que pide la guía.

## 2. Los algoritmos

| Algoritmo | Cómo funciona (en breve) | Por qué encaja aquí | Límites |
|---|---|---|---|
| **Regresión logística** | Pondera cada término del TF-IDF y pasa la suma por una sigmoide: da una probabilidad. Penalización L2 para no depender de pocos términos. | Rápida, estable con pocos datos, y sus pesos se pueden leer (qué términos empujan hacia cada categoría). | Solo separa con un plano: no capta combinaciones de términos. |
| **SVM lineal** (`LinearSVC` y `SVC` calibrado) | Busca el plano que separa las clases con el mayor margen posible. | Los textos TF-IDF tienen muchas columnas y pocas filas, justo donde una SVM lineal suele funcionar bien. También es interpretable (pesos). | `LinearSVC` no da probabilidades (ver arriba). `SVC` las calibra con Platt (`probability=True`), más lento. Con `rbf` el modelo ya no es legible. |
| **Random Forest** | Muchos árboles de decisión entrenados con muestras al azar de filas y de términos; promedia sus votos. | Capta combinaciones («tiene `exec` y también `req.body`») sin que se las pidan; casi no necesita ajuste. | Con TF-IDF disperso suele rendir menos que los lineales, y tarda más (≈ 9 s frente a ≈ 0,2 s en entrenar y evaluar). |

## 3. Hiperparámetros usados

Están en `HIPERPARAMETROS` (`src/vulnminer/modelos.py`); `construir_pipeline(algoritmo, **cambios)` los reemplaza sin tocar los de referencia.

| Algoritmo | Hiperparámetro | Valor | Qué controla |
|---|---|---|---|
| Todos | `class_weight` | `balanced` | Pesa cada clase al revés de su frecuencia, porque las categorías están desbalanceadas (A05: 248 fragmentos; API3: 1). |
| Regresión logística | `C` | 1,0 | Inverso de la regularización: más bajo = modelo más simple. |
| | `max_iter` | 1000 | Iteraciones del optimizador (con menos no converge). |
| LinearSVC (el de la CLI) | `C` | 1,0 | Penalización por error de entrenamiento: más alto = margen más estrecho. |
| | `random_state` | 42 | Igual que `scripts/evaluar_modelos.py`. El resto, por defecto de scikit-learn 1.9 (pérdida `squared_hinge`, penalización L2, `max_iter` 1000). |
| SVM calibrado (`SVC`) | `kernel` | `linear` | Forma de la frontera. |
| | `C` | 1,0 | Igual que arriba. |
| | `probability` | `True` | Calibra probabilidades (Platt). |
| | `random_state` | 0 | Repetibilidad de la calibración. |
| Random Forest | `n_estimators` | 300 | Número de árboles. |
| | `max_depth` | `None` | Profundidad máxima (sin límite). |
| | `min_samples_leaf` | 1 | Mínimo de ejemplos por hoja. |
| | `max_features` | `sqrt` | Términos que mira cada árbol en cada corte. |
| | `random_state` | 0 | Repetibilidad. |
| TF-IDF | `lowercase`, `strip_accents`, `min_df` | `True`, `unicode`, 1 | Normalización y término mínimo. `token_pattern` conserva puntos, `$`, `:`, `/` y `-` dentro de la palabra. |

Todos son valores de partida razonables, **no ajustados**. El ajuste es la tarea Z3.

### Propuesta para Z3 (a confirmar cuando exista la partición definitiva, A9)

- **Procedimiento:** validación cruzada de 5 pliegues **agrupada por archivo** (`StratifiedGroupKFold`, como en el notebook) sobre `train` + `val`; `test` solo se mira al final.
- **Métrica para elegir:** F1 macro de las categorías evaluables, no la exactitud.
- **Rejillas:** TF-IDF (`ngram_range` 1–1 o 1–2, `min_df` 1 o 2, `sublinear_tf`) primero con el modelo rápido y luego fijo; regresión logística `C` ∈ {0,1; 1; 10; 100}; SVM `C` ∈ {0,1; 1; 10} (y `kernel` ∈ {`linear`, `rbf`} en el `SVC`); Random Forest `n_estimators` ∈ {200, 500}, `max_depth` ∈ {`None`, 20}, `min_samples_leaf` ∈ {1, 2, 5}, `max_features` ∈ {`sqrt`, `log2`}; y el umbral de decisión por categoría.
- **Con la partición:** reconstruirla no resuelve API3. Tiene 1 fragmento en todo el dataset y no hay forma de ponerlo en `train` y a la vez evaluarlo; hacen falta más ejemplos (casos controlados, A7).

## 4. Decisiones técnicas que conviene conocer

- **Una categoría sin ningún ejemplo positivo en el entrenamiento rompía la regla «margen ≥ 0» de `LinearSVC` (corregido).** `OneVsRest` le pone un predictor constante con margen 0 y `sigmoide(0) = 0,5` pasa el umbral, así que la asignaba a **todos** los fragmentos. Pasaba con API3 al entrenar solo con `train`: en validación se asignaba en 92 de 92 fragmentos y la precisión micro caía de 0,77 a 0,38 (el notebook lo muestra). `Predictor`, `scripts/evaluar_modelos.py` y el notebook usan ahora `puntuar` (en `predictor.py`), que le da puntuación 0, y hay pruebas. El modelo guardado nunca estuvo afectado: API3 tiene 1 ejemplo en train + validación.
- **`SVC(probability=True)` está obsoleto en scikit-learn 1.9 y se retira en la 1.11.** Hoy funciona (el notebook oculta el aviso). El reemplazo oficial es `CalibratedClassifierCV(SVC(), ensemble=False)`, pero con una categoría de un solo ejemplo positivo da `ValueError` (probado: con 1 positivo falla; con 4 y con 5 funciona), y API3 tiene 1. Hasta que existan casos controlados de API3 se queda `probability=True`; quien actualice scikit-learn debe fijar `scikit-learn<1.11` en `requirements.txt` o migrar.
- **Categorías sin ejemplos:** con regresión logística, SVM calibrado y Random Forest, `OneVsRest` las deja en probabilidad 0 sin fallar (probado en `tests/test_modelos.py`). No es que se aprenda nada: es que no hay con qué.
- **F1 macro:** solo cuentan las categorías con ≥ 10 ejemplos en todo el dataset (`clases_evaluables`). Es un criterio provisional hasta Z7. Es una de las razones por las que sus cifras no coinciden con las de `docs/informe/evaluacion_modelos.md`, que promedia las 9 categorías (API3 incluida, con F1 casi 0).

## 5. Qué dicen los resultados (avance)

Los números y su lectura están en `notebooks/04_model.ipynb` (sección 7); no se copian aquí para que no se desactualicen. En una línea: con el dataset v0 los tres modelos lineales empatan en la práctica (`LinearSVC`, el de la CLI, va por delante por poco, sin que se pueda afirmar que sea mejor) y Random Forest queda por debajo. **El límite lo ponen los datos**: casi no hay código no vulnerable, A07/API2 no generalizan a archivos nuevos, API3 no tiene ejemplos y quedan nombres que delatan la etiqueta.
