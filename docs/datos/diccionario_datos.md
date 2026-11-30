# Diccionario de datos · `dataset_v0.csv` (tarea A6)

Describe cada columna de `data/processed/dataset_v0.csv`, los valores que puede tomar y cómo debe tratarse al modelar. **Se genera con `python scripts/generar_diccionario_datos.py`** y ese script falla si el CSV y este diccionario dejan de coincidir (también `tests/test_diccionario.py`). Cifras observadas en la versión actual: **619 filas × 26 columnas**.

## Cómo leer el CSV

- UTF-8, separador coma, comillas dobles. **`codigo` tiene saltos de línea dentro del campo** (todas las filas): usar un lector de CSV, no `split('\n')`.
- Leer con `pd.read_csv(ruta, keep_default_na=False)`: así los vacíos significativos de `owasp_2025`, `api_2023` y `par_id` quedan como cadena vacía y no como `NaN`, y un fragmento cuyo texto fuera `NA` o `None` no se convierte en nulo.
- Un registro = un fragmento de código (acuerdo E2). La unidad de la etiqueta es el fragmento, no el archivo.

## Resumen por rol

| Rol | Columnas | Qué hacer |
|---|---|---|
| etiqueta · **objetivo** | `vulnerable`, `owasp_2025`, `api_2023` | Lo que el modelo debe predecir. |
| **entrada** | `codigo` | Es el texto que ve el modelo. |
| entrada · **entrada auxiliar** | `lenguaje`, `n_lineas` | Existe también al escanear un proyecto nuevo, pero hay que comprobar que no sea un atajo. |
| identificador · **NO usar como entrada** | `id`, `hash_codigo` | Sirve para seguir el registro; no dice nada del código. |
| procedencia · **NO usar como entrada** | `fuente`, `url_fuente`, `commit`, `licencia`, `tipo_origen`, `ruta_original`, `linea_inicio`, `linea_fin` | No existe para código nuevo y está ligada a la etiqueta (qué repositorio y qué archivo lo aportó). |
| partición · **NO usar como entrada** | `proyecto_origen`, `grupo_particion`, `particion_v0` | Solo sirve para repartir en entrenamiento, validación y prueba. |
| etiqueta · **NO usar como entrada** | `tema`, `cwe`, `cwe_origen` | Describe el patrón vulnerable o su CWE: equivale a la etiqueta. Usarla como entrada es hacer trampa. |
| calidad · **NO usar como entrada** | `confianza_etiqueta`, `metodo_etiqueta`, `par_id`, `nombre_delata_etiqueta` | Dice cómo se obtuvo la etiqueta; no existe para código nuevo. |

**Regla de oro para Zaith (Z2):** la entrada es `codigo` (y, con cuidado, `lenguaje` y `n_lineas`). `tema`, `cwe` y `fuente` equivalen a la etiqueta o a la procedencia; si entran al modelo, las métricas saldrán perfectas y no valdrán nada.

## Columnas

| # | Columna | Tipo | Rol | Uso en el modelo |
|---|---|---|---|---|
| 1 | `id` | texto | identificador | NO usar como entrada |
| 2 | `fuente` | texto | procedencia | NO usar como entrada |
| 3 | `url_fuente` | texto | procedencia | NO usar como entrada |
| 4 | `commit` | texto | procedencia | NO usar como entrada |
| 5 | `licencia` | texto | procedencia | NO usar como entrada |
| 6 | `tipo_origen` | texto | procedencia | NO usar como entrada |
| 7 | `ruta_original` | texto | procedencia | NO usar como entrada |
| 8 | `linea_inicio` | entero | procedencia | NO usar como entrada |
| 9 | `linea_fin` | entero | procedencia | NO usar como entrada |
| 10 | `proyecto_origen` | texto | partición | NO usar como entrada |
| 11 | `grupo_particion` | texto | partición | NO usar como entrada |
| 12 | `particion_v0` | texto | partición | NO usar como entrada |
| 13 | `lenguaje` | texto | entrada | entrada auxiliar |
| 14 | `vulnerable` | entero (0/1) | etiqueta | objetivo |
| 15 | `tema` | texto | etiqueta | NO usar como entrada |
| 16 | `cwe` | texto | etiqueta | NO usar como entrada |
| 17 | `cwe_origen` | texto | etiqueta | NO usar como entrada |
| 18 | `owasp_2025` | texto | etiqueta | objetivo |
| 19 | `api_2023` | texto | etiqueta | objetivo |
| 20 | `confianza_etiqueta` | texto | calidad | NO usar como entrada |
| 21 | `metodo_etiqueta` | texto | calidad | NO usar como entrada |
| 22 | `par_id` | texto | calidad | NO usar como entrada |
| 23 | `n_lineas` | entero | entrada | entrada auxiliar |
| 24 | `hash_codigo` | texto | identificador | NO usar como entrada |
| 25 | `nombre_delata_etiqueta` | entero (0/1) | calidad | NO usar como entrada |
| 26 | `codigo` | texto (varias líneas) | entrada | entrada |

