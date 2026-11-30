# vulnminer — Informe técnico

## 1. Problema

Las arquitecturas de microservicios distribuyen la lógica de una aplicación entre
varios servicios, lenguajes y archivos de configuración. Esa heterogeneidad dificulta
revisar manualmente patrones relacionados con vulnerabilidades, especialmente cuando
el análisis debe considerar simultáneamente código Python, JavaScript y configuraciones
de despliegue.

El proyecto desarrolla una herramienta reproducible que divide un proyecto en
fragmentos, extrae una representación numérica del código y clasifica patrones de
vulnerabilidad con las categorías acordadas de OWASP Top 10:2025 y OWASP API Security
Top 10:2023. La herramienta complementa la predicción con ubicación, evidencia, CWE,
severidad estimada y recomendaciones de remediación.

El resultado no pretende confirmar una vulnerabilidad por sí solo. Cada detección se
marca como potencial y debe revisarse con el contexto del servicio y de su ejecución.

## 2. Objetivos

### Objetivo general

Construir una herramienta CLI que analice proyectos de microservicios y clasifique
fragmentos de código según patrones de vulnerabilidad asociados con OWASP.

### Objetivos específicos

- Preparar un dataset reproducible de fragmentos vulnerables y seguros.
- Construir un pipeline TF-IDF y un clasificador multilabel.
- Detectar automáticamente archivos y tecnologías soportadas.
- Generar reportes JSON y HTML por microservicio y categoría.
- Documentar limitaciones, evidencia y estado de verificación de cada hallazgo.

## 3. Metodología SEMMA

### 3.1 Sample

Se recopilaron casos públicos de herramientas de análisis y aplicaciones vulnerables
didácticas. Cada registro representa un fragmento de código. El dataset contiene
lenguaje, procedencia, rango de líneas, vulnerabilidad, CWE, categorías OWASP,
confianza y método de etiquetado. La tabla CWE–OWASP se mantiene versionada en
`docs/owasp/tabla_cwe_owasp.csv`.

La evidencia está en `notebooks/01_sample.ipynb`:
- fuentes y licencias;
- condiciones mínimas: 1919 registros, de los cuales 787 son no vulnerables;
- partición 69,7 / 15,0 / 15,3 % por grupos, sin grupos ni pares repartidos entre particiones;
- justificación del muestreo, con los descartes por motivo.

### 3.2 Explore

El análisis está en `notebooks/02_explore.ipynb`, con las cinco visualizaciones mínimas
interpretadas. Resultados principales sobre el dataset v1:

- 1919 registros: 1132 vulnerables y 787 no vulnerables (59 / 41 %, igual en train, val y test).
- Lenguajes: JavaScript 51 %, Python 45 % y configuraciones 3,5 %. TypeScript solo tiene 15 registros (todos
  vulnerables), y Java y `application.yml` no tienen ninguno.
- Representación por categoría: A05 (449) y A01 (367) dominan; la menos representada es API7 (50), con 9 veces menos
  registros que A05. Once categorías no tienen registros y se declaran no evaluadas.
- Calidad:
  - no hay duplicados exactos ni casi duplicados entre particiones;
  - los vacíos se deben al diseño de cada fuente;
  - las 120 diferencias CWE → OWASP corresponden a reglas documentadas del equipo (API2 = A07, API8 = A02).
- Sesgos:
  - la longitud delata la fuente (los métodos de CVEfixes vienen en una línea);
  - las pruebas de CodeQL son el 28 % del dataset;
  - las características temáticas sugeridas por el enunciado aparecen casi por igual en las dos clases, lo que justifica
    usar n-gramas TF-IDF en la fase Modify.

### 3.3 Modify

La limpieza de comentarios y la fragmentación se centralizan en
`src/vulnminer/fragmentos.py`, de modo que el dataset y la CLI procesan el código con
la misma regla. El baseline usa TF-IDF sobre el código sin comentarios y conserva las
etiquetas OWASP como multilabel. Las transformaciones deben ejecutarse mediante los
scripts versionados y no manualmente.

