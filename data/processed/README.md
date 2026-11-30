# data/processed/

Datasets listos para entrenar. **Un registro = un fragmento de código** (una función o un bloque de sentencias), ya
sin comentarios.

| Archivo | Qué es | Lo genera |
|---|---|---|
| `dataset_v1.csv` | **El dataset del modelo actual (0.3.0).** 1919 fragmentos (787 no vulnerables), con la columna `particion` = `train` / `val` / `test` | `scripts/construir_dataset_v1.py` |
| `dataset_v1_resumen.json` | Cuántas filas entraron y se descartaron en cada paso, y por qué | el mismo script |
| `dataset_v0.csv` | Primera versión (619 fragmentos de Bandit, VAmPI, KICS y CodeQL). El v1 toma sus filas de confianza alta | `scripts/construir_dataset_v0.py` |
| `dataset_v0_descartes.csv`, `dataset_v0_dudosos.csv` | Lo que el v0 dejó fuera o marcó para revisar | el mismo script |

## Columnas que importan para entrenar

- `codigo`: el texto del fragmento (la entrada del modelo).
- `owasp_2025` y `api_2023`: las categorías, separadas por `;`. Vacías = no vulnerable.
- `particion`: `train`, `val` o `test`. **No muevas filas entre particiones.** El reparto es por grupos (`grupo_particion`)
  para que un mismo proyecto o archivo, y sus casi duplicados, no queden a la vez en train y en test.
- `fuente`, `proyecto_origen`, `confianza_etiqueta`: de dónde sale cada fila (útil para analizar errores).

El significado de todas las columnas está en [`../../docs/datos/diccionario_datos.md`](../../docs/datos/diccionario_datos.md) (v0) y
[`../../docs/datos/diccionario_datos_v1.md`](../../docs/datos/diccionario_datos_v1.md) (v1).

## Uso

```python
import pandas as pd
datos = pd.read_csv("data/processed/dataset_v1.csv", keep_default_na=False)  # keep_default_na: "" no es NaN
train = datos[datos.particion == "train"]
```

La partición `test` se usa **una sola vez**, en `scripts/evaluar_modelos.py`. Para elegir hiperparámetros o umbrales usa
train (validación cruzada) y val.
