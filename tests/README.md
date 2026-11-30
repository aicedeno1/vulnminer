# tests/

Pruebas con `unittest` (sin dependencias extra). Desde la raíz del repositorio:

```bash
python -m unittest discover -s tests -v
```

Tardan unos 15 segundos. Ninguna descarga nada ni necesita los datos crudos.

| Archivo | Qué comprueba |
|---|---|
| `test_modelos.py` | Los algoritmos entrenan; una categoría sin ejemplos nunca se asigna; **el contrato del artefacto con la CLI** (claves, umbrales por categoría, compuerta, explicación SHAP); que `models/vulnminer_baseline.joblib` cumple el contrato |
| `test_cli.py` | `vulnminer scan` de punta a punta con el modelo versionado (incluye la versión esperada, `0.3.0`); en el demo, el CWE del fragmento, el indicador estático, el resumen por categoría y que las 9 categorías evaluadas tengan hallazgo |
| `test_reglas.py` | Cada regla estática detecta el patrón inseguro y no su versión corregida |
| `test_formato_salida.py` | Los 13 campos mínimos de cada hallazgo, el resumen de consola, el HTML y el campo opcional `explicacion_tokens` |
| `test_localizacion.py` | La línea señalada por oclusión y la limpieza de comentarios línea a línea |
| `test_fragmentos.py` | Fragmentación, quitar comentarios y la normalización que borra nombres que delatan la etiqueta |
| `test_descubrimiento.py` | Qué carpetas cuentan como microservicio |
| `test_evaluacion.py` | Métricas multietiqueta (F1 macro, detección vulnerable / no vulnerable) |
| `test_diccionario.py` | `docs/datos/diccionario_datos.*` describe exactamente las columnas de `dataset_v0.csv`; `docs/datos/diccionario_datos_v1.*` describe las de `dataset_v1.csv` |

Si reentrenas y cambias la versión del modelo, actualiza la versión esperada en `test_cli.py`. Si cambias el formato del
artefacto, actualiza `src/vulnminer/predictor.py` y `test_modelos.py` en el mismo commit.