`notebooks/03_modify.ipynb` muestra cada paso:
- limpieza y normalización: comentarios, nombres que delatan la etiqueta, minúsculas y espacios;
- tokenización: palabras de 1-2 y n-gramas de caracteres de 3-5;
- la **matriz de características** del modelo: 1919 × 70 825 columnas TF-IDF, con densidad del 0,73 %;
- el tratamiento del desbalance (`class_weight` balanceado y umbral por categoría);
- la independencia de los conjuntos;
- la justificación de cada transformación.

Como extractor complementario (RF04), `src/vulnminer/reglas.py` define reglas de análisis estático. En el dataset son
precisas: entre el 68 % y el 100 % de sus apariciones son vulnerables. Pero solo cubren el 26 % de los vulnerables, y eso
justifica que el componente central sea el modelo.

### 3.4 Model

El modelo que usa la CLI es la versión `0.3.0`. Su representación es un TF-IDF de palabras (1-2) y de
n-gramas de caracteres (3-5) sobre el código normalizado. La normalización borra los identificadores
que delatan la etiqueta (`bad_`, `vuln`, `hardcoded`…). Sobre esa representación hay un
`OneVsRestClassifier` de regresiones logísticas (C = 10, balanceadas), una compuerta binaria
vulnerable / no vulnerable y un umbral por categoría ajustado en validación. Se serializa en
`models/vulnminer_baseline.joblib` y la CLI lo carga sin reentrenar.

Se entrenó con train + val del dataset v1 (1625 de 1919 fragmentos; test no participa) en nueve
categorías: A01, A02, A04, A05, A07, API2, API4, API7 y API8. API3 pasó a «no evaluada»: tenía un solo
ejemplo. API4 entró con 40 pares de casos controlados.

El ajuste (`scripts/ajustar_modelo.py`) usa solo train, con `StratifiedGroupKFold` de 5 pliegues
agrupado por proyecto o archivo. Compara representaciones y cuatro algoritmos: regresión logística,
LinearSVC, SVM con calibración de Platt y Random Forest. Los umbrales y la compuerta se fijan en val.
Test se usó una sola vez (`scripts/evaluar_modelos.py`). La semilla es 0 en todos los pasos. El detalle
está en `docs/modelo/ajuste_modelo.md`, `docs/modelo/evaluacion_modelos.md` y
`notebooks/04b_model_v1.ipynb`.

**Explicabilidad.** Cada hallazgo de la CLI trae, además de la línea señalada por oclusión, los tokens
que más pesaron, calculados con SHAP lineal (exacto para la regresión logística). Con `--explain lime`
se calculan con LIME. El análisis global está en `notebooks/05_explicabilidad.ipynb`.

### 3.5 Assess

La evaluación está en `notebooks/06_assess.ipynb`. Se hizo sobre test (294 fragmentos que no se usaron ni al entrenar ni al
ajustar el modelo).

- Métricas: F1 macro 0,485, F1 micro 0,614, Hamming 0,05 y exactitud de subconjunto 0,68.
- Matrices de confusión:
  - detección: 110 vulnerables detectados, 109 no vulnerables bien descartados, 64 falsos negativos y 11 falsos positivos;
  - una matriz por categoría y una entre categorías: la confusión principal es A01 → A05 (12 casos).
- Errores:
  - la mitad de los falsos negativos los frena la compuerta binaria;
  - los falsos negativos se concentran en CrossVul y CVEfixes, cuya etiqueta es de confianza media;
  - los falsos positivos son versiones corregidas que conservan el vocabulario del tema y código de librerías.
- Por fuente: el recall va de 0,89 en CodeQL a 0,49 en CVEfixes y 0,22 en CrossVul.
- Sobreajuste: F1 macro 0,94 en los datos vistos frente a 0,48 en test. La validación cruzada agrupada había estimado
  0,47, así que la estimación fue fiel; la brecha viene de la memorización (notebook 05).
