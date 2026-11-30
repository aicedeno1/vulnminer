# Diccionario de datos · `dataset_v1.csv`

Describe cada columna de `data/processed/dataset_v1.csv`, los valores que puede tomar y cómo debe tratarse al modelar. **Se genera con `python scripts/generar_diccionario_datos_v1.py`** y ese script falla si el CSV y este diccionario dejan de coincidir (también `tests/test_diccionario.py`). Cifras observadas en la versión actual: **1919 filas × 27 columnas**.

## Cómo leer el CSV

- UTF-8, separador coma, comillas dobles. **`codigo` tiene saltos de línea dentro del campo** (todas las filas): usar un lector de CSV, no `split('\n')`.
- Leer con `pd.read_csv(ruta, keep_default_na=False)`: así los vacíos significativos de `owasp_2025`, `api_2023`, `par_id`, `cve_id` y `cwe` quedan como cadena vacía.
- Un registro = un fragmento de código (acuerdo E2). La unidad de la etiqueta es el fragmento, no el archivo.

## Resumen por rol

| Rol | Columnas | Qué hacer |
|---|---|---|
| etiqueta · **objetivo** | `vulnerable`, `owasp_2025`, `api_2023` | Lo que el modelo debe predecir. |
| **entrada** | `codigo` | Es el texto que ve el modelo. |
| entrada · **entrada auxiliar** | `lenguaje`, `n_lineas` | Existe también al escanear un proyecto nuevo, pero hay que comprobar que no sea un atajo. |
| identificador · **NO usar como entrada** | `id`, `hash_codigo` | Sirve para seguir el registro; no dice nada del código. |
| procedencia · **NO usar como entrada** | `fuente`, `url_fuente`, `commit`, `licencia`, `tipo_origen`, `ruta_original`, `linea_inicio`, `linea_fin` | No existe para código nuevo y está ligada a la etiqueta (qué repositorio y qué archivo lo aportó). |
| partición · **NO usar como entrada** | `proyecto_origen`, `grupo_particion`, `particion` | Solo sirve para repartir en entrenamiento, validación y prueba. |
| etiqueta · **NO usar como entrada** | `tema`, `cwe`, `cwe_origen` | Describe el patrón vulnerable o su CWE: equivale a la etiqueta. Usarla como entrada es hacer trampa. |
| calidad · **NO usar como entrada** | `confianza_etiqueta`, `metodo_etiqueta`, `par_id`, `cve_id`, `nombre_delata_etiqueta` | Dice cómo se obtuvo la etiqueta; no existe para código nuevo. |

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
| 8 | `linea_inicio` | entero o vacío | procedencia | NO usar como entrada |
| 9 | `linea_fin` | entero o vacío | procedencia | NO usar como entrada |
| 10 | `proyecto_origen` | texto | partición | NO usar como entrada |
| 11 | `grupo_particion` | texto | partición | NO usar como entrada |
| 12 | `particion` | texto | partición | NO usar como entrada |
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
| 23 | `cve_id` | texto | calidad | NO usar como entrada |
| 24 | `n_lineas` | entero | entrada | entrada auxiliar |
| 25 | `hash_codigo` | texto | identificador | NO usar como entrada |
| 26 | `nombre_delata_etiqueta` | entero (0/1) | calidad | NO usar como entrada |
| 27 | `codigo` | texto (varias líneas) | entrada | entrada |

### `id`

Identificador del registro. **Se reasigna en cada construcción del dataset**: no es estable entre versiones; para seguir un fragmento entre versiones usar `hash_codigo`.

- **Tipo:** texto · **Rol:** identificador · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** `v1-<5 cifras>`, p. ej. `v1-00301` (ordenados por partición, fuente y grupo)
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 1919 distintos

### `fuente`

Proyecto público del que sale el fragmento. Está muy ligada a la etiqueta (p. ej. KICS solo aporta Dockerfile y compose). En el v1 se añaden `cvefixes`, `crossvul` y `libreria` a las cuatro del v0.

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `bandit`, `codeql`, `controlado`, `crossvul`, `cvefixes`, `kics`, `libreria`, `vampi`
- **Origen:** scripts/descargar_fuentes.py y scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 8 distintos; frecuencias: `crossvul` 564, `codeql` 536, `libreria` 334, `cvefixes` 323, `controlado` 80, `kics` 68, `bandit` 10, `vampi` 4

