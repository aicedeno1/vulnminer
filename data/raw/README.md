# data/raw/

| Archivo | Qué es | Lo genera |
|---|---|---|
| `inventario_a3.csv` | Un archivo candidato por fila (o un endpoint de VAmPI), tomado de las fuentes de `data/external/`: fuente, tema, categorías OWASP provisionales y etiqueta de origen. Con `estado = seleccionado`, el archivo entra al dataset v0 | `scripts/inventario_a3.py` |

Es la entrada de `scripts/construir_dataset_v0.py` y de `scripts/construir_tabla_cwe_owasp.py`. Los criterios de
selección están en [`../../docs/datos/seleccion_a3.md`](../../docs/datos/seleccion_a3.md).

Solo hace falta regenerarlo si cambian las fuentes del v0. Para reentrenar el modelo no se usa.