### `id`

Identificador del registro. **Se reasigna en cada construcción del dataset**: no es estable entre versiones; para seguir un fragmento entre versiones usar `hash_codigo`.

- **Tipo:** texto · **Rol:** identificador · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** `<fuente>-<5 cifras>`, p. ej. `codeql-00301`
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 619 distintos

### `fuente`

Proyecto público del que sale el fragmento. Está muy ligada a la etiqueta (p. ej. KICS solo aporta Dockerfile y compose).

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `bandit`, `codeql`, `kics`, `vampi`
- **Origen:** scripts/descargar_fuentes.py
- **Observado:** 619 con valor, 0 vacíos; 4 distintos; frecuencias: `codeql` 536, `kics` 68, `bandit` 10, `vampi` 5

### `url_fuente`

Dirección del repositorio de la fuente, para citar el fragmento.

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** URL de GitHub sin `.git`
- **Origen:** scripts/descargar_fuentes.py
- **Observado:** 619 con valor, 0 vacíos; 4 distintos; frecuencias: `https://github.com/github/codeql` 536, `https://github.com/Checkmarx/kics` 68, `https://github.com/PyCQA/bandit` 10, `https://github.com/erev0s/VAmPI` 5

### `commit`

Commit exacto del repositorio del que se leyó el fragmento (los cuatro están fijados para que la descarga sea reproducible).

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** 10 primeros caracteres hexadecimales
- **Origen:** scripts/descargar_fuentes.py
- **Observado:** 619 con valor, 0 vacíos; 4 distintos; frecuencias: `e54be54674` 536, `150910f842` 68, `2d5467c45c` 10, `f16052dce8` 5

### `licencia`

Licencia del repositorio de origen, leída en su archivo `LICENSE`. Obliga a citar la fuente al redistribuir.

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** identificador SPDX
- **Valores permitidos:** `MIT`, `Apache-2.0`
- **Origen:** LICENSE de cada repositorio
- **Observado:** 619 con valor, 0 vacíos; 2 distintos; frecuencias: `MIT` 541, `Apache-2.0` 78

### `tipo_origen`

Naturaleza del código. **Ningún fragmento es código de producción real**: son casos de prueba de herramientas de análisis (CodeQL, KICS, Bandit) o una aplicación vulnerable a propósito (VAmPI).

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `caso_de_prueba_de_herramienta`, `app_vulnerable_didactica`
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 2 distintos; frecuencias: `caso_de_prueba_de_herramienta` 614, `app_vulnerable_didactica` 5

### `ruta_original`

Ruta del archivo dentro del repositorio de la fuente, con `/`. Solo es única junto con `fuente`: dos fuentes pueden repetir ruta.

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** ruta relativa a la raíz del repositorio de la fuente
- **Origen:** data/raw/inventario_a3.csv
- **Observado:** 619 con valor, 0 vacíos; 235 distintos

### `linea_inicio`

Primera línea del fragmento en el archivo original (base 1). En los pares de VAmPI (`par_id`) es la primera línea de la función completa.

- **Tipo:** entero · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** ≥ 1
- **Origen:** src/vulnminer/fragmentos.py
- **Observado:** 619 con valor, 0 vacíos; 183 distintos; mín 1, máx 750

### `linea_fin`

Última línea del fragmento en el archivo original. En fragmentos unidos (`metodo_etiqueta` termina en `|fusionado`) es la última del último bloque unido, así que el rango puede incluir líneas que no están en `codigo`.

