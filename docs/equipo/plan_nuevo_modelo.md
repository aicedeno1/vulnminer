# Plan del modelo nuevo (vulnminer v2) · 4 días, alcance completo

Rehacer el modelo de minería de datos del Laboratorio 1 **en este mismo repositorio** (`aicedeno1/vulnminer`, sobre la
rama `modelo-v2`), entre **Andrés, Stefany y Zaith**,
corrigiendo los fallos del `0.3.0`. Es la primera parte del Proyecto Integrador Parcial II: el integrador se construye
sobre este modelo.

- **Modelo listo: viernes 4-dic-2026.** Hoy es martes 1-dic. Del 5 al 15-dic quedan 11 días para el pipeline.
- **Dimensionado para unas 34 h por persona** (≈ 100 h de equipo): martes ~4, miércoles ~10, jueves ~10, viernes ~9.
  Es trabajo casi a tiempo completo los dos días centrales. Es una suposición mía: si hay menos horas, el orden de
  recortes está en la sección 10, y **nunca recorta tus tres puntos** (credenciales, datos de API e hiperparámetros).

El historial del repo respalda el ritmo: el v0 y la CLI quedaron el 23-nov, y el v1, el modelo `0.3.0` y la explicabilidad
el 27-nov. La estimación de 19 h que di antes era demasiado conservadora y recortaba de más; este plan la reemplaza.

## 0. Tus puntos y las tareas que los cubren

| Punto | Tareas |
|---|---|
| **Contraseñas escritas en el código, todas iguales, y el modelo las memoriza** | Auditoría que quita los 11 `hgfedcba` (H1) · 8 pares de credenciales variadas con su versión segura (CA) · `normalizar_codigo_v2`: vaciar el contenido de los literales y quitar docstrings (MD1) · vocabulario por grupos (MD3) · comprobación con SHAP (G4s, AS3) |
| **El dataset no tiene ejemplos de API, solo de OWASP web: reutilizar y añadir, cuantos más datos, mejor** | 75 pares escritos a mano para API1, API2, API3, API4, API5, API7 y API8 (CA) · 6 aplicaciones de API reales (AP) · candidatas de API en CVEfixes y CrossVul (RE) · CrossVul completo, CVEfixes por frameworks de API y más código común, incluido TypeScript (VOL) · el v1 entero se reutiliza (H1) · matriz API ↔ web y característica `contexto_api` (VAL, MD2) |
| **Ajustar hiperparámetros** | Grilla de TF-IDF y de los cuatro algoritmos con validación cruzada agrupada y leave-one-source-out (ML1, ML2), umbrales (ML3) y selección con criterio escrito antes de ver el resultado (ML4). Va **después** de limpiar los datos, no antes |
| **Hacerlo todo de nuevo, entre los tres** | Las cinco fases SEMMA completas (sección 8), con una familia de categorías y un componente por persona. Los tres escriben casos, etiquetan a ciegas, entrenan y presentan lo que no construyeron (sección 5) |

## 1. La regla que organiza todo

En el Laboratorio 1 casi todo lo hizo una persona y otra lo defendió. Aquí es al revés:

> **Cada pieza la construye una persona y la entiende, hasta poder defenderla, las tres.**

## 2. Qué falló (medido en el repo)

| Problema | Evidencia |
|---|---|
| **Credenciales repetidas: el modelo las memoriza** | 11 fragmentos contienen `hgfedcba`: **todos de CodeQL, todos en train, todos A07 + API2**. En 7 de las 9 categorías, la mayoría de los 10 tokens de más peso salen de 1 o 2 proyectos (notebook 05). A02/API8 aprenden el Dockerfile de ejemplo de KICS y API7 las pruebas de CodeQL |
| **No hay ejemplos propios de API** | Solo 4 de 10 categorías API tienen etiquetas. **API2 coincide con A07 en 77 de 77 fragmentos, API7 con A01 en 50 de 50, API8 con A02 en 52 de 61.** API4 son 40 de 68 casos del equipo. VAmPI, que es una API, aporta 4 filas. API1, API3, API5, API6, API9 y API10 no tienen ninguno |
| **Pocos datos y casi sin TypeScript** | 1 919 fragmentos; A02 tiene 70, A07 84, API7 50. Solo 15 son de TypeScript y el proyecto de ejemplo del enunciado trae NestJS, Spring Boot y FastAPI (§8.1) |
| **Concentración por fuente** | API7: 86 % de CodeQL. API8: 66 % de KICS. API4: 59 % de casos controlados |
| **Los fallos en código real son de formas indirectas** | En crAPI, DVNA y NodeGoat, de 11 vulnerabilidades conocidas el `0.3.0` detectó 3, marcó 2 con la categoría equivocada y no marcó 6: no vio la SQL concatenada de Django, el SSRF de crAPI, `eval(req.body…)`, `$where` ni la redirección abierta |
| **Los hiperparámetros no eran la causa** | En la validación cruzada, las diferencias entre algoritmos estaban dentro del desvío entre pliegues (guía, sección 7) |

