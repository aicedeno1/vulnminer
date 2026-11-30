# docs/datos/

Todo lo que explica de dónde salen los datos y qué significa cada columna de los datasets.

| Archivo | Qué explica | Lo genera |
|---|---|---|
| `dataset_v1.md` | **Dataset del modelo actual:** de dónde sale cada fuente, qué se descartó y por qué, cómo se reparte | A mano |
| `dataset_v0.md` | Primera versión del dataset (Bandit, VAmPI, KICS, CodeQL) y cómo se etiquetó | A mano |
| `fuentes.md` | Fuentes públicas revisadas: URL, commit y licencia | A mano |
| `seleccion_a3.md` | Criterios para elegir los archivos del v0 | A mano |
| `diccionario_datos_v1.md` / `.csv` | Columnas del **dataset v1** (`data/processed/dataset_v1.csv`) y cuáles no deben usarse como entrada del modelo | `scripts/generar_diccionario_datos_v1.py` |
| `diccionario_datos.md` / `.csv` | Columnas del **dataset v0** (`data/processed/dataset_v0.csv`) | `scripts/generar_diccionario_datos.py` |

Los `.csv` de los diccionarios los usa `tests/test_diccionario.py`. **No edites a mano** los diccionarios: cambia el
script y vuelve a generarlos (el script falla si el diccionario y el dataset no coinciden).