- **Tipo:** entero · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** ≥ `linea_inicio`
- **Origen:** src/vulnminer/fragmentos.py
- **Observado:** 619 con valor, 0 vacíos; 196 distintos; mín 3, máx 761

### `proyecto_origen`

Proyecto de origen, para separar entrenamiento y prueba por proyecto. **En v0 coincide con `fuente`**; la tarea A9 lo refinará.

- **Tipo:** texto · **Rol:** partición · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** igual que `fuente` en v0
- **Valores permitidos:** `bandit`, `codeql`, `kics`, `vampi`
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 4 distintos; frecuencias: `codeql` 536, `kics` 68, `bandit` 10, `vampi` 5

### `grupo_particion`

Clave de agrupación de la partición: `<fuente>:<ruta_original>`. Todos los fragmentos de un mismo archivo van a la misma partición para que no se repartan entre entrenamiento y prueba.

- **Tipo:** texto · **Rol:** partición · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** `<fuente>:<ruta_original>`
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 235 distintos

### `particion_v0`

Partición **provisional** (70/15/15 aproximado, por archivo y repartiendo cada categoría). La definitiva y la revisión de casi-duplicados son A9. Semilla elegida entre 300 por reparto de tamaño, de clases y de categorías.

- **Tipo:** texto · **Rol:** partición · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `train`, `val`, `test`
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 3 distintos; frecuencias: `train` 430, `test` 97, `val` 92

### `lenguaje`

Lenguaje o tipo de archivo. TypeScript está aparte de JavaScript (conviene tratarlo como la misma familia). Al escanear un proyecto nuevo se conoce por la extensión del archivo.

- **Tipo:** texto · **Rol:** entrada · **Uso en el modelo:** entrada auxiliar
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `python`, `javascript`, `typescript`, `dockerfile`, `docker-compose`
- **Origen:** extensión del archivo
- **Observado:** 619 con valor, 0 vacíos; 5 distintos; frecuencias: `javascript` 397, `python` 139, `dockerfile` 39, `docker-compose` 29, `typescript` 15

### `vulnerable`

**Etiqueta binaria.** 1 = el fragmento contiene el patrón vulnerable; 0 = no (suele ser la versión corregida del mismo patrón).

- **Tipo:** entero (0/1) · **Rol:** etiqueta · **Uso en el modelo:** objetivo
- **Formato / valores:** 0 o 1
- **Valores permitidos:** `0`, `1`
- **Origen:** marcas de la fuente, `positive/negative` de KICS o rama `if vuln` de VAmPI (ver `metodo_etiqueta`)
- **Observado:** 619 con valor, 0 vacíos; 2 distintos; mín 0, máx 1

### `tema`

Patrón de seguridad que ilustra el fragmento, sea en su versión vulnerable o en la segura (15 temas, ver el catálogo). Equivale a la etiqueta: **no usar como entrada**.

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los 15 temas del catálogo
- **Origen:** data/raw/inventario_a3.csv
- **Observado:** 619 con valor, 0 vacíos; 15 distintos

### `cwe`

Debilidad(es) CWE del tema, con el formato `CWE-<n>`; si son varias, separadas por `;` (p. ej. `CWE-215;CWE-489`). Equivale a la etiqueta.

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** `CWE-<n>[;CWE-<m>]`
- **Origen:** carpeta de CodeQL, `metadata.json` de KICS o propuesta de A5 (ver `cwe_origen`)
- **Observado:** 619 con valor, 0 vacíos; 21 distintos

### `cwe_origen`

De dónde sale `cwe`: `fuente` si lo trae el repositorio (CodeQL, KICS) o `propuesto_a5` si lo propone la tabla de A5 (Bandit y VAmPI no lo traen).

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `fuente`, `propuesto_a5`
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 2 distintos; frecuencias: `fuente` 604, `propuesto_a5` 15

### `owasp_2025`