## 3. Alcance y metas

**Categorías evaluadas (objetivo): 12.** A01, A02, A04, A05, A07 (Top 10:2025) y API1, API2, API3, API4, API5, API7, API8
(API 2023). Pasan de 9 a 12 con API1, API3 y API5. Las demás se declaran *no evaluadas* y el catálogo de las 20 se conserva.
**Lenguajes:** Python, JavaScript y **TypeScript** (NestJS incluido), más Dockerfile y docker-compose.

Se confirman en el kickoff. Al final, el informe dice cuáles se cumplieron y cuáles no.

| | Meta | Cómo se mide | v1 |
|---|---|---|---|
| **G1** | En **train**, ninguna fuente supera el **40 %** de una categoría evaluada | `validar_dataset_v2.py` | API7 86 %, API8 66 %, API4 59 % |
| **G2** | Una categoría es *evaluada* con **≥ 50 fragmentos vulnerables** (≥ 40 en API1, API3 y API5, que parten de cero), **≥ 10 grupos** y **≥ 5 positivos en val y en test**. Si no llega, se declara *no evaluada* (como pasó con API3 en el `0.3.0`) | Resumen del dataset | API7: 50 y 19 grupos |
| **G3** | **≥ 60 %** de los fragmentos de cada categoría API son de contexto API (endpoints, controladores). Se publica la matriz API ↔ web, v1 contra v2 | `contexto_api` y notebook de Explore | No se medía |
| **G4** | De los 10 tokens de más peso de cada categoría, **≥ 7 aparecen en ≥ 3 grupos distintos**. En A04, A07 y API2, ningún literal de credencial entre ellos | `comprobar_memorizacion.py` (SHAP) | No se cumplía en 7 de 9 categorías |
| **G5** | Selección con validación cruzada agrupada **y leave-one-source-out**. El test se abre **una sola vez** | Registro de las corridas | Solo validación agrupada |
| **G6** | Pruebas externas (crAPI, NodeGoat + DVNA, PyGoat, fuera del entrenamiento): **≥ 20 vulnerabilidades revisadas a mano, ≥ 6 de API**, contra el `0.3.0` | Lista versionada y tabla comparativa | 11 revisadas: 3 detectadas |
| **G7** | Etiquetado ciego cruzado de 30 fragmentos por familia: κ de Cohen **≥ 0,6** por categoría | Script de κ | No se medía |
| **G8** | **≥ 3 000 fragmentos** (objetivo 4 000), **≥ 40 % no vulnerables** y **≥ 100 de TypeScript** | `validar_dataset_v2.py` | 1 919 y 15 |

El enunciado del Lab 1 exige evidencia en **≥ 5 categorías de Top 10:2025 y ≥ 4 de API**, un mínimo de 500 registros con
100 no vulnerables, y recomienda la partición 70/15/15 por proyecto de origen.

## 4. Reparto

### Familias (cada una hace SEMMA completo para sus categorías)