- Pruebas de la CLI:
  - en el demo (5 microservicios y un docker-compose), detecta 9 de los 12 casos puestos a propósito y las 9 categorías
    evaluadas tienen al menos un hallazgo;
  - los 6 falsos positivos del demo no tienen ningún indicador estático que coincida, y los 9 aciertos sí;
  - en el código propio de vulnminer, 18 de 313 fragmentos salen marcados (5,8 %).

- Proyectos externos (§5.2): crAPI, NodeGoat, DVNA y PyGoat, ninguno usado al entrenar. Entre el 50 y el 61 % de los
  hallazgos quedan como pendientes de revisión, frente a 2 de 16 en el demo. Detecta la inyección SQL y la de comandos
  de DVNA, pero no la inyección SQL ni el SSRF de crAPI ni el `eval` de NodeGoat.

## 4. Arquitectura de la solución

1. La CLI recibe la raíz del proyecto y los estándares solicitados.
2. El descubridor identifica los microservicios, los archivos Python, JavaScript/TypeScript y las configuraciones.
   Dependencias, OpenAPI, `application.yml`/`.properties` y Java se cuentan, pero no se clasifican.
3. El fragmentador divide cada archivo usando la misma lógica del dataset.
4. El predictor aplica el pipeline serializado y obtiene etiquetas multilabel con su confianza.
5. El análisis estático complementario (`reglas.py`) añade a cada hallazgo los patrones inseguros que encuentra, con su
   línea y CWE, e indica si coinciden con la categoría del modelo. No asigna categorías.
6. El enriquecedor calcula el CWE: el de las reglas que coinciden y el de los fragmentos de entrenamiento más parecidos.
   También calcula la severidad estimada y la recomendación.
7. Los renderizadores producen el JSON, el HTML (por microservicio y por categoría) y el resumen de consola.

## 5. Experimentos y resultados

Cada resultado indica el dataset, la partición, el algoritmo, el umbral y la fecha de ejecución.

### 5.1 Model (Zaith)

Dataset v1 (1919 fragmentos: train 1337, val 288, test 294), modelo `0.3.0`, umbrales por categoría
ajustados en val. Ejecución del 27 de noviembre de 2026 con Python 3.14.7 y scikit-learn 1.8.0, semilla 0.

**Comparación de algoritmos en test.** Cada algoritmo se entrenó en train con su umbral ajustado en val.
El puntaje es la media de F1 macro y F1 «no vulnerable».

| Modelo | Puntaje | F1 macro | F1 no vulnerable | Brier medio |
|---|---|---|---|---|
| Regresión logística (C = 10) | 0,587 | 0,453 | 0,721 | 0,042 |
| LinearSVC (C = 0,1) | 0,578 | 0,414 | 0,741 | 0,124 |
| SVM calibrado (C = 0,1) | 0,552 | 0,392 | 0,713 | 0,048 |
| Random Forest (300 árboles) | 0,547 | 0,354 | 0,739 | 0,049 |

**Modelo final (train + val) en test.** F1 macro 0,485, F1 «no vulnerable» 0,744, F1 «vulnerable»
0,746 y Brier medio 0,040. Solo 11 de los 120 fragmentos no vulnerables reciben alguna categoría (9 %).
En cambio, 64 de los 174 vulnerables no reciben ninguna (recall 0,63).

| Categoría | Precisión | Recall | F1 | Soporte |
|---|---|---|---|---|
| A01:2025 | 0,87 | 0,49 | 0,63 | 55 |
| A02:2025 | 1,00 | 0,36 | 0,53 | 11 |
| A04:2025 | 0,75 | 0,86 | 0,80 | 14 |
| A05:2025 | 0,74 | 0,72 | 0,73 | 68 |
| A07:2025 | 0,50 | 0,15 | 0,24 | 13 |
| API2:2023 | 0,33 | 0,17 | 0,22 | 12 |
| API4:2023 | 0,75 | 0,30 | 0,43 | 10 |
| API7:2023 | 0,50 | 0,10 | 0,17 | 10 |
| API8:2023 | 1,00 | 0,44 | 0,62 | 9 |