### `url_fuente`

Dirección de la fuente, para citar el fragmento: el repositorio de GitHub (v0, CVEfixes y librerías) o la réplica de CrossVul en Hugging Face. **Vacío en los casos controlados** (son del propio repositorio).

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** URL sin `.git`, o vacío
- **Origen:** scripts/descargar_fuentes.py y scripts/construir_dataset_v1.py
- **Observado:** 1839 con valor, 80 vacíos; 216 distintos

### `commit`

Versión exacta de la que se leyó el fragmento. En las fuentes del v0 es el commit fijado del repositorio; en librerías, el paquete y la versión instalada (p. ej. `express@5.2.1`). **Vacío en CVEfixes, CrossVul y casos controlados**: los extractos no traen el commit (para CVEfixes, `cve_id` identifica la corrección).

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** 10 caracteres hexadecimales, `<paquete>@<versión>` o vacío
- **Origen:** scripts/descargar_fuentes.py y scripts/construir_dataset_v1.py
- **Observado:** 952 con valor, 967 vacíos; 20 distintos

### `licencia`

Licencia del repositorio o paquete de origen. Obliga a citar la fuente al redistribuir.

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** identificador SPDX
- **Valores permitidos:** `Apache-2.0`, `BSD-3-Clause`, `CC-BY-4.0`, `MIT`, `propia`
- **Origen:** LICENSE de cada repositorio o metadata npm/pip
- **Observado:** 1919 con valor, 0 vacíos; 5 distintos; frecuencias: `CC-BY-4.0` 887, `MIT` 851, `propia` 80, `Apache-2.0` 78, `BSD-3-Clause` 23

### `tipo_origen`

Naturaleza del código. Los del v0 son casos de prueba de herramientas o app vulnerable didáctica; los nuevos son métodos de commits de corrección reales, código de librería sin revisar o casos controlados.

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `app_vulnerable_didactica`, `archivo_de_commit_de_correccion`, `caso_controlado`, `caso_de_prueba_de_herramienta`, `codigo_de_libreria`, `metodo_de_commit_de_correccion`
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 6 distintos; frecuencias: `caso_de_prueba_de_herramienta` 614, `archivo_de_commit_de_correccion` 564, `codigo_de_libreria` 334, `metodo_de_commit_de_correccion` 323, `caso_controlado` 80, `app_vulnerable_didactica` 4

### `ruta_original`

Archivo de origen. v0: ruta dentro del repositorio, con `/`. CVEfixes: nombre del archivo tal como lo da el extracto. Librerías: `<paquete>/<ruta>`. CrossVul no trae ruta: `crossvul:<huella>`, con los 10 primeros caracteres del SHA-1 del archivo vulnerable. Casos controlados: `data/controlados/<archivo>#<n.º de caso>`. Solo es única junto con `fuente`.

- **Tipo:** texto · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** depende de la fuente (ver la descripción)
- **Origen:** data/raw/inventario_a3.csv y scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 765 distintos

### `linea_inicio`

Primera línea del fragmento en el archivo original (base 1). **Vacío en CVEfixes, CrossVul y casos controlados**: los extractos de CVEfixes traen el método aplanado, CrossVul se compara por fragmentos sin guardar su posición y los controlados son casos sueltos.

- **Tipo:** entero o vacío · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** ≥ 1 o vacío
- **Origen:** src/vulnminer/fragmentos.py
- **Observado:** 952 con valor, 967 vacíos; 333 distintos; mín 1, máx 2336

### `linea_fin`

Última línea del fragmento en el archivo original. Puede estar vacío junto con `linea_inicio`.

- **Tipo:** entero o vacío · **Rol:** procedencia · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** ≥ `linea_inicio` o vacío
- **Origen:** src/vulnminer/fragmentos.py
- **Observado:** 952 con valor, 967 vacíos; 341 distintos; mín 3, máx 2393

### `proyecto_origen`

