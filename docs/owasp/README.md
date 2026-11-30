# docs/owasp/

Relación entre CWE y las categorías de OWASP Top 10:2025 y OWASP API Security Top 10:2023.

| Archivo | Qué es | Lo genera | Lo usa |
|---|---|---|---|
| `cwe_owasp.md` | Cómo se construyó la tabla y las decisiones del equipo | A mano | Documentación |
| `tabla_cwe_owasp.csv` | CWE → categoría, con el estado «evaluada» o «no evaluada» de cada una de las 20 categorías | `scripts/construir_tabla_cwe_owasp.py` | **La CLI** (`src/vulnminer/catalogo.py`) y los scripts de dataset (etiquetas) |
| `tabla_temas_cwe_owasp.csv` | Temas del dataset v0 contrastados con la tabla | el mismo | Documentación y `scripts/construir_dataset_v0.py` |
| `candidatos_codeql_por_cwe.csv` | Carpetas de CodeQL por CWE para ampliar el dataset | el mismo | Documentación |

**No muevas ni edites a mano** `tabla_cwe_owasp.csv`: la CLI la carga desde esta ruta. Si cambia, vuelve a generarla
con el script.