| Familia | Categorías | Persona | Los 25 pares de cada uno (a mano) |
|---|---|---|---|
| **A** Autenticación, credenciales y propiedades | A04, A07, API2, API3 | **Andrés** | 8 de credenciales escritas en el código, cada una con un literal y formato distintos y su versión segura (variable de entorno o gestor de secretos); 7 de API2 (JWT sin `exp`, sin verificar firma ni algoritmo, token en la URL); 10 de API3 (asignación masiva y exposición excesiva de datos) |
| **B** Autorización | A01, API1, API5 | **Zaith** | 10 de API1 (acceso a un objeto por `id` sin comprobar al dueño); 9 de API5 (función de administración sin comprobar el rol); 6 de A01 en formas indirectas (descarga con ruta del cliente, redirección abierta) |
| **C** Inyección, SSRF, configuración y límites | A05, A02, API4, API7, API8 | **Stefany** | 6 de API7 (SSRF con `requests`, `httpx`, `axios`, `fetch`, webhooks); 6 de API8 y A02 (CORS abierto, modo debug, errores con traza); 5 de API4 en estilos distintos a las plantillas del v1; 8 de A05 en formas indirectas (`raw()` y `cursor.execute` con f-string en vistas de Django, `$where`, `eval(req.body)`) |

**Regla de los casos:** escritos **a mano**; ≥ 3 frameworks y 3 lenguajes (Flask, FastAPI, Django; Express, Fastify;
NestJS en TypeScript); cada uno con su `autor`; ningún literal de credencial repetido en dos casos.

**Aplicaciones de API reales (AP), 2 por persona.** Antes de copiar nada se verifica que existan y se lee su licencia: si
falla, se anota y se pasa a la siguiente. Ninguna es de las reservadas para prueba externa.

| Persona | Aplicaciones | Estado |
|---|---|---|
| Andrés | VAmPI (MIT, ya revisada en el Lab 1; solo entraron 4 filas), Tiredful-API (Django REST) | VAmPI ✔; Tiredful-API por verificar |
| Zaith | Damn Vulnerable RESTaurant (FastAPI), dvws-node | Por verificar |
| Stefany | Damn Vulnerable GraphQL Application, OWASP Juice Shop (TypeScript; ⚠ MIT según OWASP) | Por verificar |

### Componentes

| Componente | Qué incluye | Dueño | Respaldo | Revisor |
|---|---|---|---|---|
| **H1** Datos | Constructor del v2, partición, topes, volumen | Stefany | Andrés (armó el v1) | Zaith |
| **H2** Representación y modelos | `normalizar_codigo_v2`, características, búsqueda, selección, serialización | Andrés | Zaith (hizo el `0.3.0`) | Stefany |
| **H3** Evaluación y CLI | Test, memorización, externos, CLI, tabla de metas | Zaith | Stefany (hizo la CLI) | Andrés |

El **dueño** construye, el **respaldo** (quien más sabe) co-construye y debe poder reemplazarlo, y el **revisor** aprueba
ejecutando. Cada persona queda con una familia, un componente como dueño y otro como respaldo.

## 5. Reglas del equipo

1. **Nadie aprueba su propio PR**; la revisión dura 15 minutos como máximo: el revisor corre la prueba y escribe *qué
   entendí*. PR de familia: ciclo **Andrés → Zaith → Stefany → Andrés**. PR de componente: el revisor de la tabla.
2. **Etiquetado ciego cruzado:** de cada familia se sortean 30 fragmentos sin fuente ni etiqueta y los otros dos los
   etiquetan por separado con los criterios escritos. Es la forma de que los tres aprendan las categorías de los demás.
3. **Presenta quien no lo construyó**, en cada checkpoint (20 min): el respaldo explica el trabajo del dueño y este solo
   corrige. Lo que no se sepa va al tablero como `brecha`.
4. **Los tres corren el entrenamiento** en su máquina el jueves, cada uno con su algoritmo, y lo explica.
5. **El test se abre una sola vez** (G5) y nadie lo mide antes.
6. **Trazabilidad:** cada fila nueva lleva fuente, URL, commit, licencia, autor y grupo. Semilla 0 y **las mismas versiones
   en las tres máquinas** (scikit-learn 1.8.0, numpy 2.3.3 y pandas 2.3.3, las del `0.3.0`): con otra versión de
   scikit-learn las corridas no coinciden.
7. **Aviso escrito** al terminar cada bloque (hice / haré / me bloquea). Nada de secretos en commits ni chats.

## 6. Decisiones del kickoff