Proyecto de origen. En el v0 coincide con `fuente` (todo CodeQL es un proyecto). En CVEfixes y librerías es la URL del repositorio. En CrossVul, que no trae repositorio, es el archivo (`crossvul:<huella>`). En los casos controlados, cada par (`controlado:<archivo>:<n.º>`).

- **Tipo:** texto · **Rol:** partición · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** nombre de la fuente, URL o clave del archivo o par
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 422 distintos

### `grupo_particion`

Clave de agrupación de la partición: todo el grupo va a la misma partición. Parte de `<fuente>:<ruta_original>` en el v0 y de `proyecto_origen` en las fuentes nuevas. Después, los grupos con casi-duplicados (coseno TF-IDF ≥ 0,90) se unen y queda como clave la de uno de ellos. Por eso puede no coincidir con la `ruta_original` ni con el `proyecto_origen` de la fila, y un grupo puede reunir varios archivos o proyectos.

- **Tipo:** texto · **Rol:** partición · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** cadena que identifica el grupo
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 602 distintos

### `particion`

Partición **definitiva** del v1 (70/15/15 aproximado, por grupos y estratificando por categoría). Reemplaza a `particion_v0` del v0. Semilla de búsqueda local: 17.

- **Tipo:** texto · **Rol:** partición · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `train`, `val`, `test`
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 3 distintos; frecuencias: `train` 1337, `test` 294, `val` 288

### `lenguaje`

Lenguaje o tipo de archivo. TypeScript está aparte de JavaScript (conviene tratarlo como la misma familia). Al escanear un proyecto nuevo se conoce por la extensión del archivo.

- **Tipo:** texto · **Rol:** entrada · **Uso en el modelo:** entrada auxiliar
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `python`, `javascript`, `typescript`, `dockerfile`, `docker-compose`
- **Origen:** extensión del archivo
- **Observado:** 1919 con valor, 0 vacíos; 5 distintos; frecuencias: `javascript` 981, `python` 855, `dockerfile` 39, `docker-compose` 29, `typescript` 15

### `vulnerable`

**Etiqueta binaria.** 1 = el fragmento contiene el patrón vulnerable; 0 = no (versión corregida, código común o caso negativo).

- **Tipo:** entero (0/1) · **Rol:** etiqueta · **Uso en el modelo:** objetivo
- **Formato / valores:** 0 o 1
- **Valores permitidos:** `0`, `1`
- **Origen:** marcas de la fuente, commits de corrección o caso controlado (ver `metodo_etiqueta`)
- **Observado:** 1919 con valor, 0 vacíos; 2 distintos; mín 0, máx 1

### `tema`

Patrón de seguridad que ilustra el fragmento (ver el catálogo). En el v0 y en los vulnerables nuevos sale del CWE (`TEMA_CWE` del constructor; `otro` si el CWE no tiene tema). Los no vulnerables nuevos llevan `corregido` (versión después de la corrección) o `codigo_comun`. Equivale a la etiqueta: **no usar como entrada**.

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los temas del catálogo
- **Origen:** data/raw/inventario_a3.csv y scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 30 distintos

### `cwe`

Debilidad(es) CWE, con el formato `CWE-<n>`; si son varias, separadas por `;`. **En las filas corregidas (`tema = corregido`) es el CWE que la corrección arregló**, no una debilidad presente en el fragmento. Vacío en el código común de librerías. Equivale a la etiqueta.

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** `CWE-<n>[;CWE-<m>]` o vacío
- **Origen:** carpeta de CodeQL, `metadata.json` de KICS, columna `cwe_id` de CVEfixes y CrossVul, propuesta de A5 o del equipo
- **Observado:** 1585 con valor, 334 vacíos; 53 distintos

### `cwe_origen`

De dónde sale `cwe`: `fuente` si lo trae la fuente (CodeQL, KICS, CVEfixes y CrossVul), `propuesto_a5` si lo propone la tabla de A5 (Bandit y VAmPI), `propuesto_equipo` en los casos controlados, o vacío en el código común.

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los valores permitidos o vacío
- **Valores permitidos:** `(vacío)`, `fuente`, `propuesto_a5`, `propuesto_equipo`
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1585 con valor, 334 vacíos; 4 distintos; frecuencias: `fuente` 1491, `(vacío)` 334, `propuesto_equipo` 80, `propuesto_a5` 14