**Frente al modelo anterior (`0.2.0`, LinearSVC del dataset v0) en el mismo test:**
- El F1 de «no vulnerable» sube de 0,528 a 0,744. Los falsos positivos sobre código no vulnerable bajan
  de 69 a 11.
- En F1 macro de las 8 categorías comunes, el `0.2.0` queda algo por encima (0,515 frente a 0,492). Ese
  modelo tiene ventaja: entrenó con filas del v0 que ahora están en test.

**Prueba con la CLI.**
- En `samples/demo_microservices` (5 microservicios y un docker-compose, con 12 casos puestos a propósito) el `0.3.0`
  da 16 hallazgos. Detecta 9 de los 12 casos, y los 9 tienen una regla estática que coincide. Los otros 7 hallazgos son
  errores: 6 falsos positivos y el caso de `users`, que sale con la categoría equivocada. La regla de «pendiente de
  revisión» marca 2 de esos 7 errores y ningún acierto. Cuando el demo tenía solo 2 microservicios, el `0.2.0` daba 4
  hallazgos (3 A02/API8 falsos y el A05 real) y el `0.3.0`, 2.
- En el código propio de vulnminer (313 fragmentos, sin vulnerabilidades conocidas y no usado al entrenar) salen 18
  hallazgos (5,8 %), y 13 de ellos tienen confianza menor que 0,5. Con el `0.2.0` eran 44 (16 %), medidos sobre una
  versión anterior del código (274 fragmentos).

**Explicabilidad (notebook 05).**
- La línea que señala la oclusión contiene alguna de las tres palabras principales de SHAP en el 95 %
  de los fragmentos de test, y de LIME en el 97 %.
- SHAP muestra memorización. En 7 de 9 categorías, la mayoría de los 10 tokens con más peso vienen de 1
  o 2 proyectos:
  - `hgfedcba` es el token n.º 1 de A07 y API2;
  - A02 y API8 aprenden el Dockerfile de ejemplo de KICS;
  - API7 aprende las pruebas de CodeQL.
- Esto explica el bajo F1 de A07, API2 y API7.

### 5.2 Pruebas en proyectos externos

Modelo `0.3.0` con los umbrales por defecto. Ejecución del 30 de noviembre de 2026 con scikit-learn 1.9.1: el modelo se
serializó con la 1.8.0, y la carga avisa de la diferencia de versión. Ninguno de los cuatro proyectos aparece en
`dataset_v1.csv`. NodeGoat y DVNA son monolitos, así que se escanearon juntos desde una carpeta que los contiene, para
que cada uno cuente como microservicio.

| Proyecto | Microservicios | Archivos analizados | Sin modelo | Fuera de microservicios | Fragmentos | Hallazgos | Pendientes de revisión | Con regla que coincide |
|---|---|---|---|---|---|---|---|---|
| OWASP crAPI | 7 | 168 | 101 | 1 | 1107 | 207 | 127 (61 %) | 14 (7 %) |
| NodeGoat + DVNA | 2 | 68 | 2 | 0 | 212 | 72 (46 + 26) | 43 (60 %) | 15 (21 %) |
| PyGoat | 24 | 85 | 24 | 84 | 386 | 171 | 86 (50 %) | 40 (23 %) |

Revisión de las vulnerabilidades conocidas de cada proyecto:

- **DVNA.** Detecta la inyección SQL por concatenación (`core/appHandler.js:10`) y la inyección de comandos
  (`core/appHandler.js:39`), ambas como A05 y con una regla que coincide.