Categoría OWASP Top 10:2025. **Parte multietiqueta del objetivo** junto con `api_2023`. **Vacío = ninguna**: todo fragmento no vulnerable y el de asignación masiva (solo API3). Las categorías son las que asignó el equipo; no todas están respaldadas por un CWE (ver `docs/owasp/cwe_owasp.md`). Hoy ninguna fila lleva más de un código en esta columna.

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** objetivo
- **Formato / valores:** `A0n:2025` o vacío
- **Valores permitidos:** `(vacío)`, `A01:2025`, `A02:2025`, `A04:2025`, `A05:2025`, `A07:2025`
- **Origen:** pestaña «Categorías» del Excel del equipo
- **Observado:** 530 con valor, 89 vacíos; 6 distintos; frecuencias: `A05:2025` 248, `A01:2025` 139, `(vacío)` 89, `A04:2025` 62, `A02:2025` 52, `A07:2025` 29

### `api_2023`

Categoría OWASP API Security Top 10:2023. Segunda parte del objetivo multietiqueta. **Vacío = ninguna.** Un fragmento puede llevar una categoría en cada estándar (p. ej. `A01:2025` y `API7:2023` en SSRF).

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** objetivo
- **Formato / valores:** `APIn:2023` o vacío
- **Valores permitidos:** `(vacío)`, `API2:2023`, `API3:2023`, `API7:2023`, `API8:2023`
- **Origen:** pestaña «Categorías» del Excel del equipo
- **Observado:** 125 con valor, 494 vacíos; 5 distintos; frecuencias: `(vacío)` 494, `API8:2023` 52, `API7:2023` 43, `API2:2023` 29, `API3:2023` 1

### `confianza_etiqueta`

Fiabilidad de la etiqueta. En `dataset_v0.csv` solo hay `alta`; `media` aparece únicamente en `dataset_v0_dudosos.csv`.

- **Tipo:** texto · **Rol:** calidad · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** `alta` o `media`
- **Valores permitidos:** `alta`, `media`
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 1 distintos; frecuencias: `alta` 619

### `metodo_etiqueta`

Cómo se decidió `vulnerable`: `marca_en_comentario` (marca de CodeQL o Bandit dentro del fragmento), `positive/negative` (nombre del archivo de prueba de KICS), `rama_if_vuln` (versión vulnerable de una función de VAmPI), `lectura_manual` (punto de VAmPI verificado leyendo el código). El sufijo `|fusionado` indica que se unieron fragmentos muy cortos del mismo archivo. Solo en `dataset_v0_dudosos.csv` aparecen además `sin_alerta_en_archivo_con_marcas` (sin marca dentro de un archivo de CodeQL que sí las tiene), `archivo_seguro` (archivo seguro de Bandit) y `rama_else` (versión segura de VAmPI).

- **Tipo:** texto · **Rol:** calidad · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** método, con `|fusionado` opcional
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 5 distintos; frecuencias: `marca_en_comentario` 520, `positive/negative` 68, `marca_en_comentario|fusionado` 26, `rama_if_vuln` 3, `lectura_manual` 2

### `par_id`

Une la versión vulnerable y la segura de una misma función de VAmPI. **Vacío salvo en esos pares**; la versión segura está en `dataset_v0_dudosos.csv`.

- **Tipo:** texto · **Rol:** calidad · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** `vampi:<ruta>#L<línea>` o vacío
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 3 con valor, 616 vacíos; 4 distintos; frecuencias: `(vacío)` 616, `vampi:api_views/users.py#L101` 1, `vampi:api_views/users.py#L60` 1, `vampi:models/user_model.py#L71` 1

### `n_lineas`

Líneas no vacías de `codigo` (ya sin comentarios). No es `linea_fin - linea_inicio + 1`.

- **Tipo:** entero · **Rol:** entrada · **Uso en el modelo:** entrada auxiliar
- **Formato / valores:** entre 2 y 60
- **Origen:** calculado sobre `codigo`
- **Observado:** 619 con valor, 0 vacíos; 40 distintos; mín 2, máx 60

### `hash_codigo`

Huella del código: SHA-1 truncado a 16 caracteres, calculado sobre `codigo` con todos los espacios y saltos de línea reducidos a un espacio. **Único en el dataset** (los duplicados exactos se descartaron) y estable entre versiones: es la clave para seguir un fragmento. No es un uso de seguridad.

- **Tipo:** texto · **Rol:** identificador · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** 16 caracteres hexadecimales
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 619 distintos

### `nombre_delata_etiqueta`