### `owasp_2025`

Categoría OWASP Top 10:2025. **Parte multietiqueta del objetivo** junto con `api_2023`. **Vacío = ninguna**: todo fragmento no vulnerable. Las categorías salen del CWE a través de `docs/owasp/tabla_cwe_owasp.csv`, limitadas a las evaluadas: A01, A02, A04, A05 y A07. Hoy ninguna fila lleva más de un código en esta columna.

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** objetivo
- **Formato / valores:** `A0n:2025` o vacío
- **Valores permitidos:** `(vacío)`, `A01:2025`, `A02:2025`, `A04:2025`, `A05:2025`, `A07:2025`
- **Origen:** pestaña «Categorías» del Excel del equipo
- **Observado:** 1055 con valor, 864 vacíos; 6 distintos; frecuencias: `(vacío)` 864, `A05:2025` 449, `A01:2025` 367, `A04:2025` 85, `A07:2025` 84, `A02:2025` 70

### `api_2023`

Categoría OWASP API Security Top 10:2023. Segunda parte del objetivo multietiqueta. **Vacío = ninguna.** Las categorías evaluadas son API2, API4, API7 y API8. API3 ya no está evaluada en el v1.

- **Tipo:** texto · **Rol:** etiqueta · **Uso en el modelo:** objetivo
- **Formato / valores:** `APIn:2023` o vacío
- **Valores permitidos:** `(vacío)`, `API2:2023`, `API4:2023`, `API7:2023`, `API8:2023`
- **Origen:** pestaña «Categorías» del Excel del equipo
- **Observado:** 256 con valor, 1663 vacíos; 5 distintos; frecuencias: `(vacío)` 1663, `API2:2023` 77, `API4:2023` 68, `API8:2023` 61, `API7:2023` 50

### `confianza_etiqueta`

Fiabilidad de la etiqueta. `alta`: marca de herramienta o caso positivo/negativo de KICS (del v0). `media`: vulnerable porque el commit de corrección lo tocó (CVEfixes/CrossVul). `corregida`: versión después de la corrección. `comun`: código de librería que no tocó ninguna corrección (no revisado). `controlado`: caso escrito por el equipo (API4).

- **Tipo:** texto · **Rol:** calidad · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** uno de los valores permitidos
- **Valores permitidos:** `alta`, `comun`, `controlado`, `corregida`, `media`
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 5 distintos; frecuencias: `alta` 618, `media` 562, `comun` 334, `corregida` 325, `controlado` 80

### `metodo_etiqueta`

Cómo se decidió `vulnerable`. Los métodos del v0: `marca_en_comentario`, `positive/negative`, `rama_if_vuln`, `lectura_manual`. Los nuevos: `metodo_tocado_por_la_correccion` (método de CVEfixes tocado por la corrección), `fragmento_cambiado_por_la_correccion` (fragmento de archivo que cambió), `fragmento_corregido` (versión post-corrección de fragmento de archivo), `version_corregida_realineada` (versión corregida de un método CVEfixes), `codigo_de_libreria_sin_revisar` (código común de npm/pip), `fragmento_sin_cambios_en_archivo_corregido` (código común de CrossVul; hoy no entra ninguno), `caso_controlado_vulnerable` y `caso_controlado_corregido` (pares escritos por el equipo). El sufijo `|fusionado` indica fragmentos cortos unidos.

- **Tipo:** texto · **Rol:** calidad · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** método, con `|fusionado` opcional
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 12 distintos; frecuencias: `marca_en_comentario` 520, `codigo_de_libreria_sin_revisar` 334, `fragmento_corregido` 321, `metodo_tocado_por_la_correccion` 319, `fragmento_cambiado_por_la_correccion` 243, `positive/negative` 68, `caso_controlado_vulnerable` 40, `caso_controlado_corregido` 40, `marca_en_comentario|fusionado` 26, `version_corregida_realineada` 4, `rama_if_vuln` 2, `lectura_manual` 2

### `par_id`

