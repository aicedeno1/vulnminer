# data/controlados/

Casos escritos por el equipo para categorías sin datos públicos suficientes. Cada archivo `.py` define una lista
`CASOS`; `scripts/construir_dataset_v1.py` los ejecuta como datos (no se importan desde la CLI) y los agrega al dataset con
`fuente = controlado`. Cada par queda en su propio grupo de partición.

| Archivo | Categoría | Contenido |
|---|---|---|
| `api4.py` | API4:2023 (consumo de recursos sin límite, CWE-770/400) | 40 pares vulnerable / corregido: 20 en Python y 20 en JavaScript |

## Agregar casos

1. Copia la forma de un caso de `api4.py`: `dict(lenguaje=..., cwe=..., vulnerable='''...''', corregido='''...''')`.
   La categoría OWASP no se escribe: sale del CWE a través de `docs/owasp/tabla_cwe_owasp.csv`. Puedes crear un archivo
   nuevo (`api3.py`, por ejemplo); el script lee todos los `*.py` de esta carpeta.
2. Escribe variantes realistas, con nombres neutros. Los identificadores que delatan la etiqueta (`bad_`, `vuln`,
   `unsafe`…) se borran al normalizar, pero no los pongas.
3. Reconstruye el dataset y vuelve a entrenar (ver [`../README.md`](../README.md) y [`../../models/README.md`](../../models/README.md)).

Advertencia: en el modelo 0.3.0, API4 sale casi entera de estos casos, así que su F1 en test mide sobre todo casos
sintéticos.
