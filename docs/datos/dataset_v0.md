# Dataset v0 (tarea A4 · fase Sample)

Primera versión etiquetada, hecha solo con fuentes públicas (sin casos controlados todavía). Un registro = un fragmento de código (acuerdo E2).

```powershell
python scripts/construir_dataset_v0.py    # escribe data/processed/dataset_v0*.csv
python scripts/validar_dataset_v0.py      # integridad, similitud entre particiones y prueba de humo
python -m unittest discover -s tests      # 20 pruebas de src/vulnminer/fragmentos.py
```

## Archivos

| Archivo | Filas | Qué es |
|---|---|---|
| `data/processed/dataset_v0.csv` | **619** | Solo etiquetas de confianza **alta**. Es el que se entrena. |
| `data/processed/dataset_v0_dudosos.csv` | 295 | Confianza **media**: no vulnerables «sin marca» dentro de archivos de CodeQL (284), versiones seguras de VAmPI (3) y de Bandit (8). **No usar sin revisar** (ver sección 4). |
| `data/processed/dataset_v0_descartes.csv` | 449 | Todo lo que se descartó y por qué (auditoría). |

## Cifras de `dataset_v0.csv`

| | No vulnerable | Vulnerable | Total |
|---|---|---|---|
| **Total** | **88** | 531 | 619 |
| entrenamiento / validación / prueba (provisional) | 63 / 14 / 11 | 367 / 78 / 86 | 430 / 92 / 97 |
| CodeQL | 56 | 480 | 536 |
| KICS | 28 | 40 | 68 |
| Bandit | 4 | 6 | 10 |
| VAmPI | 0 | 5 | 5 |
| Python | 18 | 121 | 139 |
| JavaScript | 42 | 355 | 397 |
| TypeScript | 0 | 15 | 15 |
| Dockerfile | 16 | 23 | 39 |
| docker-compose | 12 | 17 | 29 |

Fragmentos vulnerables por categoría (uno puede llevar dos, una de cada estándar):

| Categoría | Fragmentos | train / val / test | Lenguajes |
|---|---|---|---|
| A01:2025 | 139 | 106 / 23 / 10 | JS 93 · Python 46 |
| A02:2025 y API8:2023 | 52 cada una | 39 / 7 / 6 | Docker 40 · JS 7 · Python 5 |
| A04:2025 | 62 | 48 / 10 / 4 | Python 34 · JS 28 |
| A05:2025 | 248 | 148 / 35 / 65 | JS 216 · Python 32 |
| A07:2025 y API2:2023 | 29 cada una | 26 / 2 / 1 | JS 26 · Python 3 |
| API7:2023 | 43 | 32 / 9 / 2 | Python 23 · JS 20 |
| **API3:2023** | **1** | 0 / 1 / 0 | Python 1 |

Longitud del código (líneas, sin comentarios): mediana 6, percentil 90 = 16, máximo 60.

**Meta del PDF (≥500 registros, ≥100 no vulnerables): 619 registros, pero solo 88 no vulnerables. NO se cumple todavía.** Los 100 se alcanzan con los casos controlados seguros (`docs/datos/seleccion_a3.md`, sección 4).

## Columnas (resumen; el diccionario completo está en `docs/datos/diccionario_datos.md`)

`id` · `fuente` · `url_fuente` · `commit` · `licencia` · `tipo_origen` · `ruta_original` · `linea_inicio` · `linea_fin` (procedencia, para trazabilidad) · `proyecto_origen` · `grupo_particion` (= fuente + archivo) · `particion_v0` (train/val/test, **provisional**) · `lenguaje` · **`vulnerable`** (1/0) · `tema` · `cwe` · `cwe_origen` · **`owasp_2025`** · **`api_2023`** (multietiqueta, separadas por `;`) · `confianza_etiqueta` · `metodo_etiqueta` · `par_id` (une la versión vulnerable y la segura de una misma función de VAmPI) · `n_lineas` · `hash_codigo` · `nombre_delata_etiqueta` · **`codigo`** (con comentarios quitados).

- Un fragmento **no vulnerable** no lleva categorías (equivale a «ninguna»). `tema` indica qué patrón implementa de forma segura (p. ej. `path_traversal`).
- `cwe` sale de la carpeta de CodeQL o del `metadata.json` de KICS (`cwe_origen = fuente`); en Bandit y VAmPI lo propone A5 (`cwe_origen = propuesto_a5`, ver `docs/owasp/cwe_owasp.md`). Los fragmentos de `debug_activo` llevan `CWE-215;CWE-489`.
- Las categorías de los fragmentos vulnerables son **provisionales** (pestaña «Categorías» del Excel), no vienen de una tabla CWE–OWASP validada.

## Cómo se etiquetó