Une la versión vulnerable y la corregida. `controlado:<archivo>:<n.º>` y `cvefixes:<hash_codigo del vulnerable>` unen dos filas. `crossvul:<huella>` une **todos** los fragmentos que cambiaron en un archivo, vulnerables y corregidos (hasta 10 filas). `vampi:…` viene del v0, cuya versión segura quedó en `dataset_v0_dudosos.csv`. Algunos pares tienen un solo miembro: el otro se descartó como duplicado, o la corrección solo borró código. **Vacío** en el resto.

- **Tipo:** texto · **Rol:** calidad · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** `<fuente>:<clave>` o vacío
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 655 con valor, 1264 vacíos; 216 distintos

### `cve_id`

Identificador CVE del commit de corrección. Solo lo trae CVEfixes; **vacío** en las demás fuentes (también en CrossVul, cuyo extracto no lo incluye). No usar como entrada: equivale a la etiqueta.

- **Tipo:** texto · **Rol:** calidad · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** `CVE-AAAA-NNNN` o vacío
- **Origen:** columna `cve_id` de CVEfixes
- **Observado:** 323 con valor, 1596 vacíos; 234 distintos

### `n_lineas`

Líneas no vacías de `codigo` (ya sin comentarios). No es `linea_fin - linea_inicio + 1`. **Vale 1 en los métodos de CVEfixes**, que vienen aplanados en una sola línea, y en algunas sentencias sueltas de CrossVul.

- **Tipo:** entero · **Rol:** entrada · **Uso en el modelo:** entrada auxiliar
- **Formato / valores:** entre 1 y 60
- **Origen:** calculado sobre `codigo`
- **Observado:** 1919 con valor, 0 vacíos; 57 distintos; mín 1, máx 60

### `hash_codigo`

Huella del código: SHA-1 truncado a 16 caracteres, calculado sobre `codigo` con todos los espacios y saltos de línea reducidos a un espacio. **Único en el dataset** (los duplicados exactos se descartaron) y estable entre versiones: es la clave para seguir un fragmento. No es un uso de seguridad.

- **Tipo:** texto · **Rol:** identificador · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** 16 caracteres hexadecimales
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 1919 distintos

### `nombre_delata_etiqueta`

1 si `codigo` contiene un identificador que empieza por `bad`, `good`, `vuln` o `vulnerable` (sin distinguir mayúsculas): el nombre regala la etiqueta. Solo se marca; `normalizar_codigo` los borra al inferir.

- **Tipo:** entero (0/1) · **Rol:** calidad · **Uso en el modelo:** NO usar como entrada
- **Formato / valores:** 0 o 1
- **Valores permitidos:** `0`, `1`
- **Origen:** scripts/construir_dataset_v1.py
- **Observado:** 1919 con valor, 0 vacíos; 2 distintos; mín 0, máx 1

### `codigo`

**Fragmento de código, sin comentarios ni líneas vacías.** Los comentarios se quitan porque en las fuentes la etiqueta viaja escrita en ellos. Una función o método, o un grupo de sentencias sin línea en blanco entre ellas (≤ 60 líneas); los Dockerfile y docker-compose son un fragmento entero. Los métodos de CVEfixes vienen aplanados en una línea (así los da la fuente).

- **Tipo:** texto (varias líneas) · **Rol:** entrada · **Uso en el modelo:** entrada
- **Formato / valores:** UTF-8, saltos de línea `\n` dentro del campo
- **Origen:** src/vulnminer/fragmentos.py
- **Observado:** 1919 con valor, 0 vacíos; 1919 distintos; longitud máx 6339 caracteres

## Catálogo de temas (`tema`)

