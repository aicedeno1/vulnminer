# notebooks/

Un notebook por fase SEMMA. Ábrelos desde la raíz del repositorio o desde esta carpeta (detectan la raíz solos) con
Jupyter o VS Code y usa «Ejecutar todo». Necesitan las dependencias de `requirements.txt`.

| Notebook | Fase | Qué hace | ¿Entrena? |
|---|---|---|---|
| `01_sample.ipynb` | Sample | Fuentes y licencias, selección de fragmentos, qué se registra de cada uno, condiciones mínimas (≥ 500, ≥ 100 no vulnerables), tabla CWE–OWASP, partición por grupos sin filtraciones y justificación del muestreo | No: lee el CSV y `dataset_v1_resumen.json` |
| `03_modify.ipynb` | Modify | Limpieza, normalización (etiquetas y código), tokenización, indicadores estáticos complementarios (RF04), **matriz de características** TF-IDF del modelo, tratamiento del desbalance, independencia de los conjuntos y justificación de las transformaciones | No: usa el pipeline de `models/vulnminer_baseline.joblib` |
| `02_explore.ipynb` | Explore | Dataset v1: registros por categoría y partición, vulnerables / no vulnerables, lenguajes, longitud, estructuras, patrones, duplicados, faltantes, consistencia CWE → OWASP, desbalance; las 5 visualizaciones mínimas y conclusiones | No: solo lee el CSV |
| `06_assess.ipynb` | Assess | Modelo 0.3.0 en test: métricas multietiqueta, comparación de algoritmos, matrices de confusión (detección, por categoría y entre categorías), falsos positivos y negativos, desempeño por lenguaje y fuente, sobreajuste, pruebas de la CLI y conclusiones | No: usa `models/vulnminer_baseline.joblib` |
| `04_model.ipynb` | Model (dataset v0) | Compara regresión logística, SVM y Random Forest con el dataset v0 y el modelo 0.2.0. Registro histórico | Sí, en memoria (no toca `models/`) |
| `04b_model_v1.ipynb` | Model (dataset v1) | Presenta Z3–Z7: grilla de representaciones y algoritmos, compuerta, umbrales, test y comparación con 0.2.0 | No: lee `docs/informe/ajuste_modelo.json` y `evaluacion_modelos.json` |
| `05_explicabilidad.ipynb` | Model | SHAP global por categoría (¿qué tokens memoriza?), LIME en aciertos, falsos positivos y falsos negativos de test, y comparación con la oclusión de la CLI | No: usa `models/vulnminer_baseline.joblib` |

Después de reentrenar (ver [`../models/README.md`](../models/README.md)), vuelve a ejecutar `04b` y `05` para actualizar
sus tablas.

`05_explicabilidad.ipynb` necesita además `shap` y `lime` (`pip install -e .[explicabilidad]`). Tarda unos minutos por
LIME.
