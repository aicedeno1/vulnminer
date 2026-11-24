# vulnminer

Minería de datos para clasificar vulnerabilidades en arquitecturas de microservicios según
OWASP Top 10:2025 y OWASP API Security Top 10:2023.

Laboratorio 1 · Desarrollo de Software Seguro · ESPE. Metodología SEMMA.
Avance: martes 24-nov-2026 · Entrega y demo: jueves 26-nov-2026.

> El nombre `vulnminer` es el referencial del enunciado; se puede cambiar (tarea S1).
> Instalación y uso de la CLI: pendiente (tarea S8).

## Instalación y uso de la CLI

Instala las dependencias del proyecto:

```bash
python -m pip install -r requirements.txt
```

Desde la raíz del repositorio, ejecuta un análisis inicial:

```bash
PYTHONPATH=src python -m vulnminer scan . \
  --standards owasp2025,api2023 \
  --format json \
  --output ./reportes
```

La orden descubre archivos Python, JavaScript/TypeScript y configuraciones soportadas, reutiliza la misma
fragmentación del dataset y genera `reportes/reporte.json`. En esta primera versión los fragmentos se reportan
como evidencia de prueba con estado `pendiente de revisión`; la predicción real se conectará cuando exista el
modelo serializado del equipo de Model.

## Estructura

| Carpeta | Contenido | Fase / responsable |
|---|---|---|
| `data/external/` | Fuentes públicas descargadas (no van a git) | Sample · Andrés |
| `data/raw/` | Fragmentos seleccionados, antes de limpiar | Sample · Andrés |
| `data/interim/` | Datos limpios, antes de transformar | Modify · Andrés |
| `data/processed/` | Dataset final, particiones train/val/test y matriz de características | Sample/Modify · Andrés |
| `docs/` | Fuentes, diccionario de datos, tabla CWE–OWASP, justificación del muestreo | Sample · Andrés |
| `docs/informe/` | Informe técnico | Stefany |
| `notebooks/` | Un notebook por fase SEMMA | Andrés (Explore, Assess) · Zaith (Model) |
| `src/vulnminer/features/` | Extracción de características (la usan los notebooks **y** la CLI) | Modify · Andrés |
| `src/vulnminer/` | CLI, descubrimiento de microservicios, catálogo OWASP, hallazgos | Stefany |
| `src/vulnminer/reports/` | Reportes JSON y HTML | Stefany |
| `models/` | Modelo y pipeline serializados | Model · Zaith |
| `reportes/` | Salida de ejemplo de la CLI | Stefany |
| `samples/` | Proyectos de microservicios de prueba, no usados en el entrenamiento | Assess · Andrés |
| `tests/` | Pruebas | Todos |

## Reproducir la fase Sample (A2 y A3)

```powershell
python scripts/descargar_fuentes.py   # fuentes públicas en data/external/ (commits fijados, no van a git)
python scripts/inventario_a3.py       # data/raw/inventario_a3.csv + resumen
```

```powershell
python scripts/construir_dataset_v0.py   # A4: data/processed/dataset_v0.csv (619 fragmentos) + dudosos + descartes
python scripts/validar_dataset_v0.py     # integridad, similitud entre particiones y prueba de humo
python -m unittest discover -s tests     # pruebas de src/vulnminer/fragmentos.py
python scripts/construir_tabla_cwe_owasp.py   # A5: docs/tabla_cwe_owasp.csv (20 categorías) + contraste con el dataset
```

`docs/cwe_owasp.md` explica la tabla CWE–OWASP y las decisiones que quedan abiertas para el equipo.

```powershell
python scripts/generar_diccionario_datos.py   # A6: docs/diccionario_datos.md y .csv (falla si el CSV y el diccionario no coinciden)
```

`docs/diccionario_datos.md` describe cada columna de `dataset_v0.csv` y cuáles NO deben usarse como entrada del modelo.

Detalle en `docs/fuentes.md` (fuentes y licencias), `docs/seleccion_a3.md` (qué se seleccionó y qué falta) y
`docs/dataset_v0.md` (el dataset, sus columnas y sus límites). `src/vulnminer/fragmentos.py` corta y limpia el código y
**lo deben usar tanto el dataset como la CLI**.

## Acuerdos del equipo (E1 y E2)

- Un registro del dataset = un fragmento de código, representado con TF-IDF.
- Categorías evaluadas: A01, A02, A04, A05, A07 (Top 10:2025) y API2, API3, API7, API8 (API 2023).
  Las demás se declaran «no evaluadas». Detalle en el Excel de reparto, pestaña Categorías.
- Lenguajes: Python y JavaScript, más archivos de configuración (Dockerfile, docker-compose.yml, YAML, dependencias).
- El componente central es un modelo entrenado (sin LLM). Las reglas estáticas solo complementan.