1 si `codigo` contiene un identificador que empieza por `bad`, `good`, `vuln` o `vulnerable` (sin distinguir mayúsculas): el nombre regala la etiqueta. Solo se marca; no se modifica el código (lo hará A12).

- **Tipo:** entero (0/1) · **Rol:** calidad · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** 0 o 1
- **Valores permitidos:** `0`, `1`
- **Origen:** scripts/construir_dataset_v0.py
- **Observado:** 619 con valor, 0 vacíos; 2 distintos; mín 0, máx 1

### `codigo`

**Fragmento de código, sin comentarios ni líneas vacías.** Los comentarios se quitan porque en las fuentes la etiqueta viaja escrita en ellos (`# $ Alert`, `# GOOD`, `# bad`). Una función o método, o un grupo de sentencias sin línea en blanco entre ellas (≤ 60 líneas); los Dockerfile y docker-compose son un fragmento entero.

- **Tipo:** texto (varias líneas) · **Rol:** entrada · **Uso en el modelo:** entrada
- **Formato / valores:** UTF-8, saltos de línea `\n` dentro del campo
- **Origen:** src/vulnminer/fragmentos.py
- **Observado:** 619 con valor, 0 vacíos; 619 distintos; longitud máx 6339 caracteres

## Catálogo de temas (`tema`)

Cada tema debería verse en su versión vulnerable (`vulnerable = 1`) y en su versión segura (`vulnerable = 0`). **Los que tienen 0 en «No vulnerables» todavía no tienen versión segura** (faltan casos controlados). Un fragmento seguro no lleva categorías.

| Tema | Qué ilustra | CWE | Categorías (equipo) | Vulnerables | No vulnerables | Lenguajes |
|---|---|---|---|---|---|---|
| `path_traversal` | Ruta de archivo construida con datos del usuario sin normalizar ni limitar al directorio base (`open(BASE + nombre)`); incluye extraer tar/zip con rutas relativas. | CWE-22 | A01:2025 | 96 | 17 | javascript, python |
| `ssrf` | La petición HTTP del servidor usa una URL o un host controlado por el usuario (`requests.get(request.args['url'])`, `axios.get(req.query.url)`). | CWE-918 | A01:2025, API7:2023 | 43 | 2 | javascript, python, typescript |
| `cors_abierto` | Política CORS permisiva: `*`, `origin: true`, origen reflejado o controlado por el usuario. | CWE-942 | A02:2025, API8:2023 | 9 | 3 | javascript, python |
| `debug_activo` | Aplicación lanzada en modo depuración (`app.run(debug=True)`). | CWE-215; CWE-489 | A02:2025, API8:2023 | 3 | 1 | python |
| `contenedor_inseguro` | Dockerfile o docker-compose inseguros: sin `USER` o con root al final, `sudo`, puerto 22, contenedor privilegiado, socket de Docker montado, capacidades sin restringir, volúmenes sensibles o espacios de nombres del host compartidos. | CWE-250; CWE-284; CWE-400; CWE-440; CWE-668; CWE-710 | A02:2025, API8:2023 | 40 | 28 | docker-compose, dockerfile |
| `cripto_debil` | Algoritmo, tamaño de clave o protocolo débil o roto (MD5, SHA-1, DES, claves cortas, SSL/TLS antiguos). | CWE-326; CWE-327 | A04:2025 | 45 | 9 | javascript, python |
| `aleatoriedad_insegura` | Valor sensible generado con un generador no criptográfico (`Math.random()`, `random`). | CWE-338 | A04:2025 | 17 | 1 | javascript |
| `inyeccion_sql` | Consulta SQL armada concatenando o formateando datos externos en vez de usar parámetros. | CWE-89 | A05:2025 | 67 | 11 | javascript, python, typescript |
| `inyeccion_comandos` | Datos externos llegan a una orden del sistema (`os.system`, `child_process.exec`, `subprocess` con shell). | CWE-78 | A05:2025 | 91 | 6 | javascript, python, typescript |
| `inyeccion_codigo` | Datos externos se evalúan como código (`eval`, `exec`, `new Function`, plantillas de código). | CWE-94 | A05:2025 | 44 | 2 | javascript, python |
| `xss` | Datos externos se escriben en HTML sin escapar (`res.send(req.params.x)`, plantillas sin escape). | CWE-79 | A05:2025 | 46 | 7 | javascript, python, typescript |
| `credenciales_en_codigo` | Contraseñas, tokens o claves escritos en el código fuente (`password = '…'`, `SECRET_KEY = 'random'`). | CWE-798 | A07:2025, API2:2023 | 27 | 1 | javascript, python |
| `jwt_sin_verificar` | Token JWT aceptado sin verificar la firma (clave vacía o indefinida, algoritmo `none`). | CWE-347 | A07:2025, API2:2023 | 1 | 0 | javascript |
| `enumeracion_usuarios` | Respuestas distintas revelan si un usuario existe o si solo la contraseña es la incorrecta. | CWE-204 | A07:2025, API2:2023 | 1 | 0 | python |
| `asignacion_masiva` | Los campos de la petición se asignan directamente al modelo y permiten fijar atributos no permitidos (p. ej. `admin`). | CWE-915 | API3:2023 | 1 | 0 | python |