| Tema | Qué ilustra | CWE | Categorías (equipo) | Vulnerables | No vulnerables | Lenguajes |
|---|---|---|---|---|---|---|
| `path_traversal` | Ruta de archivo construida con datos del usuario sin normalizar ni limitar al directorio base (`open(BASE + nombre)`); incluye extraer tar/zip con rutas relativas. | CWE-22; CWE-59 | 
A01:2025, A01:2025 | 162 | 17 | javascript, python |
| `ssrf` | La petición HTTP del servidor usa una URL o un host controlado por el usuario (`requests.get(request.args['url'])`, `axios.get(req.query.url)`). | CWE-918 | 
A01:2025, 
API7:2023, A01:2025 | 50 | 2 | javascript, python, typescript |
| `cors_abierto` | Política CORS permisiva: `*`, `origin: true`, origen reflejado o controlado por el usuario. | CWE-942 | 
A02:2025, 
API8:2023, A02:2025 | 9 | 3 | javascript, python |
| `debug_activo` | Aplicación lanzada en modo depuración (`app.run(debug=True)`). | CWE-215; CWE-489 | 
A02:2025, 
API8:2023, A02:2025 | 3 | 1 | python |
| `contenedor_inseguro` | Dockerfile o docker-compose inseguros: sin `USER` o con root al final, `sudo`, puerto 22, contenedor privilegiado, socket de Docker montado, capacidades sin restringir, volúmenes sensibles o espacios de nombres del host compartidos. | CWE-250; CWE-284; CWE-400; CWE-440; CWE-668; CWE-710 | 
A02:2025, 
API8:2023, A02:2025 | 40 | 28 | docker-compose, dockerfile |
| `cripto_debil` | Algoritmo, tamaño de clave o protocolo débil o roto (MD5, SHA-1, DES, claves cortas, SSL/TLS antiguos). | CWE-326; CWE-327 | 
A04:2025, A04:2025 | 55 | 9 | javascript, python |
| `aleatoriedad_insegura` | Valor sensible generado con un generador no criptográfico (`Math.random()`, `random`). | CWE-330; CWE-338 | 
A04:2025, A04:2025 | 20 | 1 | javascript, python |
| `inyeccion_sql` | Consulta SQL armada concatenando o formateando datos externos en vez de usar parámetros. | CWE-89 | 
A05:2025, A05:2025 | 79 | 11 | javascript, python, typescript |
| `inyeccion_comandos` | Datos externos llegan a una orden del sistema (`os.system`, `child_process.exec`, `subprocess` con shell). | CWE-77; CWE-78; CWE-88 | 
A05:2025, A05:2025 | 120 | 6 | javascript, python, typescript |
| `inyeccion_codigo` | Datos externos se evalúan como código (`eval`, `exec`, `new Function`, plantillas de código). | CWE-94 | 
A05:2025, A05:2025 | 55 | 2 | javascript, python |
| `xss` | Datos externos se escriben en HTML sin escapar (`res.send(req.params.x)`, plantillas sin escape). | CWE-79 | 
A05:2025, A05:2025 | 176 | 7 | javascript, python, typescript |
| `credenciales_en_codigo` | Contraseñas, tokens o claves escritos en el código fuente (`password = '…'`, `SECRET_KEY = 'random'`). | CWE-798 | 
A07:2025, 
API2:2023, A07:2025 | 27 | 1 | javascript, python |
| `jwt_sin_verificar` | Token JWT aceptado sin verificar la firma (clave vacía o indefinida, algoritmo `none`). | CWE-347 | 
API2:2023, A07:2025 | 1 | 0 | javascript |
| `enumeracion_usuarios` | Respuestas distintas revelan si un usuario existe o si solo la contraseña es la incorrecta. | CWE-204 | 
API2:2023, A07:2025 | 1 | 0 | python |
| `codigo_comun` | Código de librería npm o pip que no ha tocado ningún commit de corrección. No es vulnerable (etiqueta 0). |  |  | 0 | 334 | javascript |
| `autenticacion` | Autenticación débil o ausente: credenciales sin verificar, sesión sin expiración o sin MFA. | CWE-287 | 
A07:2025, 
API2:2023, A07:2025 | 28 | 0 | javascript, python |
| `certificado_sin_validar` | Conexión TLS/SSL sin verificar el certificado del servidor (`verify=False`, `SSLContext` inseguro). | CWE-295 | 
A07:2025, A07:2025 | 7 | 0 | javascript, python |
| `consumo_de_recursos` | Ausencia de límite de recursos: sin `LIMIT`, sin timeout, sin tope de tamaño (CWE-400 / CWE-770). | CWE-400; CWE-770 | 
API4:2023 | 68 | 0 | javascript, python |
| `control_de_acceso` | Autorización ausente o incorrecta: acceso a recursos sin comprobar el rol o identidad del usuario. | CWE-284; CWE-285; CWE-639; CWE-862; CWE-863 | 
A01:2025, A01:2025 | 34 | 0 | javascript, python |
| `corregido` | Versión segura de un fragmento de CrossVul o CVEfixes (etiqueta 0 en el par vulnerable/corregido). | CWE-22; CWE-59; CWE-74; CWE-77; CWE-78; CWE-79; CWE-89; CWE-91; CWE-94; CWE-116; CWE-200; CWE-284; CWE-287; CWE-295; CWE-326; CWE-331; CWE-346; CWE-347; CWE-352; CWE-400; CWE-444; CWE-601; CWE-611; CWE-668; CWE-770; CWE-776; CWE-863 |  | 0 | 365 | javascript, python |
| `csrf` | Falta de protección contra CSRF: formulario o endpoint sin token o sin comprobación de origen. | CWE-352 | 
A01:2025, A01:2025 | 31 | 0 | javascript, python |
| `error_con_informacion` | Mensajes de error que revelan detalles internos: traza de pila, ruta de archivo, versión del servidor. | CWE-209 | 
API8:2023 | 2 | 0 | python |
| `exposicion_de_datos` | Datos sensibles expuestos en logs, respuestas o almacenamiento sin cifrar. | CWE-200 | 
A01:2025, A01:2025 | 33 | 0 | javascript, python |
| `firma_sin_verificar` | Firma criptográfica aceptada sin comprobar (distinto de JWT: firma XML, SAML, etc.). | CWE-347 | 
A04:2025, A04:2025 | 9 | 0 | javascript, python |
| `inyeccion` | Inyección genérica: datos externos llegan a un intérprete sin sanitizar (categoría amplia de CrossVul). | CWE-74; CWE-116 | 
A05:2025, A05:2025 | 18 | 0 | javascript, python |
| `otro` | Vulnerabilidad no clasificada en los temas anteriores (CWE sin categoría evaluada en el dataset). | CWE-91; CWE-331; CWE-346; CWE-377; CWE-521; CWE-526; CWE-614; CWE-620; CWE-640; CWE-668; CWE-732; CWE-776 | 
A01:2025, 
A02:2025, 
A04:2025, 
A05:2025, 
A07:2025, 
API2:2023, A07:2025 | 32 | 0 | javascript, python |
| `redireccion_abierta` | Redireccionamiento a una URL controlada por el usuario sin validar el destino. | CWE-601 | 
A01:2025, A01:2025 | 48 | 0 | javascript, python |
| `request_smuggling` | Manipulación de cabeceras HTTP para insertar peticiones adicionales (CWE-444). | CWE-444 | 
API8:2023 | 7 | 0 | javascript, python |
| `sesion` | Gestión insegura de sesión: ID predecible, sin expiración, sin `Secure`/`HttpOnly`. | CWE-384; CWE-613 | 
A07:2025, 
API2:2023, A07:2025 | 9 | 0 | javascript, python |
| `xxe` | XML External Entity: procesador XML que resuelve entidades externas con datos del usuario. | CWE-611 | 
A02:2025, A02:2025 | 8 | 0 | python |