- **NodeGoat.** No detecta el `eval(req.body…)` de `app/routes/contributions.js`, la inyección NoSQL con `$where` de
  `app/data/allocations-dao.js` ni la redirección abierta de `app/routes/index.js`: esos archivos no tienen ningún
  hallazgo.
- **NodeGoat y DVNA juntos.** 16 de los 72 hallazgos caen en librerías de terceros minificadas (`jquery.min.js`,
  `raphael-min.js`, `showdown.min.js`…), y en 6 de ellos una regla «coincide» por casualidad.
- **crAPI.** En `workshop` (Django) no detecta la inyección SQL por concatenación de `crapi/shop/views.py:388` ni el
  SSRF de `crapi/merchant/views.py:87`. Sí marca `CORS_ORIGIN_ALLOW_ALL = True` (A02/API8, confianza 0,97) y llamadas
  con `verify=False` (A07, con la regla `tls_sin_verificar`). El frontend React (`web`) concentra 127 de los 207
  hallazgos, 74 de ellos pendientes; el entrenamiento solo tuvo 15 fragmentos de TypeScript. Los servicios en Java
  (`identity`) y Go (`community`) se cuentan, pero no se clasifican.
- **PyGoat.** La aplicación principal (`introduction/`, donde está la mayoría de las lecciones) no tiene marcador de
  microservicio y queda fuera del análisis (84 archivos). De los 10 laboratorios dockerizados de categorías evaluadas, 8
  tienen al menos un hallazgo con la categoría esperada, y 5 tienen uno confirmado por una regla. No hay ninguno en
  `template_injection_lab` ni en `broken_access_lab`. La revisión es por laboratorio, no línea por línea. Además, 102 de
  los 171 hallazgos caen en laboratorios de categorías no evaluadas (XXE, deserialización, dependencias, registro
  insuficiente).

En total, de 11 vulnerabilidades conocidas revisadas línea por línea en crAPI, DVNA y NodeGoat, detecta 3, marca 2 con
la categoría equivocada y no marca 6. El detalle está en las secciones 7c a 7e de `notebooks/06_assess.ipynb`, y los
reportes, en `docs/evidencias/pruebas_externas/`.

En código real, el modelo detecta los patrones de libro (concatenación de SQL, `exec` con datos de la petición, CORS
abierto). En cambio, no detecta vulnerabilidades escritas de forma menos directa, y produce mucho ruido en frontend,
pruebas y librerías de terceros. La proporción de hallazgos pendientes (50–61 %) y la de confirmados por una regla
(7–23 %) son mucho peores que en el demo (2 de 16 y 9 de 16).

## 6. Limitaciones

**Del modelo**

- **Sobreajuste.** Es la limitación principal. El F1 macro es 0,94 sobre los datos de entrenamiento y 0,48 en test, el
  mismo valor que estimó la validación cruzada agrupada (0,47). El modelo memoriza valores y estilos de pocos proyectos:
  - en A07 y API2, el token con más peso es el valor `hgfedcba`, y su F1 baja de 0,88–0,89 a 0,24 y 0,22;
  - KICS domina A02 y API8, y CodeQL domina API7 (F1 0,17 en test).
- **El rendimiento cae con código real.** El recall de detección es 0,89 en CodeQL (patrones de libro), 0,49 en CVEfixes
  y 0,22 en CrossVul (commits de corrección reales). En un proyecto desconocido conviene esperar algo más cercano a las
  dos últimas cifras.
- **Es conservador.** Se priorizó no marcar código normal: la precisión de detección es 0,91, pero el 37 % de los
  vulnerables de test (64 de 174) no recibe ninguna categoría. Python se detecta peor que JavaScript (recall 0,46 frente
  a 0,73).
- **Patrones que no detecta.** En el demo no detecta un Dockerfile sin `USER` ni un secreto JWT escrito en el código.
  Además, marca como API4 rutas Express normales que leen `req.body` (4 falsos positivos): es el estilo de los casos
  controlados de API4, que el modelo memorizó.

**De los datos**

