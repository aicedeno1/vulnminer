# vulnminer

Minería de datos para clasificar vulnerabilidades en arquitecturas de microservicios según
OWASP Top 10:2025 y OWASP API Security Top 10:2023.

Laboratorio 1 · Desarrollo de Software Seguro · ESPE. Metodología SEMMA.
Avance: martes 24-nov-2026 · Entrega y demo: jueves 26-nov-2026.

Proyecto Integrador (Parcial II): el modelo como control obligatorio de un pipeline DevSecOps en GitHub Actions, ver
[Pipeline DevSecOps](#pipeline-devsecops-proyecto-integrador-parcial-ii).

> `vulnminer` es el nombre de la CLI y del proyecto.

## Instalación y uso de la CLI

Instala el proyecto y sus dependencias:

```bash
python -m pip install -e .
```

Desde cualquier directorio, ejecuta un análisis:

```bash
vulnminer scan . --standards owasp2025,api2023 --format json,html --output ./reportes
```

La orden descubre los microservicios y sus archivos Python, JavaScript/TypeScript, Dockerfile y docker-compose, divide
cada archivo con la misma fragmentación del dataset, aplica el modelo serializado de `models/` (sin reentrenar) y
escribe `reportes/reporte.json` y `reportes/reporte.html`.

Un microservicio es una **subcarpeta** (nunca la raíz) con un marcador (`Dockerfile`, `package.json`,
`requirements.txt`, `pyproject.toml`...), una carpeta que un docker-compose construye (`build` o `context`) o una
carpeta dentro de `services/`, `apps/`... Los Dockerfile y docker-compose de la raíz también se analizan. Lo que no
pertenece a ningún microservicio (scripts, pruebas, este mismo repositorio) solo se cuenta; si no hay ningún
microservicio, la CLI no analiza nada y termina con código 2.

**Códigos de salida** (contrato con el pipeline): `0` sin hallazgos bloqueantes, `1` con al menos uno y `2` ante
cualquier error de ejecución (ruta o modelo inválidos, argumentos, escritura). Un error nunca sale con el `1` de un
traceback, para que el pipeline no lo lea como «vulnerabilidades». Qué es *bloqueante* lo decide la política de
`vulnminer-politica.json` (protegido por CODEOWNERS), que se pasa con `--policy`: severidad mínima (`alta`), estados que
bloquean (`potencial (requiere verificación)`), confianza mínima del modelo (`0`) y confianza mínima cuando ninguna
regla estática confirma la categoría (`0,70`, ajuste de M6, ver abajo). Los hallazgos de severidad media y los
pendientes de revisión se listan como advertencia. Cambiar solo ese archivo cambia el resultado de un mismo
escaneo. Un archivo ausente, mal formado o con una clave mal escrita es un error de ejecución (código 2): nunca se cae
en silencio a otra política. Sin `--policy` rigen los mismos valores (`src/vulnminer/politica.py`). El `reporte.json`
trae además `commit`, `resultado_general` (`exitoso`, `vulnerabilidades` o `error`), `bloqueantes`, la `politica`
aplicada y, en cada hallazgo, si es `bloqueante`. El commit es el de `--commit <sha>` o, si no se indica, el
`HEAD` del repositorio de la ruta (en CI hay que indicarlo: el `HEAD` de un `pull_request` es un commit de fusión
sintético). Si la ejecución falla, escribe un `reporte.json` con `resultado_general: error` en lugar de dejar el de una
ejecución anterior.

**Modo PR:** con `--changed-files cambios.txt` solo se analizan los archivos de esa lista (la salida de
`git diff --name-only <base>...HEAD`, una ruta por línea), pero los microservicios se descubren en todo el proyecto,
así que cada archivo modificado se atribuye a su servicio. Lo que el PR no tocó no se analiza ni bloquea:

```bash
git -c core.quotePath=false diff --name-only origin/dev...HEAD > cambios.txt
vulnminer scan servicios --changed-files cambios.txt --commit "$SHA" --policy vulnminer-politica.json \
  --format json,html --output reportes
```

Las rutas se buscan desde el directorio actual (la raíz del repositorio, donde corre `git diff`) y, si no están ahí,
desde la ruta escaneada. Un archivo borrado en el PR, de otra carpeta o de un tipo que no se analiza no se lee y se
cuenta en `archivos_modificados_ignorados`; una ruta con `..` nunca saca la lectura de la ruta escaneada. El reporte
añade `modo` (`cambios` o `completo`), `archivos_modificados` y `microservicios_modificados`. La lista puede estar en
UTF-8 o en UTF-16 (el `>` de PowerShell 5). Una lista vacía no es un error: no hay nada que analizar y sale con 0.

### M6: resultado de escanear el código limpio de F4

Se escaneó `servicios/` completo (el de Stefany, commit `cf8976c`: 5 servicios y `common/`) con el modelo 0.3.0 y la
política de D2. Es código seguro, así que todo hallazgo es un falso positivo; se revisó el código de cada uno:

| Hallazgo | Qué es | Con la política de D2 | Decisión |
|---|---|---|---|
| `auth/app.js:50` | La regla `credencial_en_codigo` leía `token_type: "Bearer"` como secreto (el secreto del JWT viene del entorno) | bloquea | Se corrigió la regla: un esquema de autenticación (`Bearer`, `Basic`, `Digest`) no es una credencial |
| `auth/app.js:10` | `randomBytes(16)`, un generador seguro, marcado A04. Confianza 0,66, ninguna regla lo respalda | bloquea | `confianza_minima_sin_regla: 0.70` en `vulnminer-politica.json` |
| `files/app.py:5` y `:19` | Una línea `import` y una búsqueda en una lista cerrada de documentos | advierten (pendientes) | Ninguna |
| `common/security.py:14` | Lee el secreto del entorno; no se analizaba | advierte | Ver abajo |

**Decisiones** (no se reentrenó el modelo, como dice el plan):
1. **Regla corregida** (`reglas.py`), con prueba. El demo conserva sus 9 bloqueantes de 16 hallazgos.
2. **Política:** un hallazgo que ninguna regla estática confirma necesita confianza ≥ 0,70 para bloquear; uno respaldado
   por una regla bloquea con cualquier confianza. Es el mismo criterio del estado «pendiente de revisión». En el demo los
   9 hallazgos que bloquean siguen bloqueando (los de confianza 0,60 y 0,46 los confirma una regla).
3. **Descubrimiento:** `common/`, `shared/`, `lib/` y `libs/` en la raíz escaneada cuentan como un servicio más, y se
   analizan `Dockerfile.node`, `Dockerfile.python` y variantes. Antes quedaban fuera, y un cambio en la autenticación
   común no se habría analizado en modo PR.

**Resultado:** `servicios/` sale con código 0, 0 bloqueantes y 5 advertencias; el demo sale con 1 (9 de 16).

**Limitaciones:** el 0,70 se calibró con solo dos proyectos (el demo y `servicios/`). Un falso positivo con confianza ≥
0,70 y sin regla seguirá bloqueando, y un acierto sin regla por debajo de 0,70 no bloqueará (p. ej. el acceso a objetos
por `id` del demo, que el modelo da con categoría equivocada y confianza 0,39). El código fuera de un servicio, como
`tests/`, no se analiza: aparece en `archivos_fuera_de_microservicios` y, en modo PR, en `archivos_modificados_ignorados`.

Cada hallazgo indica el fragmento analizado (`linea_inicio`-`linea_fin`, y su código en `fragmento`) y la `linea` que
más pesó en la predicción: la que, al quitarla del fragmento, más baja la puntuación del modelo (oclusión, sin reglas).
`lineas_relevantes` son las que pesaron al menos la mitad que ella. Es la línea en la que se apoya el modelo, que
suele ser la vulnerable pero no siempre: por eso el hallazgo sigue siendo potencial. El `cwe` sale de los fragmentos de
entrenamiento más parecidos que comparten la categoría (si falta el dataset, se usan los CWE de la categoría). Los dos
reportes traen además un resumen por categoría y microservicio (`resumen_por_categoria`), con las 20 categorías y su
estado (evaluada / no evaluada). En consola imprime un resumen con los hallazgos más severos
(`--max-console` cambia cuántos; el reporte los trae todos). Ningún hallazgo sale como vulnerabilidad
confirmada: la severidad es una priorización por categoría, no un CVSS, y `estado_verificacion` toma uno de dos valores:

- `pendiente de revisión (evidencia insuficiente)` si el modelo duda (probabilidad de «vulnerable» < 0,7 o alguna
  categoría a menos de 0,15 de su umbral) **y** ninguna regla estática de su categoría lo confirma;
- `potencial (requiere verificación)` en los demás casos.

En el demo quedan pendientes 2 de los 16 hallazgos, los dos falsos positivos; ningún acierto queda pendiente.

Las dependencias (`requirements.txt`, `package.json`, `pom.xml`, `build.gradle`), los `openapi.yml`, los
`application.yml`/`.properties` de Spring y el código Java se descubren y se cuentan, pero **no se clasifican**: el dataset
de entrenamiento no tiene ejemplos de esos tipos.

**Análisis estático complementario (RF04).** `src/vulnminer/reglas.py` busca patrones conocidos en cada fragmento que el
modelo marcó: comando con shell, SQL concatenado, MD5, `jwt.decode` sin verificar, CORS abierto, contenedor
privilegiado, etc. Los deja en el hallazgo como `indicadores_estaticos`, con su línea, su CWE y si su categoría coincide
con la del modelo. **Las reglas no asignan categorías:** sirven como evidencia y validación, como permite el enunciado
(§7.4). Ver `notebooks/03_modify.ipynb`.

## Pipeline DevSecOps (Proyecto Integrador, Parcial II)

El modelo se ejecuta como control obligatorio de GitHub Actions sobre cada Pull Request. Índice de evidencias de los
escenarios E01–E12 y lista de entregables: [`docs/evidencias/devsecops/README.md`](docs/evidencias/devsecops/README.md).
Diagrama de arquitectura de la solución y del flujo de ramas con sus controles: [`docs/arquitectura/`](docs/arquitectura/README.md).

### Flujo de ramas y protección (F2)

Único camino de promoción: `feature/* → dev → test → main`. `dev`, `test` y `main` están protegidas por el ruleset
[`.github/rulesets/ramas-protegidas.json`](.github/rulesets/ramas-protegidas.json), versionado en el repositorio y aplicado
**sin actores de bypass** (ni el administrador puede saltarlo):

- Sin push directo ni borrado, y sin reescribir historia (`deletion`, `non_fast_forward`, `pull_request`). El push directo se
  rechaza con `GH013` (E11).
- 1 aprobación, **de un code owner** cuando el PR toca una ruta con dueño. Un push nuevo descarta las aprobaciones anteriores.
- Los 5 checks de `pipeline.yml` son obligatorios: `validar-ramas`, `analisis-modelo`, `pruebas`, `validacion-final` y
  `control-de-integracion`. Cada commit nuevo del PR los vuelve a ejecutar (E10).

[`.github/CODEOWNERS`](.github/CODEOWNERS) protege `.github/` (workflows y ruleset), `scripts/ci/`, `models/`,
`src/vulnminer/` y `vulnminer-politica.json`: desactivar un control o cambiar la política exige la aprobación de otro dueño.

Para aplicar el ruleset tras cambiar el JSON (solo un administrador):

```bash
gh api -X PUT repos/aicedeno1/vulnminer/rulesets/29125869 --input .github/rulesets/ramas-protegidas.json
gh api repos/aicedeno1/vulnminer/rulesets/29125869 --jq '.rules[].type'
```

### Workflows (F3)

[`pipeline.yml`](.github/workflows/pipeline.yml) se ejecuta en `pull_request` hacia `dev`, `test` y `main`
(`opened`, `synchronize`, `reopened`):

| Job | Qué hace | Bloquea si |
|---|---|---|
| `validar-ramas` | [`scripts/ci/validar_ramas.py`](scripts/ci/validar_ramas.py): `dev` solo acepta `feature/*`, `test` solo `dev` y `main` solo `test` | la combinación no está permitida (E03–E05) |
| `analisis-modelo` | `git diff --name-only base...head` y `vulnminer scan servicios --changed-files … --policy vulnminer-politica.json` (modo PR); sube el artefacto `reportes` | código 1, vulnerabilidades (E02), o 2, error (E08) |
| `notificar-telegram` | solo si falló el análisis; usa el código de la rama **base** y el reporte como dato; ver F5 | nunca: un fallo de envío no cambia el resultado (E12) |
| `pruebas` | [`scripts/ci/pruebas.py --etapa <destino>`](scripts/ci/pruebas.py), ver F4 | falla una prueba (E09) |
| `validacion-final` | solo hacia `main`: origen `test`, reporte del PR exitoso y del mismo commit, y escaneo completo de `servicios/` (artefacto `reportes-final`) | algo de lo anterior falla |
| `control-de-integracion` | resume los controles en el resumen del job: «Merge habilitado» o «Merge bloqueado» | cualquier control falló o se omitió por un fallo previo |

Permisos mínimos (`contents: read`). Los secretos de Telegram solo existen en el paso que notifica, y ese job no ejecuta código
del PR. Las acciones están fijadas por SHA.

[`post-merge.yml`](.github/workflows/post-merge.yml) corre en `push` a `dev`, `test` y `main`, después de cada merge:
`analisis-integrado` (escaneo completo), `pruebas-post-merge` (etapa = rama) y, solo en `main`, `version-estable`, que crea la
etiqueta anotada `v1.0.0` (o sube el patch) si las dos pasan. Es el único job con permiso de escritura.

### Pruebas por etapa (F4)

`servicios/` contiene 5 microservicios (Flask y Express) y `scripts/ci/pruebas.py` los valida de forma acumulativa
(requiere Python 3.11+ y Node 22+): compilación y sintaxis, pruebas de Node, pruebas unitarias de Python y pruebas HTTP con
los servicios levantados. En `dev` solo corren las HTTP de integración; en `test` y `main`, también las funcionales, de API y
de autenticación y autorización. Detalle: [`docs/evidencias/devsecops/F4-validacion-local.md`](docs/evidencias/devsecops/F4-validacion-local.md).

```bash
pip install -r servicios/requirements.txt
python scripts/ci/pruebas.py --etapa dev      # o test, main
```

### Notificaciones de Telegram (F5)

[`scripts/ci/notificar_telegram.py`](scripts/ci/notificar_telegram.py) valida el `reporte.json` (contrato C1) y envía por
HTTPS un mensaje con el formato de la Figura 9: repositorio, desarrollador, PR, commit, integración `origen -> destino`,
microservicios, vulnerabilidades (nombre, OWASP y severidad), total, estado y enlace a la ejecución. Nunca incluye código,
fragmentos, tokens ni secretos. Si el análisis falló con error, o no dejó reporte, envía «BLOQUEO PREVENTIVO». Configuración
y pruebas en seco: [`docs/equipo/telegram_stefany.md`](docs/equipo/telegram_stefany.md).

Configuración: crear el bot con BotFather, añadirlo al grupo y guardar `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` en
*Settings → Secrets and variables → Actions*. Prueba local sin enviar nada:

```bash
python scripts/ci/notificar_telegram.py --reporte reportes/reporte.json --dry-run
```

## Estructura

Cada carpeta tiene su propio `README.md` con el detalle.

| Carpeta | Contenido | Fase / responsable |
|---|---|---|
| [`data/`](data/) | Datos: crudos (no versionados), inventario, casos controlados y datasets procesados | Sample/Modify · Andrés |
| [`data/processed/`](data/processed/) | `dataset_v1.csv` (el del modelo actual, con train/val/test) y `dataset_v0.csv` | Sample/Modify · Andrés |
| [`data/controlados/`](data/controlados/) | Casos escritos por el equipo (API4) | Sample · Zaith |
| [`data/raw/`](data/raw/), [`data/external/`](data/external/) | Inventario y fuentes públicas del dataset v0 (las fuentes no van a git) | Sample · Andrés |
| [`docs/`](docs/) | Guía de inicio y documentación por tema: `datos/` (fuentes, datasets y diccionarios), `owasp/` (tabla CWE–OWASP), `modelo/` (algoritmos y resultados de ajuste y evaluación) y `evidencias/` (capturas y pruebas externas) | Sample · Andrés |
| [`docs/informe/`](docs/informe/) | Informe técnico | Stefany · Zaith |
| [`notebooks/`](notebooks/) | Un notebook por fase SEMMA: Sample (01), Explore (02), Modify (03), Model (04, 04b y 05) y Assess (06) | Andrés (Sample, Explore, Modify, Assess) · Zaith (Model) |
| [`scripts/`](scripts/) | Scripts reproducibles: construir datasets, ajustar y evaluar el modelo | Todos |
| [`src/vulnminer/`](src/vulnminer/) | CLI, fragmentación, predictor, modelos, catálogo OWASP, hallazgos, reportes | Stefany · Zaith |
| [`models/`](models/) | El modelo serializado (`0.3.0`) y cómo reentrenarlo | Model · Zaith |
| [`reportes/`](reportes/) | Salida por defecto de la CLI | Stefany |
| [`samples/`](samples/) | Proyectos de microservicios de prueba, no usados en el entrenamiento | Assess · Andrés |
| [`tests/`](tests/) | Pruebas (`python -m unittest discover -s tests -v`) | Todos |

## Reentrenar el modelo

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
python scripts/ajustar_modelo.py
python scripts/evaluar_modelos.py
python -m unittest discover -s tests -v
```

Los dos scripts usan `data/processed/dataset_v1.csv`, que está versionado. Detalle, requisitos de versión y advertencias
en [`models/README.md`](models/README.md). Para reconstruir el dataset desde los datos crudos, ver
[`data/README.md`](data/README.md).

## Reproducir la fase Sample (A2 y A3)

```powershell
python scripts/descargar_fuentes.py   # fuentes públicas en data/external/ (commits fijados, no van a git)
python scripts/inventario_a3.py       # data/raw/inventario_a3.csv + resumen
```

```powershell
python scripts/construir_dataset_v0.py   # A4: data/processed/dataset_v0.csv (619 fragmentos) + dudosos + descartes
python scripts/validar_dataset_v0.py     # integridad, similitud entre particiones y prueba de humo
python -m unittest discover -s tests     # pruebas de src/vulnminer/fragmentos.py
python scripts/construir_tabla_cwe_owasp.py   # A5: docs/owasp/tabla_cwe_owasp.csv (20 categorías) + contraste con el dataset
```

`docs/owasp/cwe_owasp.md` explica la tabla CWE–OWASP y las decisiones que quedan abiertas para el equipo.

```powershell
python scripts/generar_diccionario_datos.py   # A6: docs/datos/diccionario_datos.md y .csv (falla si el CSV y el diccionario no coinciden)
python scripts/generar_diccionario_datos_v1.py  # A6: docs/datos/diccionario_datos_v1.md y .csv (diccionario del dataset v1)
```

`docs/datos/diccionario_datos.md` describe cada columna de `dataset_v0.csv` y cuáles NO deben usarse como entrada del modelo.
`docs/datos/diccionario_datos_v1.md` describe cada columna de `dataset_v1.csv` (el del modelo actual) con los motivos de descarte.

Detalle en `docs/datos/fuentes.md` (fuentes y licencias), `docs/datos/seleccion_a3.md` (qué se seleccionó y qué falta) y
`docs/datos/dataset_v0.md` (el dataset, sus columnas y sus límites). `src/vulnminer/fragmentos.py` corta y limpia el código y
**lo deben usar tanto el dataset como la CLI**.

## Fase Model (Z1–Z7)

`docs/modelo/model_algoritmos.md` describe los algoritmos comparados (regresión logística, SVM lineal en dos variantes y Random
Forest) y sus hiperparámetros. El modelo de la CLI (`0.3.0`) sale del dataset v1 con `scripts/ajustar_modelo.py` (ajuste
con validación cruzada agrupada en train, umbrales en val) y `scripts/evaluar_modelos.py` (test una sola vez y
artefacto). `notebooks/04b_model_v1.ipynb` presenta esos resultados y `notebooks/05_explicabilidad.ipynb` el análisis con
SHAP y LIME. `notebooks/04_model.ipynb` queda como registro del dataset v0. Estado y cifras en
`docs/GUIA_INICIO_Y_PENDIENTES_TECNICOS.md` (sección 7).

## Acuerdos del equipo (E1 y E2)

- Un registro del dataset = un fragmento de código, representado con TF-IDF.
- Categorías evaluadas: A01, A02, A04, A05, A07 (Top 10:2025) y API2, API4, API7, API8 (API 2023). API3 queda como no evaluada (sin datos).
  Las demás se declaran «no evaluadas». Detalle en el Excel de reparto, pestaña Categorías.
- Lenguajes: Python y JavaScript, más archivos de configuración (Dockerfile, docker-compose.yml, YAML, dependencias).
- El componente central es un modelo entrenado (sin LLM). Las reglas estáticas solo complementan.