## Catálogo de categorías OWASP en el dataset

| Código | Nombre (PDF) | Nombre oficial | Fragmentos vulnerables |
|---|---|---|---|
| `A01:2025` | Pérdida de control de acceso | Broken Access Control | 367 |
| `A02:2025` | Configuración de seguridad incorrecta | Security Misconfiguration | 70 |
| `A04:2025` | Fallas criptográficas | Cryptographic Failures | 85 |
| `A05:2025` | Inyección | Injection | 449 |
| `A07:2025` | Fallas de autenticación | Authentication Failures | 84 |
| `API2:2023` | Autenticación incorrecta | Broken Authentication | 77 |
| `API4:2023` | Consumo ilimitado de recursos | Unrestricted Resource Consumption | 68 |
| `API7:2023` | Falsificación de solicitudes del lado del servidor | Server Side Request Forgery | 50 |
| `API8:2023` | Configuración de seguridad incorrecta | Security Misconfiguration | 61 |

Las otras 11 categorías de los dos estándares **no están evaluadas** (ver `docs/owasp/tabla_cwe_owasp.csv`). API3:2023 se quitó del v1 (el único fragmento era CWE-915 y no había datos suficientes).

## Motivos de descarte

El script `scripts/construir_dataset_v1.py` descartó **42342 registros** antes de llegar a las 1919 filas finales:

