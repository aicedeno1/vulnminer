# src/vulnminer/

Paquete Python de la CLI y del código compartido con el entrenamiento. Se instala con `python -m pip install -e .`, que
deja disponible el comando `vulnminer`.

## Módulos

| Módulo | Qué hace | Lo usan |
|---|---|---|
| `__main__.py` | La CLI: `vulnminer scan` (argumentos, recorrido de archivos, armado de cada hallazgo) | CLI |
| `descubrimiento.py` | Qué carpetas son microservicios y qué archivos se analizan | CLI |
| `fragmentos.py` | Corta el código en fragmentos, quita comentarios y normaliza el texto (`normalizar_codigo`: borra nombres que delatan la etiqueta) | **CLI y dataset y modelo** |
| `predictor.py` | Carga el `.joblib` y aplica la regla de predicción (compuerta + umbral por categoría); explica con oclusión por líneas, SHAP por tokens o LIME | CLI, scripts de evaluación |
| `modelos.py` | Pipelines de entrenamiento (TF-IDF + OneVsRest con LR, LinearSVC, SVM calibrado o Random Forest), hiperparámetros y armado del artefacto | Scripts y notebooks |
| `evaluacion.py` | Métricas multietiqueta | Scripts y notebooks |
| `catalogo.py` | Lee las categorías OWASP de `docs/owasp/tabla_cwe_owasp.csv` | CLI |
| `hallazgos.py` | CWE de la categoría (respaldo), severidad, descripción y recomendación por categoría (reglas fijas, sin modelo) | CLI |
| `reglas.py` | Análisis estático complementario (RF04): patrones inseguros conocidos como evidencia de cada hallazgo; no asignan categorías | CLI, notebook 03 |
| `reportes.py` | Resumen de consola y reporte HTML | CLI |
| `cambios.py` | Modo PR: lee la lista de `--changed-files` y elige, de lo descubierto, solo los archivos que cambió el PR | CLI |
| `politica.py` | Política de bloqueo: lee y valida `vulnminer-politica.json` (`--policy`) y decide qué hallazgos son *bloqueantes* y cambian el código de salida a 1 (más confianza si ninguna regla estática los respalda) | CLI |

## Si cambias algo que afecta al modelo

- **`fragmentos.py` define cómo ve el modelo el código.** Si cambias la limpieza o `normalizar_codigo`, el modelo
  guardado deja de corresponder a lo que hace la CLI: reconstruye el dataset y reentrena. `normalizar_codigo` tiene que
  seguir siendo una función de nivel de módulo, porque el `.joblib` la referencia por nombre.
- **`predictor.py` es el contrato con el artefacto.** Si cambias las claves del `.joblib`, actualiza `predictor.py` y
  `tests/test_modelos.py` en el mismo commit. Ver [`../../models/README.md`](../../models/README.md).

Las carpetas `features/` y `reports/` están vacías (ver su README).