| Fuente | Regla | Confianza |
|---|---|---|
| KICS | archivo `positive*` = vulnerable, `negative*` = seguro (solo consultas elegidas) | alta |
| CodeQL, Bandit | marca de la propia fuente dentro del fragmento: `$ Alert`, `BAD`, `NOT OK` → vulnerable; `GOOD`, `OK`, `okay` → seguro | alta |
| VAmPI | cada `if vuln:` / `else` se reescribe como dos versiones de la **misma** función (el vulnerable va aquí y el seguro, a dudosos); más 2 puntos sueltos (`debug=True`, `SECRET_KEY='random'`) verificados leyendo el código | alta (vulnerables) |
| CodeQL sin marca | fragmento de un archivo que sí tiene marcas, pero él no: «la consulta no lo marca» | media → `dudosos` |

Se descartaron: fragmentos con marcas ambiguas (`MISSING` / `SPURIOUS`, que son falsos negativos o positivos reconocidos por la herramienta), los que siguen mezclando alerta y seguro después de partirlos por líneas en blanco, archivos sin ninguna marca, fragmentos de una sola línea, duplicados exactos y el mismo código con etiquetas contradictorias.

## 3. Cómo se cortan los fragmentos

`src/vulnminer/fragmentos.py`: una función o método, o un grupo de sentencias sin línea en blanco entre ellas (≤60 líneas; los más largos se parten por líneas en blanco). Los Dockerfile y docker-compose son un fragmento. **La CLI (S6) debe usar este mismo módulo**, para que los fragmentos del proyecto analizado tengan el mismo tamaño y forma que los del entrenamiento.

También quita los comentarios del código, porque en las fuentes **la etiqueta viaja escrita en los comentarios** (`# $ Alert`, `# GOOD`, `# bad`). Es una versión provisional de la limpieza (A12/A13): maneja cadenas, plantillas con `${}`, literales de regex y JSX, pero no es un analizador completo de JavaScript.

## 4. Lo que todavía está mal (y qué hereda cada tarea)

1. **Casi no hay ejemplos «no vulnerables»: 88 contra 531.** La prueba de humo (regresión logística con TF-IDF) saca F1 = 0,94 en prueba, pero eso **no significa nada**: decir siempre «vulnerable» ya acierta el 89 %. Sin ponderar detecta 0 de 11 no vulnerables; ponderando por clase, 5 de 11. Para A16 hay que usar F1 macro y métricas por clase, no la exactitud ni el F1 de la clase vulnerable. *(A7: casos seguros.)*
2. **API3 tiene 1 fragmento y A07/API2 en Python, 3.** No se puede entrenar ni evaluar esas categorías con esto. *(A7: casos controlados; Z7 decidirá si quedan «no evaluadas».)*
3. **Los negativos de confianza media son poco fiables** y por eso están aparte. Ejemplos vistos en la revisión: bloques que solo importan módulos (`const express = require(...)`), y código vulnerable que la consulta no marca (`evalAsync(code)` con `code = req.body`, en `promisification.js`). Incluso entre los de confianza alta, un `OK` de CodeQL significa «la consulta no lo marca», no «es seguro» (p. ej. las credenciales de ejemplo `Basic foo`).
4. **Son pocos archivos y muy parecidos entre sí.** Casi todo sale de pruebas sintéticas de CodeQL. Con TF-IDF, ~10 % de validación y prueba tiene un vecino casi idéntico (coseno ≥ 0,90) en entrenamiento, y ~17 % lo tiene a ≥ 0,70. Es fuga entre particiones y hace optimistas las métricas. *(A9: agrupar casi-duplicados, no solo archivos.)*
5. **Los fragmentos son más cortos que el código real** (mediana de 6 líneas). En la demo la CLI verá funciones de decenas de líneas con rutas, modelos y utilidades. Hace falta código normal no vulnerable de proyectos reales. *(A7.)*
6. **Partición provisional.** Agrupa por archivo y reparte cada categoría hacia 70/15/15, pero A07/API2 queda en 26 / 2 / 1 por tener muy pocos archivos, y API3 no tiene prueba. La definitiva es A9.
7. **Nombres que delatan la etiqueta.** 15 fragmentos (12 vulnerables y 3 no) llevan nombres como `bad1`, `goodPath` o `vuln_app`; están marcados con `nombre_delata_etiqueta = 1`. *(A12: enmascarar identificadores, también en la CLI.)*
8. **TypeScript sin no vulnerables** (15 fragmentos, todos vulnerables). Conviene tratarlo como JavaScript (A13).
9. **Licencias:** las cuatro son MIT o Apache-2.0. La columna `licencia` y `url_fuente` permiten citar cada fragmento. No se usó BenchmarkPython (GPL-3.0) ni Semgrep.
