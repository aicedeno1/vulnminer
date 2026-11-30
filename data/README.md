# data/

Datos del proyecto, desde las fuentes públicas hasta el dataset con el que se entrena el modelo.

| Carpeta | Qué hay | ¿En git? |
|---|---|---|
| [`processed/`](processed/) | Los datasets listos para entrenar (`dataset_v0.csv`, `dataset_v1.csv`) | Sí |
| [`controlados/`](controlados/) | Casos escritos por el equipo (API4) que entran al dataset v1 | Sí |
| [`raw/`](raw/) | Inventario de archivos candidatos del dataset v0 | Sí |
| [`external/`](external/) | Clones de Bandit, VAmPI, KICS y CodeQL (fuentes del v0) | No: se descargan con un script |
| [`interim/`](interim/) | Vacía (reservada para datos intermedios) | — |
| `python/`, `javascript/` | CSV crudos de CVEfixes y CrossVul (fuentes del v1) | **No**: pesan cientos de MB |

## Flujo de los datos

```text
dataset v0:  external/ (scripts/descargar_fuentes.py)
               └─ raw/inventario_a3.csv (scripts/inventario_a3.py)
                    └─ processed/dataset_v0.csv (scripts/construir_dataset_v0.py)

dataset v1:  processed/dataset_v0.csv (filas de confianza alta)
           + python/ y javascript/ (CSV crudos de CVEfixes y CrossVul)
           + controlados/api4.py
           + paquetes npm instalados (código común no vulnerable)
               └─ processed/dataset_v1.csv (scripts/construir_dataset_v1.py)
```

## Para reentrenar el modelo no hacen falta los crudos

`processed/dataset_v1.csv` está versionado y es lo único que leen `scripts/ajustar_modelo.py` y
`scripts/evaluar_modelos.py`. Ver [`../models/README.md`](../models/README.md).

## Si quieres reconstruir el dataset v1 desde cero

1. Consigue los CSV crudos y ponlos con estos nombres (o en otra carpeta que pasarás con `--datos`):

   | Archivo | Fuente | Columnas que se usan |
   |---|---|---|
   | `python/data_Python.csv` | Extracto a nivel de método de CVEfixes (Bhandari et al., 2021), CC BY 4.0 | `vul_code`, `patch`, `method_name`, `file_name`, `repo_url`, `cve_id`, `cwe_id` |
   | `javascript/data_JavaScript.csv` | El mismo extracto de CVEfixes, JavaScript (≈ 200 MB) | las mismas |
   | `python/final_expanded_python_dataset_5124.csv` | CrossVul (Nikitopoulos et al., 2021), réplica en Hugging Face `hitoshura25/crossvul`, commit `46d6ee9e505c09ca8b5655e7b9c28acde6c7f352`, CC BY 4.0 | `vulnerable_code`, `fixed_code`, `label`, `language`, `cwe_id`, `source` (solo filas `source = crossvul`) |

2. Instala globalmente los paquetes npm de los que sale el código común no vulnerable, con las versiones del
   dataset publicado (están en la columna `commit` de las filas `fuente = libreria`):

   ```bash
   npm install -g axios@1.18.0 body-parser@2.2.2 compression@1.8.1 cors@2.8.6 express@5.2.1 finalhandler@2.1.1 jsonwebtoken@9.0.3 morgan@1.11.0 pg@8.22.0 qs@6.15.3 router@2.2.0 send@1.2.1 serve-static@2.2.1 undici@8.7.0 ws@8.21.0
   ```

   Con otras versiones el script funciona, pero el dataset sale distinto.

3. Construye y valida:

   ```bash
   python scripts/construir_dataset_v1.py --datos data
   python scripts/validar_dataset_v1.py
   ```

   Es determinista. El muestreo y la búsqueda local de la partición usan la semilla 0. El punto de partida de la
   partición es la mejor de las semillas 0–49 de `StratifiedGroupKFold`; en el dataset publicado salió la 17. Con las
   mismas entradas, `processed/dataset_v1_resumen.json` debe salir igual al versionado: 1919 filas (train 1337, val 288,
   test 294) y `semilla_particion` 17.

Las decisiones de limpieza (por qué se descarta cada cosa) están en [`../docs/datos/dataset_v1.md`](../docs/datos/dataset_v1.md).