| | Decisión | Recomendación | Por qué |
|---|---|---|---|
| **D1** | ¿Repo nuevo o este? | **Este mismo repo, en la rama `modelo-v2`**: no se crea ni se clona nada. Antes de empezar, etiquetar `lab1-0.3.0` en `main` para que el estado entregado quede recuperable. **No ejecutar `scripts/entrenar_modelo.py`** (pisa el modelo con el `0.1.0`) | No hay que reescribir la CLI, el dataset ni los scripts, y el `0.3.0` queda intacto por D4. Un repo vacío obligaría a rehacerlo todo. Los CSV crudos **no están en esta máquina** (K4) |
| **D2** | Partición | El **test del v1 se conserva dentro del test del v2**, con los grupos que lo componen. El resto (train y val del v1 más todo lo nuevo) se reparte por grupo hasta quedar 70/15/15. Se unen casi-duplicados como en el v1 | El `0.3.0` y el v2 se comparan sobre el mismo test del v1. Los 11 `hgfedcba` están en train: no lo afectan |
| **D3** | Credenciales | Se **vacía el contenido** del literal asignado a una variable con nombre de credencial (`password = ""`), **sin marcador**, y se quitan los docstrings de Python. Más ejemplos de proyectos distintos, con contraparte segura | Lección del v1: un marcador fijo (`id_oculto`) acabó siendo el token más pesado. La estructura (nombre de credencial = cadena) sí es señal real; el valor no |
| **D4** | Versionado | Crear `normalizar_codigo_v2`; **no editar** `normalizar_codigo`. Guardar el modelo como `models/vulnminer_v2.joblib` | La función va dentro del artefacto por referencia: editarla altera el `0.3.0`. Y `evaluar_modelos.py` sobrescribe `vulnminer_baseline.joblib` si no se cambia la ruta |
| **D5** | Casos controlados | **A mano**, con `autor`. **Escribir hoy a la docente** si valen casos escritos con ayuda de un LLM | El enunciado dice «NO SE ACEPTAN LLM» y en el Lab 1 quedó sin confirmar |
| **D6** | ¿Sobre qué repo se hace el integrador? | **Sobre este mismo repo**, después de mezclar `modelo-v2` en `main`, con el modelo que gane la comparación (v2 o `0.3.0`; los dos funcionan por D4) | Un solo repo y una sola CLI. Se confirma el viernes con los resultados |
| **D7** | Etiquetas de API | Una categoría API se asigna **solo si el fragmento es de contexto API** y cumple los criterios escritos (CR); no se deriva automáticamente de la categoría web | Es la causa del problema: API2, API7 y API8 eran copias de sus gemelas web |

## 7. Calendario y quién hace qué

**Checkpoints:** **CP0** miércoles 23:00, corte de datos nuevos · **CP1** jueves 14:00, dataset congelado · **CP2** jueves
21:00, modelo elegido y test abierto una sola vez · **CP3** viernes 12:00, externos y CLI · **entrega** el viernes, con el PR `modelo-v2` → `main` aprobado por otra persona.

| Día | Andrés | Stefany | Zaith |
|---|---|---|---|
| **Mar 1-dic** ~4 h | K1, K2, K3 · CA (1,5) · MD1 (0,5) | K1, K3, **K4** · CA (1,5) · H1 (0,5) | K1, K3 · CA (1,5) · G4s (1) |
| **Mié 2-dic** ~10 h | CA (2,75) · CR · AP (VAmPI, Tiredful) · VOL código común (1) · VAL (1,25) · MD1 (1) · ML1 (1) | CA (2,75) · CR · AP (DVGA, Juice Shop) · **H1 (3)** · VOL (1) | CA (2,75) · CR · AP (RESTaurant, dvws-node) · G4s (1,5) · MD3 (2) · MD1 pareja (0,75) |
| **Jue 3-dic** ~10–11 h | RE (1) · MD2 (1,5) · MD4 (1,5) · ML1 (1,5) · H2a (1) · ML2 regresión logística (1) · ML3 (1) · EX · ET · CP1 · **CP2** | **VOL (3)** · RE (1) · EXT0 (1) · EX (1,75) · ET · ML2 Random Forest (1,5) · CP1 · **CP2** | RE (1,5) · H2a (1) · ML2 LinearSVC y SVM (1,5) · ML4 (1) · EX · ET · CP1 · **CP2** · **AS1 (2)** |
| **Vie 4-dic** ~9 h | ML5 (1) · EXT DVNA y NodeGoat (2,5) · AS3 (1,5) · IN (1,5) · CLONE (1) · SIM | EXT crAPI (2,5) · AS3 (1,5) · CL1 (0,5) · CL2 (1,5) · IN (2,5) · SIM | EXT PyGoat (2,5) · AS3 (1,5) · AS4 (1,5) · CL1 (2) · IN (1,5) · SIM |
| **Total** | **33,75 h** | **33,75 h** | **33,75 h** |