- API4 se mide sobre todo con 40 pares controlados escritos por el equipo, así que su F1 en test es optimista.
- La etiqueta de CVEfixes y CrossVul es «fragmento tocado por la corrección», no «fragmento vulnerable» (confianza
  `media`). Parte de los errores de esas fuentes puede ser ruido de la etiqueta.
- El JavaScript no vulnerable viene casi todo de librerías, y TypeScript solo tiene 15 registros (3 en test). No se
  puede concluir nada sobre TypeScript.
- La limpieza no quita los docstrings de Python, que provocan parte de los falsos positivos.

**Del alcance**

- Se evalúan 9 de las 20 categorías: A01, A02, A04, A05 y A07, y API2, API4, API7 y API8. Las demás, API3 entre
  ellas, figuran como no evaluadas en el reporte.
- Las dependencias, los OpenAPI, los `application.yml`/`.properties` y el código Java se descubren y se cuentan, pero no
  se clasifican.
- El análisis es estático. No reemplaza las pruebas dinámicas ni la revisión del despliegue, y no puede ver
  vulnerabilidades que dependen de la configuración en tiempo de ejecución.

**De la salida**

- Los hallazgos son potenciales; ninguno sale como vulnerabilidad confirmada. Las categorías y los CWE son candidatos y
  requieren revisión humana. Los CWE salen de las reglas que coinciden con el modelo o de los fragmentos de
  entrenamiento más parecidos.
- La regla de «pendiente de revisión» solo marca los hallazgos dudosos que ninguna regla estática confirma. En el demo
  marca 2 de los 7 errores. Los falsos positivos que el modelo da con mucha seguridad (los de API4) siguen saliendo como
  `potencial`.
- La severidad es una priorización por categoría, no una puntuación CVSS.
- Las reglas estáticas cubren solo el 26 % de los vulnerables del dataset. No tener una regla que coincida no significa
  que el hallazgo sea falso.
- Las reglas solo se aplican a los fragmentos que el modelo ya marcó, así que no pueden recuperar lo que el modelo no
  detecta. Por ejemplo, la inyección SQL por concatenación de crAPI no sale aunque la regla `sql_concatenado` la
  reconocería (§5.2).
- La CLI no excluye las librerías minificadas, las pruebas ni las migraciones. En ellas aparecen falsos positivos, y en
  el código minificado una regla puede «coincidir» por casualidad (§5.2).
- En proyectos cuya aplicación principal está en la raíz o en carpetas sin marcador (como PyGoat), esa parte queda
  fuera del análisis y solo se cuenta.

## 7. Conclusiones

**Cumplimiento de los objetivos específicos**

| Objetivo | Estado | Evidencia y límites |
|---|---|---|
| Preparar un dataset reproducible de fragmentos vulnerables y seguros | Cumplido | 1919 fragmentos (787 no vulnerables), particionados por grupos sin fugas entre train, val y test, y reconstruibles con los scripts versionados. Límites: la etiqueta de CVEfixes y CrossVul es de confianza media, API4 depende de casos escritos por el equipo y TypeScript solo tiene 15 registros. |
| Construir un pipeline TF-IDF y un clasificador multilabel | Cumplido | Se compararon cuatro algoritmos con validación cruzada agrupada. El modelo `0.3.0` (regresión logística con compuerta y umbral por categoría) se serializa y la CLI lo usa sin reentrenar. |
| Detectar automáticamente archivos y tecnologías soportadas | Cumplido, con alcance parcial | Descubre los microservicios y clasifica Python, JavaScript/TypeScript, Dockerfile y docker-compose. Java, OpenAPI, la configuración de Spring y las dependencias se cuentan, pero no se clasifican. El código que está en la raíz o en carpetas sin marcador queda fuera (PyGoat). |
| Generar reportes JSON y HTML por microservicio y categoría | Cumplido | Cada hallazgo trae microservicio, archivo, líneas, fragmento, categorías, CWE, severidad, confianza y recomendación, y el reporte incluye un resumen de las 20 categorías con su estado. |
| Documentar limitaciones, evidencia y estado de verificación | Cumplido | Cada hallazgo trae la línea que más pesó (oclusión), los tokens que más pesaron (SHAP o LIME), los indicadores estáticos que coinciden y un estado: `potencial` o `pendiente de revisión`. Las limitaciones están en la sección 6. |

