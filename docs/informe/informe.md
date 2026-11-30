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
`docs/tabla_cwe_owasp.csv`.

La evidencia está en `notebooks/01_sample.ipynb`:
- fuentes y licencias;
- condiciones mínimas: 1919 registros, de los cuales 787 son no vulnerables;
- partición 69,7 / 15,0 / 15,3 % por grupos, sin grupos ni pares repartidos entre particiones;
- justificación del muestreo, con los descartes por motivo.

### 3.2 Explore

Esta fase debe describir el tamaño del dataset, la proporción vulnerable/no vulnerable,
la distribución por categoría y lenguaje, la longitud de los fragmentos, duplicados,
faltantes y patrones relevantes.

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
está en `docs/informe/ajuste_modelo.md`, `docs/informe/evaluacion_modelos.md` y
`notebooks/04b_model_v1.ipynb`.

**Explicabilidad.** Cada hallazgo de la CLI trae, además de la línea señalada por oclusión, los tokens
que más pesaron, calculados con SHAP lineal (exacto para la regresión logística). Con `--explain lime`
se calculan con LIME. El análisis global está en `notebooks/05_explicabilidad.ipynb`.

### 3.5 Assess

La evaluación debe ejecutarse sobre una partición de prueba independiente e informar
precision, recall, F1, F1 macro, resultados por categoría, matrices de confusión y
análisis de falsos positivos y negativos.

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
  - en el código propio de vulnminer, 17 de 289 fragmentos salen marcados (5,9 %).

Falta probar la CLI sobre un proyecto de microservicios externo.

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

Esta sección debe consolidar los resultados de las fases Explore, Model y Assess.
No se deben reportar métricas sin indicar dataset, partición, algoritmo, umbral y
fecha de ejecución.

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

**Modelo final (train + val) en test.** F1 macro 0,484, F1 «no vulnerable» 0,744, F1 «vulnerable»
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
- En `samples/demo_microservices` el `0.2.0` daba 4 hallazgos: 3 A02/API8 falsos y el A05 real. El
  `0.3.0` da 2: el A05 real (confianza 0,73) y un A05 dudoso (0,39).
- En el código propio de vulnminer (274 fragmentos, sin vulnerabilidades y no usado al entrenar), los
  hallazgos bajan de 44 (16 %) a 16 (5,8 %). Trece de esos 16 tienen confianza menor que 0,5.

**Explicabilidad (notebook 05).**
- La línea que señala la oclusión contiene alguna de las tres palabras principales de SHAP en el 95 %
  de los fragmentos de test, y de LIME en el 97 %.
- SHAP muestra memorización. En 7 de 9 categorías, la mayoría de los 10 tokens con más peso vienen de 1
  o 2 proyectos:
  - `hgfedcba` es el token n.º 1 de A07 y API2;
  - A02 y API8 aprenden el Dockerfile de ejemplo de KICS;
  - API7 aprende las pruebas de CodeQL.
- Esto explica el bajo F1 de A07, API2 y API7.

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

## 7. Conclusiones

Completar después de integrar las métricas, los errores observados y la prueba sobre
un proyecto externo. La conclusión debe distinguir claramente lo demostrado por los
experimentos de las capacidades previstas.