Las horas entre paréntesis son las de cada tarea; las que no la llevan están en la sección 8. CP1 (0,5 h) y CP2 (0,75 h)
cuentan para los tres. El peso de cada uno cae en
una fase distinta (Stefany en datos el martes y el miércoles, Andrés en modificación y modelo el jueves, Zaith en
evaluación el viernes), así que mientras uno es el cuello de botella los otros avanzan con su familia.

**Truco de paralelismo:** Andrés construye `normalizar_codigo_v2`, el vocabulario por grupos y la búsqueda sobre el
`dataset_v1.csv` mientras llegan los datos nuevos, y Zaith prepara el análisis de memorización sobre el `0.3.0`. Cuando el
v2 se congela, solo hay que ejecutarlos.

## 8. Catálogo de tareas

«Hecho cuando» es lo que repite el revisor. Horas por persona entre corchetes.

### Arranque

| ID | Tarea | Hecho cuando |
|---|---|---|
| K1 | **Kickoff** [0,75]: confirmar D1–D7, metas y reparto; escribir a la docente por D5 | Decisiones anotadas aquí |
| K2 | **Preparar el repo** (Andrés) [0,5]: partir de `origin/main` actualizado; etiquetar `lab1-0.3.0`; crear la rama `modelo-v2` (los PR de las ramas `feature/*` van a ella y el viernes se mezcla en `main` por PR); versiones fijas en `requirements.txt` (regla 6 de la sección 5); `main` protegido (PR y una aprobación); comprobar que Stefany y Zaith pueden abrir PR | Los tres abren un PR de prueba a `modelo-v2` |
| K3 | **Línea base sin reentrenar** [0,75]: `python -m unittest discover -s tests`, `vulnminer scan samples/demo_microservices`, `docs/modelo/evaluacion_modelos.md` y notebook 05; tres observaciones propias. **No correr `scripts/evaluar_modelos.py`:** sobrescribe el artefacto | Las tres notas están |
| K4 | **Datos crudos** (Stefany) [0,75]: averiguar hoy quién tiene `data/python`, `data/javascript` y `data/dataset_files` y copiarlos; si nadie, **lanzar hoy** la descarga de CrossVul desde Hugging Face (`hitoshura25/crossvul`) | Los crudos están en una máquina o la descarga corre |

### Sample

| ID | Tarea | Hecho cuando |
|---|---|---|
| CA | **Casos controlados** [4,25]: 25 pares cada uno en `data/controlados/<familia>.py` (sección 4), con el formato de `api4.py` y el campo `autor` | 75 pares en `main` antes de CP0 |
| CR | **Criterios de etiquetado** [0,75]: media página por familia, cuándo aplica cada categoría y cuándo la API además de la web (D7), con un ejemplo positivo y uno negativo; y la muestra ciega de 30 fragmentos | `docs/owasp/criterios_<familia>.md` revisado por otro |
| AP | **Aplicaciones de API reales** [2,5]: verificar existencia y licencia, extraer fragmentos con `fragmentos.py`, etiquetar según los criterios, escribir la versión segura si la app no la trae | Fragmentos con fila completa y licencias en `THIRD_PARTY_NOTICES.md` |
| RE | **Re-etiquetado de candidatas** [1–1,5]: fragmentos de CVEfixes y CrossVul en contexto API con CWE de autorización (639, 285, 862, 863) o de propiedades (915): el dueño de la familia decide API1, API3 o API5 **mirando el código**, no por el CWE | Lista de candidatas con la categoría decidida |
| VOL | **Palanca de volumen** (Stefany [4], Andrés [1]): CrossVul completo (JS y TS), CVEfixes filtrado por repositorios de frameworks de API (Flask, FastAPI, Django REST, Express, NestJS, Fastify) y más código común seguro de librerías (NestJS, Fastify, FastAPI) para sostener ≥ 40 % de no vulnerables | G8 alcanzado o brecha anotada en CP1 |
| H1 | **`construir_dataset_v2.py`** (Stefany) [3,5]: parte del v1; quita lo auditado (los 11 `hgfedcba` y plantillas parecidas); suma casos, aplicaciones, candidatas y volumen; partición de D2; tope por fuente solo en train | Corre y escribe `dataset_v2.csv` con su resumen |
| VAL | **`validar_dataset_v2.py`** (Andrés) [1,25]: G1, G2, G3, G8 y cercanía entre particiones; imprime v1 y v2 lado a lado | Imprime las metas con ambos datasets |
| EXT0 | **Lista de las 11 vulnerabilidades conocidas** (Stefany) [1]: notebook 06, secciones 7c a 7e, con proyecto, archivo, línea y categoría | Archivo versionado |

