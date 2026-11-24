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

### 3.2 Explore

Esta fase debe describir el tamaño del dataset, la proporción vulnerable/no vulnerable,
la distribución por categoría y lenguaje, la longitud de los fragmentos, duplicados,
faltantes y patrones relevantes.

**Pendiente de anexar:** notebook, tablas descriptivas, visualizaciones y conclusiones
de representatividad elaboradas por Andrés.

### 3.3 Modify

La limpieza de comentarios y la fragmentación se centralizan en
`src/vulnminer/fragmentos.py`, de modo que el dataset y la CLI procesan el código con
la misma regla. El baseline usa TF-IDF sobre el código sin comentarios y conserva las
etiquetas OWASP como multilabel. Las transformaciones deben ejecutarse mediante los
scripts versionados y no manualmente.

### 3.4 Model

El modelo que usa la CLI combina `TfidfVectorizer` con `OneVsRestClassifier` y un SVM
lineal (`LinearSVC`) balanceado, versión `0.2.0-evaluado`. Se serializa en
`models/vulnminer_baseline.joblib` y la CLI lo carga sin reentrenar. Se entrenó con
522 registros (entrenamiento + validación; la partición de prueba no participa) y las nueve
categorías evaluadas: A01, A02, A04, A05, A07, API2, API3, API7 y API8. Lo seleccionó
`scripts/evaluar_modelos.py` por mayor F1 macro en validación frente a la regresión logística, que fue
el punto de partida (baseline `0.1.0`, entrenado con los 619 registros).
Los algoritmos, sus hiperparámetros y la comparación están en `docs/model_algoritmos.md` y en
`notebooks/04_model.ipynb`. **Limitaciones ya conocidas:** API3 tiene un solo ejemplo en todo el
dataset (no se puede entrenar ni evaluar), el código no vulnerable casi no se reconoce y A07/API2 no
generalizan a archivos nuevos.

**Pendiente de anexar:** comparación con otros algoritmos, ajuste de hiperparámetros,
selección experimental y métricas de Zaith.

### 3.5 Assess

La evaluación debe ejecutarse sobre una partición de prueba independiente e informar
precision, recall, F1, F1 macro, resultados por categoría, matrices de confusión y
análisis de falsos positivos y negativos.

**Pendiente de anexar:** notebook de Assess, tablas, gráficos, análisis de errores y
prueba funcional sobre un proyecto no utilizado en el entrenamiento.

## 4. Arquitectura de la solución

1. La CLI recibe la raíz del proyecto y los estándares solicitados.
2. El descubridor identifica archivos Python, JavaScript/TypeScript y configuraciones.
3. El fragmentador divide cada archivo usando la misma lógica del dataset.
4. El predictor aplica el pipeline serializado y obtiene etiquetas multilabel.
5. El enriquecedor calcula CWE candidatos, severidad estimada y recomendación.
6. Los renderizadores producen JSON y HTML.

## 5. Experimentos y resultados

Esta sección debe consolidar los resultados de las fases Explore, Model y Assess.
No se deben reportar métricas sin indicar dataset, partición, algoritmo, umbral y
fecha de ejecución.

## 6. Limitaciones

- El baseline depende de la representatividad y calidad del dataset disponible.
- La severidad es una priorización por categoría, no una puntuación CVSS.
- Las etiquetas y CWE son candidatos; requieren revisión humana.
- Las categorías no incluidas en el dataset se consideran no evaluadas.
- El análisis es estático y no reemplaza pruebas dinámicas ni revisión del despliegue.

## 7. Conclusiones

Completar después de integrar las métricas, los errores observados y la prueba sobre
un proyecto externo. La conclusión debe distinguir claramente lo demostrado por los
experimentos de las capacidades previstas.