**Lo que demostraron los experimentos**

- **El modelo generaliza de forma parcial y es conservador.** En test logra F1 macro 0,485, el mismo valor que estimó la
  validación cruzada agrupada (0,47), así que la estimación fue fiel. Marca poco código normal: el 9 % de los no
  vulnerables de test y el 5,8 % del código propio de vulnminer. Cuando marca, suele acertar (precisión de detección
  0,91), pero deja pasar el 37 % de los vulnerables.
- **Sirve como primer filtro en cinco categorías y no es fiable en otras tres.** Funciona razonablemente en A04 (F1
  0,80), A05 (0,73), A01 (0,63), API8 (0,62) y A02 (0,53). En A07 (0,24), API2 (0,22) y API7 (0,17) no es fiable, y el
  0,43 de API4 es optimista porque se mide sobre casos escritos por el equipo.
- **En el demo, la herramienta funciona de principio a fin.** Detecta 9 de los 12 casos puestos a propósito, con la
  línea, el CWE y una regla estática que coinciden, y cubre las 9 categorías evaluadas.
- **Las reglas estáticas son útiles para priorizar.** En el demo, los 9 aciertos tienen una regla que coincide y ningún
  falso positivo la tiene. Pero cubren solo el 26 % de los vulnerables del dataset, así que no sirven como detector
  principal.

**Lo que no se demostró**

- **El rendimiento en código real es bajo.** En los proyectos externos (crAPI, NodeGoat, DVNA y PyGoat), de 11
  vulnerabilidades conocidas detecta 3, marca 2 con la categoría equivocada y no marca 6, entre ellas la inyección SQL y
  el SSRF de crAPI. Entre el 50 y el 61 % de los hallazgos quedan como pendientes de revisión, frente a 2 de 16 en el
  demo. Es coherente con el recall por fuente del test: 0,89 en CodeQL (patrones de libro), pero 0,49 y 0,22 en commits
  reales de CVEfixes y CrossVul.
- **El sobreajuste es la limitación principal.** El F1 macro es 0,94 en los datos de entrenamiento y 0,48 en test. Según
  el análisis de explicabilidad, viene de memorizar valores y estilos de pocos proyectos (el token `hgfedcba` en A07 y
  API2, el Dockerfile de ejemplo de KICS en A02 y API8), no de un error de validación.
- **El alcance es parcial.** Se evalúan 9 de las 20 categorías, no se clasifican Java ni OpenAPI, y no se probó con un
  proyecto en NestJS o Spring Boot como el del escenario del enunciado.

**Valoración final**

vulnminer cumple los objetivos del laboratorio como herramienta reproducible: el dataset, el modelo, la CLI y los
reportes funcionan de principio a fin y se pueden reconstruir desde el repositorio. Como detector, su valor real es el
de un **primer filtro para priorizar la revisión**: encuentra los patrones directos (SQL concatenado, comandos con
`shell=True`, CORS abierto, criptografía débil) y da evidencia para revisarlos, pero deja pasar muchas vulnerabilidades
escritas de forma menos literal y genera ruido en código real. No reemplaza la revisión humana, el análisis de
dependencias ni las pruebas dinámicas, y por eso ningún hallazgo sale como confirmado.

**Trabajo futuro**, en orden de impacto:

1. Reducir la memorización: enmascarar los literales que parecen credenciales y limitar las filas por proyecto (CodeQL,
   KICS). Requiere reentrenar y decidir con validación.