### Explore

| ID | Tarea | Hecho cuando |
|---|---|---|
| EX | **Notebook de Explore del v2** [0,75; Stefany ensambla +1]: categorías, vulnerables y no vulnerables, lenguajes, desbalance, frecuencias, matriz API ↔ web. Cada uno comenta su familia | El notebook corre de punta a punta y cada gráfico está interpretado |
| ET | **Etiquetado ciego cruzado y κ** [0,75] | κ por categoría calculado y desacuerdos discutidos |

### Modify

| ID | Tarea | Hecho cuando |
|---|---|---|
| MD1 | **`normalizar_codigo_v2`** (Andrés [1,5]; Zaith en pareja [0,75]): vaciar el contenido de los literales de credencial, quitar docstrings (D3) y pruebas unitarias | Las pruebas del v1 siguen en verde y `normalizar_codigo` no cambia |
| MD2 | **`contexto_api`** (Andrés) [1,5]: marca de fragmento de endpoint (decoradores `@app.route`, `@router.get`, `@Get()`, `router.get(`, controladores). Se comprueba que aparezca también en código seguro, para no repetir el caso de `id_oculto` | Documentada en la matriz de características y medida en G3 |
| MD3 | **Vocabulario por grupos** (Zaith) [2]: un token entra al modelo solo si aparece en ≥ k grupos de train (k = 3, y se prueba 2 y 5); implementado como transformador compatible con el artefacto | Probado, y `hgfedcba` no está en el vocabulario |
| MD4 | **Desbalance y pipeline reproducible** (Andrés) [1,5]: pesos de clase, `scripts/preparar_caracteristicas.py` y pruebas | Con la semilla 0 produce las mismas matrices dos veces |

### Model

| ID | Tarea | Hecho cuando |
|---|---|---|
| ML1 | **Búsqueda** (Andrés) [2,5]: `StratifiedGroupKFold` y leave-one-source-out; métrica = F1 por categoría, F1 macro y F1 de «no vulnerable»; cada corrida deja su JSON | Una corrida de prueba se repite igual |
| H2a | **Adaptar `ajustar_modelo.py` y `evaluar_modelos.py`** (Andrés [1], Zaith [1]): leer `dataset_v2.csv`, `normalizar_codigo_v2`, categorías nuevas en el binarizador, versión `1.0.0` y salida a `models/vulnminer_v2.joblib` | Corren sin tocar `vulnminer_baseline.joblib` |
| ML2 | **Algoritmos e hiperparámetros** [1 / 1,5 / 1,5]: **Andrés** regresión logística (`C`, penalización, pesos de clase); **Zaith** LinearSVC y SVM calibrado; **Stefany** Random Forest (árboles, hojas mínimas, `max_features`). Todos con la grilla de TF-IDF y `min_df` por grupos. Cada uno corre su grilla y la explica | Tabla con media ± desvío por algoritmo |
| ML3 | **Compuerta y umbrales por categoría** (Andrés) [1]: ajustados solo en val | Umbrales en el JSON de la corrida |
| ML4 | **Selección** (Zaith) [1]: el criterio se escribe **antes** de ver el resultado (F1 macro y F1 de «no vulnerable» en validación agrupada; leave-one-source-out de desempate). Lo presenta quien no corrió el algoritmo | Criterio y decisión en el informe |
| ML5 | **Serialización y contrato** (Andrés) [1]: el artefacto conserva las claves de `predictor.py`; `tests/test_modelos.py` lo valida | Pruebas en verde |