Las categorías de cada tema son las que acordó el equipo; cuáles respalda un CWE oficial y cuáles son criterio del equipo está en `docs/owasp/cwe_owasp.md`.

## Catálogo de categorías OWASP en el dataset

| Código | Nombre (PDF) | Nombre oficial | Fragmentos vulnerables |
|---|---|---|---|
| `A01:2025` | Pérdida de control de acceso | Broken Access Control | 139 |
| `A02:2025` | Configuración de seguridad incorrecta | Security Misconfiguration | 52 |
| `A04:2025` | Fallas criptográficas | Cryptographic Failures | 62 |
| `A05:2025` | Inyección | Injection | 248 |
| `A07:2025` | Fallas de autenticación | Authentication Failures | 29 |
| `API2:2023` | Autenticación incorrecta | Broken Authentication | 29 |
| `API3:2023` | Autorización incorrecta a nivel de propiedades del objeto | Broken Object Property Level Authorization | 1 |
| `API7:2023` | Falsificación de solicitudes del lado del servidor | Server Side Request Forgery | 43 |
| `API8:2023` | Configuración de seguridad incorrecta | Security Misconfiguration | 52 |

Las otras 11 categorías de los dos estándares **no están evaluadas**: no hay fragmentos suficientes ni mecanismo de detección (ver `docs/owasp/tabla_cwe_owasp.csv`, columna `estado_equipo`).

## Archivos relacionados

- `dataset_v0_dudosos.csv` (295 filas): **mismo esquema** que este. Son fragmentos de confianza `media` (todos con `vulnerable = 0`) y su `id` empieza por `dudoso-`. No usar sin revisar.
- `dataset_v0_descartes.csv` (449 filas): registro de auditoría de lo descartado. Columnas: `fuente`, `ruta_original`, `linea_inicio` (misma definición que arriba) y `motivo`:

| Motivo | Significado | Filas |
|---|---|---|
| `sin_marca` | Fragmento de Bandit sin marca `bad`/`okay`: no se sabe si es vulnerable. | 174 |
| `muy_corto` | Menos de 2 líneas de código una vez quitados los comentarios. | 103 |
| `archivo_sin_marcas` | Fragmento de un archivo de CodeQL que no tiene ninguna marca (puede ser código auxiliar). | 87 |
| `ambiguo_marca_especial` | Marca `MISSING` o `SPURIOUS`, o un comentario que reconoce un falso negativo o positivo de la herramienta. | 36 |
| `duplicado_exacto` | Mismo código (ignorando espacios) que otro fragmento ya presente. | 19 |
| `mixto_no_separable` | Marcas de alerta y de seguro juntas que no se separan por líneas en blanco. | 17 |
| `mismo_codigo_con_etiquetas_distintas` | Mismo código con etiquetas contradictorias: se quitan todos. | 13 |
| `igual_a_un_fragmento_de_confianza_alta` | Fragmento dudoso idéntico a uno fiable. | 0 |
| `archivo_largo` | Archivo de configuración de más de 80 líneas. | 0 |
| `vampi_no_soportado` | Rama `if vuln` de VAmPI que no se pudo reescribir como par. | 0 |

- `data/raw/inventario_a3.csv`: archivo intermedio (un archivo de la fuente por fila, antes de cortar en fragmentos). No forma parte del dataset.
