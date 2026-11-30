# docs/

Documentación de cada fase. Para empezar, lee [`GUIA_INICIO_Y_PENDIENTES_TECNICOS.md`](GUIA_INICIO_Y_PENDIENTES_TECNICOS.md).

## Guías y decisiones

| Archivo | Qué explica |
|---|---|
| `GUIA_INICIO_Y_PENDIENTES_TECNICOS.md` | Instalar, probar, reconstruir el modelo, usar la CLI y estado de la fase Model (Z1–Z7) |
| `dataset_v1.md` | **Dataset del modelo actual:** de dónde sale cada fuente, qué se descartó y por qué, cómo se reparte |
| `dataset_v0.md` | Primera versión del dataset (Bandit, VAmPI, KICS, CodeQL) y cómo se etiquetó |
| `fuentes.md` | Fuentes públicas revisadas: URL, commit y licencia |
| `seleccion_a3.md` | Criterios para elegir los archivos del v0 |
| `cwe_owasp.md` | Cómo se construyó la tabla CWE → OWASP |
| `model_algoritmos.md` | Algoritmos comparados y sus hiperparámetros |
| `diccionario_datos.md` | Columnas del **dataset v0** (`dataset_v0.csv`); se genera con `generar_diccionario_datos.py` |
| `diccionario_datos_v1.md` | Columnas del **dataset v1** (`dataset_v1.csv`); se genera con `generar_diccionario_datos_v1.py` |

## Tablas (CSV)

| Archivo | Qué es | Lo genera | Lo usa |
|---|---|---|---|
| `tabla_cwe_owasp.csv` | CWE → categoría OWASP 2025 / API 2023, con el estado «evaluada» o «no evaluada» | `scripts/construir_tabla_cwe_owasp.py` | La CLI (catálogo de categorías) y los scripts de dataset (etiquetas) |
| `tabla_temas_cwe_owasp.csv` | Temas del v0 contrastados con la tabla | el mismo | Documentación |
| `candidatos_codeql_por_cwe.csv` | Carpetas de CodeQL por CWE para ampliar el dataset | el mismo | Documentación |
| `diccionario_datos.csv` | El diccionario v0 en formato tabla | `scripts/generar_diccionario_datos.py` | `tests/test_diccionario.py` |
| `diccionario_datos_v1.csv` | El diccionario v1 en formato tabla | `scripts/generar_diccionario_datos_v1.py` | `tests/test_diccionario.py` |

**No edites a mano** `tabla_cwe_owasp.csv`, `diccionario_datos.*` ni `diccionario_datos_v1.*`: cambia el script y vuelve a generarlos.

[`informe/`](informe/) tiene el informe técnico y los resultados de los experimentos.