### Assess

| ID | Tarea | Hecho cuando |
|---|---|---|
| G4s | **`comprobar_memorizacion.py`** (Zaith) [2,5]: los 10 tokens de más peso por categoría y en cuántos grupos de train aparece cada uno | Reproduce `hgfedcba` sobre el `0.3.0` |
| AS1 | **Evaluación en test** (Zaith) [2]: precisión, sensibilidad, F1, F1 macro, métricas por categoría y matrices de confusión; `0.3.0` contra v2 sobre el test del v1 y sobre el test completo | Tablas y gráficos generados por script, test abierto una sola vez |
| EXT | **Pruebas externas** [2,5]: escanear con los dos modelos y revisar a mano las conocidas de su proyecto y **≥ 3 nuevas**, ≥ 1 de API. Andrés: DVNA y NodeGoat; Stefany: crAPI; Zaith: PyGoat | Tabla v2 contra `0.3.0`; el total llega a ≥ 20 |
| AS3 | **Errores por familia** [1,5]: falsos positivos y negativos con ejemplos reales y comprobación de G4 | Un apartado por familia |
| AS4 | **Tabla de metas G1–G8** (Zaith) [1,5]: cumplida, no cumplida y por qué | Tabla honesta en el informe |

### CLI, informe y cierre

| ID | Tarea | Hecho cuando |
|---|---|---|
| CL1 | **Integrar v2 en la CLI** (Zaith [2], Stefany [0,5]): `--model` por defecto al que gane, versión esperada en `tests/test_cli.py`, excluir `.min.js` y código de terceros (16 de los 72 hallazgos de NodeGoat + DVNA eran librerías minificadas) | `python -m unittest discover -s tests -v` pasa |
| CL2 | **Categorías nuevas en `hallazgos.py`** (Stefany) [1,5]: severidad, recomendación y descripción de API1, API3 y API5 (el texto de API3 se retiró en el `0.3.0`) y pruebas | El demo reporta las categorías nuevas con todos sus campos |
| IN | **Informe** [1,5; Stefany ensambla, 2,5 en total]: cifras del v2 salidas de los scripts | Informe completo |
| CLONE | **Clon limpio** (Andrés) [1]: desde cero, instalar, pruebas, escanear el demo y un proyecto que nadie conozca | Todo corre sin ayuda |
| SIM | **Mini simulacro** [0,75]: 15 min por persona con el banco de la sección 9, sobre componentes ajenos | Tres hechos; fallos al tablero |

### Si sobra tiempo

| ID | Tarea | Quién |
|---|---|---|
| P2a | **OpenAPI como entrada:** casos de KICS (Apache-2.0, ya revisado), fragmentador de YAML y quitar `openapi` de `LENGUAJES_SIN_MODELO`. Cubre API2, API3 y API4 a nivel de especificación | Quien termine antes (propuesta: Andrés) |
| P2b | **Java:** datos de `vul4j` y filas Java de los CSV crudos, si están entre los de K4, y código común de librerías Spring. Falta comprobar que el fragmentador de JavaScript sirve para Java | Quien termine antes (propuesta: Zaith) |
| P3 | **Adelantar el integrador:** `--changed-files`, códigos de salida 0/1/2 y `commit` en el reporte (M1, M2 y M4 de `plan_de_trabajo.md`) | Andrés, el viernes por la tarde |

P2a y P2b arrancan solo si en CP1 (jueves 14:00) hay holgura. Si no, siguen como en el v1: «descubiertos pero no
clasificados».

## 9. Defensa: todos responden todo

Rúbrica del Lab 1 (20 puntos): Sample 2, Explore 2, Modify 2, **Model 4**, **Assess 3**, **CLI 5**, documentación y
demostración 2. El docente da un proyecto desconocido y pide la demostración: **cada uno debe poder correr la CLI** sobre
código que no conoce.

**Debe poder hacer sin ayuda:**