| Motivo | Significado | Filas descartadas |
|---|---|---|
| `corregido_de_un_par_no_elegido` | La versión post-corrección de un par cuyo vulnerable no entró (tope de categoría o repositorio). | 62 |
| `crossvul_cambios_fuera_de_1_a_3` | Archivo de CrossVul con más de 3 fragmentos que cambian entre la versión vulnerable y la corregida: se considera una refactorización. | 63 |
| `crossvul_sin_categoria_evaluada` | Archivo de CrossVul cuyo CWE no cae en ninguna de las 9 categorías evaluadas. | 200 |
| `cvefixes_javascript_comentario_no_limpiable` | Método de CVEfixes JS aplanado con un `//` real, que se comería el resto del método (los `/* */` sí se quitan). | 0 |
| `cvefixes_javascript_commit_con_demasiados_metodos` | Commit de CVEfixes JS que toca más de 3 métodos: la etiqueta 'método tocado por la corrección' es demasiado ruidosa. | 1389 |
| `cvefixes_javascript_cwe_nvd_sin_informacion` | CWE de NVD es `NVD-CWE-noinfo`, `NVD-CWE-Other` o genérico (CWE-20, CWE-264, CWE-254, CWE-16): no es asignable a ninguna categoría. | 56 |
| `cvefixes_javascript_igual_a_un_patch` | El método es idéntico al `patch`: la corrección no lo cambió, así que la etiqueta 'tocado' es incorrecta. | 12 |
| `cvefixes_javascript_longitud_fuera_de_rango` | Método de CVEfixes JS de menos de 40 o más de 6000 caracteres. | 504 |
| `cvefixes_javascript_minificado` | Archivo `.min.js` (minificado): el código es ilegible y no sirve para entrenar. | 37342 |
| `cvefixes_javascript_sin_categoria_evaluada` | CWE de CVEfixes JS no cae en ninguna de las 9 categorías evaluadas. | 108 |
| `cvefixes_javascript_test` | El nombre del método contiene `test`, o el del archivo contiene `test` o `spec`. | 168 |
| `cvefixes_python_comentario_no_limpiable` | Método de CVEfixes Python aplanado con un comentario `#` real (detectado con `tokenize`), que se come el resto del método. | 211 |
| `cvefixes_python_commit_con_demasiados_metodos` | Commit de CVEfixes Python que toca más de 3 métodos. | 938 |
| `cvefixes_python_cwe_nvd_sin_informacion` | CWE de NVD es `NVD-CWE-noinfo`, `NVD-CWE-Other` o genérico. | 103 |
| `cvefixes_python_igual_a_un_patch` | El método es idéntico al `patch`: la corrección no lo cambió. | 10 |
| `cvefixes_python_longitud_fuera_de_rango` | Método de CVEfixes Python de menos de 40 o más de 6000 caracteres. | 6 |
| `cvefixes_python_minificado` | Archivo con `.min.` en el nombre (minificado). | 0 |
| `cvefixes_python_sin_categoria_evaluada` | CWE de CVEfixes Python no cae en ninguna de las 9 categorías evaluadas. | 67 |
| `cvefixes_python_test` | El nombre del archivo o del método indica que es un test. | 803 |
| `duplicado_exacto` | Mismo `hash_codigo` que otro fragmento ya presente (se queda el primero, y el v0 va primero). | 33 |
| `mismo_codigo_con_etiquetas_distintas` | Mismo código con etiquetas (`vulnerable`) contradictorias: se quitan todos. | 4 |
| `tope_categoria` | Vulnerable nuevo que superaría el tope de 450 filas de alguna de sus categorías (sobre todo A05). | 262 |
| `v0_api3_fuera_de_alcance` | El único fragmento de API3:2023 del v0 (CWE-915): API3 pasa a 'no evaluada' en el v1. | 1 |

## Archivos relacionados

- `dataset_v0.csv` (619 filas): primera versión. Las filas de confianza `alta` del v0 entran íntegramente en el v1.
- `dataset_v1_resumen.json`: semillas, cifras por fuente/lenguaje/categoría/partición y cuenta de descartes.
