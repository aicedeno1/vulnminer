# data/interim/

Vacía. Estaba reservada para datos intermedios entre la limpieza y el dataset final, pero los scripts de
construcción (`scripts/construir_dataset_v0.py` y `scripts/construir_dataset_v1.py`) hacen la limpieza en memoria y
escriben directamente en [`../processed/`](../processed/). Nada lee ni escribe aquí.