- [ ] Explicar SEMMA con el producto real de cada fase en el repo.
- [ ] Decir de dónde sale cada fuente, su licencia y por qué un fragmento concreto es vulnerable.
- [ ] Reconstruir: dataset → características → entrenamiento → evaluación, con los comandos.
- [ ] Explicar el fallo de `hgfedcba`, cómo se corrigió y mostrar la prueba (SHAP).
- [ ] Explicar por qué los casos de API no son una copia de los de OWASP web, y mostrar uno de API1, API3 o API5.
- [ ] Explicar la comparación de algoritmos, los hiperparámetros y por qué se eligió el modelo.
- [ ] Explicar precisión, sensibilidad, F1, F1 macro, multietiqueta y matriz de confusión.
- [ ] Explicar test, validación y pruebas externas, y por qué el test se abrió una sola vez.
- [ ] Correr la CLI sobre un proyecto desconocido y explicar un hallazgo completo.
- [ ] Decir qué metas no se cumplieron y qué limitaciones quedan.

**Banco de preguntas** (de componentes ajenos):

1. ¿Qué corrigió el sobreajuste y con qué evidencia?
2. ¿Por qué se vacía el literal de una contraseña y no se reemplaza por un marcador?
3. ¿Qué es el vocabulario por grupos y qué costo tiene?
4. ¿Qué es leave-one-source-out y qué detecta que la validación cruzada por grupos no?
5. ¿Cómo sabes que una categoría API no es solo su gemela web con otro nombre?
6. ¿Por qué se conservó el test del v1 dentro del test del v2?
7. ¿Qué mide κ de Cohen y qué hiciste con los desacuerdos?
8. ¿Por qué el F1 macro y no la exactitud?
9. ¿Por qué se ajustaron los hiperparámetros después de limpiar los datos?
10. ¿Qué habría pasado si se hubiera ajustado un umbral en test?
11. ¿Cómo evitaste que los casos del equipo se vuelvan plantillas memorizadas?
12. ¿Qué mejoró y qué empeoró frente al `0.3.0` en test y en los tres proyectos externos?
13. ¿Qué parte de la clasificación es del modelo y cuál de las reglas estáticas? ¿Por qué eso cumple el enunciado?
14. ¿Qué categoría declaraste *no evaluada* y qué habría hecho falta?

## 10. Riesgos reales y recortes

| Riesgo | Qué hacemos |
|---|---|
| **Los CSV crudos no aparecen** (K4) | Es el cuello de botella de VOL. Si el martes por la noche no están, la descarga de CrossVul corre toda la noche; sin ellos, el v2 parte del v1 y el volumen sale de aplicaciones y casos |
| Una aplicación no existe o su licencia no sirve | Se verifica antes de copiar; se anota y se pasa a la siguiente de la lista |
| La grilla con leave-one-source-out tarda demasiado | Se corre desde el miércoles por la noche sobre una versión parcial del v2 y el jueves solo se repite la ganadora |
| Las tres máquinas dan resultados distintos | Versiones iguales (regla 6); si difieren, manda la de Andrés (H2) y se anota |
| API1, API3 o API5 no llegan a G2 | Se declaran *no evaluadas* en CP1 con la cifra real, como el `0.3.0` hizo con API3 |
| El v2 rinde menos que el `0.3.0` en test | Es posible y es honesto: el test v2 es más duro. Se reporta, se compara en el test del v1 y en los externos, y D6 decide cuál usa el integrador |
| Alguien se atrasa | El respaldo del componente entra; los avisos lo detectan en horas |

**Si faltan horas, se recorta en este orden:** (1) P2 y P3; (2) los externos de ≥ 20 a ≥ 14; (3) leave-one-source-out
como diagnóstico y no como criterio de selección; (4) las aplicaciones reales, de 2 a 1 por persona; (5) los pares, de 25
a 20. **No se recorta:** las credenciales (CA, MD1, MD3, G4), los datos de API (CA, AP, RE), las grillas de
hiperparámetros, el test abierto una sola vez ni la comparación con el `0.3.0`.

## 11. Después del viernes

El integrador se construye sobre este repo (D6). Su calendario en `plan_de_trabajo.md` suponía empezar el 1-dic y debe
moverse al **5–15 dic**; P3 le adelanta parte de la CLI.