2. Conseguir más pares vulnerable / corregido de código real revisados a mano, sobre todo de TypeScript, configuración y
   las categorías débiles (A07, API2, API7).
3. Mejorar la CLI sin reentrenar: excluir las librerías minificadas, las pruebas y las migraciones, y aplicar las reglas
   estáticas a todos los fragmentos para avisar de lo que el modelo deja pasar.
4. Ampliar el alcance: clasificar Java y OpenAPI, y evaluar las categorías que hoy no tienen datos.

## Anexo A. Evidencias

Capturas de la herramienta funcionando, tomadas el 30 de noviembre de 2026 sobre el repositorio y los proyectos
externos de la §5.2. Los archivos están en `docs/evidencias/capturas/`. Los reportes JSON completos de los proyectos
externos, con los commits y los comandos para repetir la prueba, están en `docs/evidencias/pruebas_externas/`.

**A.1 Instalación y pruebas**

![Figura A.1. Ayuda de la CLI](../evidencias/capturas/01_instalacion.png)

*Figura A.1.* `python -m vulnminer scan --help`: la CLI instalada, con sus opciones de estándares, formato, salida,
modelo, umbral y explicación.

![Figura A.2. Pruebas automáticas](../evidencias/capturas/02_pruebas.png)

*Figura A.2.* `python -m unittest discover -s tests -v`: las pruebas automáticas del proyecto pasan.

**A.2 Escaneo del proyecto de demostración**

![Figura A.3. Escaneo del demo en consola](../evidencias/capturas/03_demo_consola.png)

*Figura A.3.* `python -m vulnminer scan samples/demo_microservices --format json,html --output reportes`: resumen del
escaneo (5 microservicios, 16 hallazgos) y el primer hallazgo, con el fragmento, la línea señalada, la categoría, el
indicador estático que coincide y el estado.

![Figura A.4. Hallazgo pendiente de revisión](../evidencias/capturas/04_demo_pendiente.png)

*Figura A.4.* Un hallazgo que queda como `pendiente de revisión (evidencia insuficiente)`: el modelo duda (confianza
0,39) y ninguna regla estática lo confirma. Al final, las rutas de los reportes generados.

![Figura A.5. Resumen por categoría en el reporte HTML](../evidencias/capturas/05_demo_html_resumen.png)

*Figura A.5.* Reporte HTML: resumen de las 20 categorías con su estado (evaluada / no evaluada), los hallazgos por
microservicio y enlaces a cada uno.

![Figura A.6. Detalle de un hallazgo en el reporte HTML](../evidencias/capturas/06_demo_html_hallazgo.png)

*Figura A.6.* Reporte HTML: detalle de un hallazgo, con el fragmento de código y la línea que más pesó.

![Figura A.7. Hallazgo en el reporte JSON](../evidencias/capturas/07_demo_json.png)

*Figura A.7.* Reporte JSON: estructura de un hallazgo (identificador, microservicio, archivo, línea, código y líneas
relevantes).

**A.3 Proyectos externos**

![Figura A.8. Escaneo de crAPI](../evidencias/capturas/08_crapi_consola.png)

*Figura A.8.* `python -m vulnminer scan C:\pruebas\crAPI --format json,html --output C:\pruebas\reportes\crapi`:
resumen del escaneo de OWASP crAPI (7 microservicios, 207 hallazgos).

![Figura A.9. Inyección SQL detectada en DVNA](../evidencias/capturas/09_dvna_hallazgo.png)

*Figura A.9.* Reporte HTML de NodeGoat + DVNA: la inyección SQL por concatenación de `dvna/core/appHandler.js:10`,
detectada como A05:2025 y con el indicador estático `sql_concatenado`.

![Figura A.10. Comparación del demo con los proyectos externos](../evidencias/capturas/10_notebook_externos.png)

*Figura A.10.* `notebooks/06_assess.ipynb`, sección 7c: porcentaje de hallazgos pendientes de revisión y confirmados por
una regla en el demo y en los tres proyectos externos.
