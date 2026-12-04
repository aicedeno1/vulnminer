# Plan del modelo nuevo (vulnminer v2) · lo hace Andrés solo

Corregir el modelo de minería de datos del Laboratorio 1, **en este mismo repositorio** (`aicedeno1/vulnminer`, rama
`modelo-v2`), **a cargo de Andrés** y sin depender de Stefany ni de Zaith. Es un trabajo aparte del Proyecto Integrador
Parcial II, que solo necesita un modelo que funcione, no que lo rehaga todo el equipo.

> Esta versión **reemplaza a la de tres personas**, que sigue en el historial de git (commit `f03abbe`). Se quitó lo que
> existía para repartir el trabajo (familias de categorías, componentes con dueño y respaldo, etiquetado ciego entre
> personas, κ de Cohen, demos y simulacros por checkpoint) y se conservó el diagnóstico, las decisiones técnicas y las
> metas que no dependen de nadie más.

- **Modelo listo: viernes 4-dic-2026 (como máximo).** Hoy es martes 1-dic.
- **El integrador no espera al v2.** Arranca con el modelo `0.3.0`, que ya funciona, y cambia de modelo con una línea
  (`--model`) cuando el v2 gane la comparación. Así un atraso del modelo no frena el pipeline.
- **Volumen real:** el trabajo completo de tres personas eran ≈ 101 h. Solo desaparece la coordinación (≈ 18 h): lo demás
  sigue ahí. Por eso el plan tiene un **núcleo de ≈ 37 h** que cubre tus tres puntos (credenciales, datos de API e
  hiperparámetros) y una lista ordenada de **ampliaciones** con sus horas (sección 7).

## 0. Qué se pide a los compañeros (lo mínimo)

| Quién | Qué | Tiempo |
|---|---|---|
| **Zaith** | Pasarte los CSV crudos del v1 (`data/python`, `data/javascript`, `data/dataset_files`), si los tiene: él armó el v1 | 5 min |
| **Zaith** | Revisar el PR final `modelo-v2` → `main`: una persona que no sea el autor | 30 min |
| **Stefany y Zaith** | Asistir al traspaso del viernes (sección 8): el integrador les pregunta por el modelo, y la defensa es individual | 45 min |

Nada más. No hay familias, ni revisión por tarea, ni sesiones de pareja.

## 1. Qué falló (medido en el repo)

| Problema | Evidencia |
|---|---|
| **Credenciales repetidas: el modelo las memoriza** | 11 fragmentos contienen `hgfedcba`: **todos de CodeQL, todos en train, todos A07 + API2**. En 7 de las 9 categorías, la mayoría de los 10 tokens de más peso salen de 1 o 2 proyectos (notebook 05). A02/API8 aprenden el Dockerfile de ejemplo de KICS y API7 las pruebas de CodeQL |
| **No hay ejemplos propios de API** | Solo 4 de 10 categorías API tienen etiquetas. **API2 coincide con A07 en 77 de 77 fragmentos, API7 con A01 en 50 de 50, API8 con A02 en 52 de 61.** API4 son 40 de 68 casos del equipo. VAmPI, que es una API, aporta 4 filas. API1, API3, API5, API6, API9 y API10 no tienen ninguno |
| **Pocos datos y casi sin TypeScript** | 1 919 fragmentos; A02 tiene 70, A07 84, API7 50. Solo 15 son de TypeScript |
| **Concentración por fuente** | API7: 86 % de CodeQL. API8: 66 % de KICS. API4: 59 % de casos controlados |
| **Los fallos en código real son de formas indirectas** | En crAPI, DVNA y NodeGoat, de 11 vulnerabilidades conocidas el `0.3.0` detectó 3, marcó 2 con la categoría equivocada y no marcó 6 |
| **Los hiperparámetros no eran la causa** | En la validación cruzada, las diferencias entre algoritmos estaban dentro del desvío entre pliegues (guía, sección 7) |

## 2. Alcance: núcleo y ampliaciones

**Núcleo (≈ 37 h, hasta el viernes):**

| Tu punto | Qué entra en el núcleo |
|---|---|
| **Contraseñas repetidas y sobreajuste** | Quitar los 11 `hgfedcba`; 8 pares de credenciales variadas con su versión segura; `normalizar_codigo_v2` (vaciar el contenido de los literales y quitar docstrings); comprobación con SHAP |
| **Dataset sin ejemplos de API** | 24 pares escritos a mano para API2, API4, API7 y API8; 2 aplicaciones de API reales (VAmPI y Damn Vulnerable RESTaurant); el v1 completo se reutiliza; matriz API ↔ web; tope por fuente |
| **Hiperparámetros** | Grilla de TF-IDF y de los cuatro algoritmos con validación cruzada agrupada, leave-one-source-out como diagnóstico, umbrales y selección con criterio escrito antes de ver el resultado |

**Qué logra el núcleo, y qué no:**

- **Logra:** que las credenciales dejen de memorizarse (se mide); unos 50 fragmentos nuevos de contexto API en las
  categorías que ya se evalúan; un modelo re-ajustado sobre datos más limpios, comparado con el `0.3.0` **en el mismo test**
  y en los tres proyectos externos.
- **No logra:** duplicar el dataset (crece unos 100 fragmentos, ≈ 5 %), ni evaluar API1, API3 y API5, que siguen sin datos.
  Eso es lo que cubren las **ampliaciones** de la sección 7, en ese orden. Si el martes aparecen los CSV crudos, la primera
  ampliación de volumen (A2) pasa al núcleo y el total sube a ≈ 41 h.

## 3. Metas

| | Meta | Cómo se mide | v1 |
|---|---|---|---|
| **G1** | En **train**, ninguna fuente supera el **50 %** de una categoría evaluada. Si no se logra, se declara | `validar_dataset_v2.py` | API7 86 %, API8 66 %, API4 59 % |
| **G2** | Una categoría es *evaluada* con **≥ 50 fragmentos vulnerables**, **≥ 10 grupos** y **≥ 5 positivos en val y en test**. Se mantienen las 9 del v1 | Resumen del dataset | API7: 50 y 19 grupos |
| **G3** | Se publica la **matriz API ↔ web**, v1 contra v2 | Notebook de Explore | No se medía |
| **G4** | En A04, A07 y API2 ningún literal de credencial está entre los 10 tokens de más peso. En las demás categorías se mide cuántos de los 10 aparecen en ≥ 3 grupos y se declara | `comprobar_memorizacion.py` (SHAP) | No se cumplía en 7 de 9 categorías |
| **G5** | Selección con validación cruzada agrupada (leave-one-source-out como diagnóstico). El test se abre **una sola vez** | Registro de las corridas | Solo validación agrupada |
| **G6** | Re-escanear crAPI, NodeGoat + DVNA y PyGoat con los dos modelos y comparar en las **11 vulnerabilidades conocidas** | Tabla comparativa | 3 de 11 detectadas |

El enunciado del Lab 1 exige evidencia en **≥ 5 categorías de Top 10:2025 y ≥ 4 de API** (ya se cumple con A01, A02, A04,
A05, A07 y API2, API4, API7, API8), un mínimo de 500 registros con 100 no vulnerables, y recomienda la partición 70/15/15
por proyecto de origen. Las demás categorías se declaran *no evaluadas*.

## 4. Decisiones

| | Decisión | Recomendación | Por qué |
|---|---|---|---|
| **D1** | ¿Repo nuevo o este? | **Este mismo repo, rama `modelo-v2`.** Etiquetar `lab1-0.3.0` en `main` antes de empezar. **No ejecutar `scripts/entrenar_modelo.py`** (pisa el modelo con el `0.1.0`) | No hay que reescribir la CLI, el dataset ni los scripts, y el `0.3.0` queda intacto por D4 |
| **D2** | Partición | El **test del v1 se conserva dentro del test del v2**, con sus grupos. El resto se reparte por grupo hasta quedar 70/15/15 | El `0.3.0` y el v2 se comparan sobre el mismo test. Los 11 `hgfedcba` están en train: no lo afectan |
| **D3** | Credenciales | Se **vacía el contenido** del literal asignado a una variable con nombre de credencial (`password = ""`), **sin marcador**, y se quitan los docstrings de Python | Lección del v1: un marcador fijo (`id_oculto`) acabó siendo el token más pesado. La estructura sí es señal real; el valor no |
| **D4** | Versionado | Crear `normalizar_codigo_v2`; **no editar** `normalizar_codigo`. Guardar el modelo como `models/vulnminer_v2.joblib` | La función va dentro del artefacto por referencia: editarla altera el `0.3.0`. Y `evaluar_modelos.py` sobrescribe `vulnminer_baseline.joblib` si no se cambia la ruta |
| **D5** | Casos controlados | **A mano**, con `autor`. **Escribir hoy a la docente** si valen casos escritos con ayuda de un LLM | El enunciado dice «NO SE ACEPTAN LLM» y en el Lab 1 quedó sin confirmar |
| **D6** | El integrador y el modelo | El integrador **arranca con el `0.3.0`** y cambia a `vulnminer_v2.joblib` solo si gana la comparación | Un atraso del modelo no frena el pipeline, y los dos funcionan por D4 |
| **D7** | Etiquetas de API | Una categoría API se asigna **solo si el fragmento es de contexto API** y cumple los criterios escritos (CR); no se deriva de la categoría web | Es la causa del problema: API2, API7 y API8 eran copias de sus gemelas web |

**Riesgo de un solo autor:** los 24 casos a mano comparten estilo y eso puede memorizarse, como pasó con los 40 de API4.
Por eso se escriben en ≥ 3 frameworks, con nombres y estructuras distintas, y G1 exige que ninguna fuente pase del 50 %.

## 5. Calendario

Corte de datos nuevos **miércoles 23:00** · **CP1** jueves 14:00, dataset congelado · **CP2** viernes 09:00, test abierto
una sola vez · **entrega** el viernes, con el PR `modelo-v2` → `main` revisado por Zaith.

| Día | Tareas (horas) | Total |
|---|---|---|
| **Mar 1-dic** | K2 (0,5) · K3 (0,75) · K4 (0,5) · CA parte 1 (1) · G4s (2) | ~5 h |
| **Mié 2-dic** | CA parte 2 (3) · CR (0,75) · AP (2,5) · H1 (3) · VAL (1) · MD1 (1,5) | ~12 h |
| **Jue 3-dic** | EX (1) · MD4 (1) · ML1 (2) · H2a (1) · ML2 (3) · ML3 (0,75) · ML4 (0,75) · ML5 (0,75) | ~10 h |
| **Vie 4-dic** | AS1 (1,5) · EXT (2) · AS3 (1,5) · AS4 (0,75) · CL1 (1,5) · IN (1,5) · CLONE (0,75) · TB (0,75) | ~10 h |
| **Total** | | **≈ 37 h** |

Los entrenamientos tardan: se lanzan y se avanza con otra tarea mientras corren. El martes y el miércoles hay dos horas
de G4s y de `normalizar_codigo_v2` que se pueden hacer **sobre el `dataset_v1.csv`**, sin esperar los datos nuevos.

## 6. Catálogo de tareas

| ID | Tarea | Hecho cuando | h |
|---|---|---|---|
| K2 | **Preparar el repo:** actualizar `modelo-v2` con `main` (`git merge origin/main`); etiquetar `lab1-0.3.0` en `main`; versiones fijas en `requirements.txt` (scikit-learn 1.8.0, numpy 2.3.3, pandas 2.3.3, las del `0.3.0`). Proteger `main` es opcional ahora y obligatorio en R2 del integrador | `git tag` muestra la etiqueta | 0,5 |
| K3 | **Línea base sin reentrenar:** `python -m unittest discover -s tests`, `vulnminer scan samples/demo_microservices`, `docs/modelo/evaluacion_modelos.md` y el notebook 05. **No correr `scripts/evaluar_modelos.py`:** sobrescribe el artefacto | Tres observaciones propias anotadas | 0,75 |
| K4 | **Datos crudos:** pedir a Zaith los CSV crudos; si no los tiene, lanzar hoy la descarga de CrossVul desde Hugging Face (`hitoshura25/crossvul`) | Los crudos están en tu máquina o la descarga corre | 0,5 |
| G4s | **`comprobar_memorizacion.py`:** los 10 tokens de más peso por categoría (regresión logística) y en cuántos grupos de train aparece cada uno | Reproduce `hgfedcba` sobre el `0.3.0` | 2 |
| CA | **24 casos escritos a mano:** 8 de credenciales (literal y formato distintos en cada una, con su versión segura que lee de variable de entorno o gestor de secretos), 6 de API2 (JWT sin `exp`, sin verificar firma ni algoritmo, token en la URL), 4 de API7 (SSRF con `requests`, `httpx`, `axios`, `fetch`), 3 de API8 y A02 (CORS abierto, modo debug, errores con traza) y 3 de API4 en estilos distintos a los del v1. ≥ 3 frameworks (Flask, FastAPI, Django; Express, Fastify; NestJS), campo `autor`, ningún literal repetido | 24 pares en `modelo-v2` antes del corte | 4 |
| CR | **Criterios de etiquetado** (D7): media página con cuándo aplica cada categoría API y cuándo además la web, con un ejemplo positivo y uno negativo | `docs/owasp/criterios_v2.md` | 0,75 |
| AP | **Aplicaciones de API reales:** VAmPI (MIT, ya revisada en el Lab 1) y Damn Vulnerable RESTaurant (FastAPI; por verificar existencia y licencia: si falla, se anota y se pasa a otra). Fragmentos con `fragmentos.py`, versión segura escrita por ti si la app no la trae | Filas con trazabilidad completa y licencias en `THIRD_PARTY_NOTICES.md` | 2,5 |
| H1 | **`construir_dataset_v2.py`:** parte del v1; quita lo auditado (los 11 `hgfedcba` y plantillas parecidas); suma casos y aplicaciones; partición de D2; tope por fuente solo en train | Corre y escribe `dataset_v2.csv` con su resumen | 3 |
| VAL | **`validar_dataset_v2.py`:** G1, G2 y G3, y cercanía entre particiones, con v1 y v2 lado a lado | Imprime las metas con ambos datasets | 1 |
| MD1 | **`normalizar_codigo_v2`** (D3) con pruebas unitarias | Las pruebas del v1 siguen en verde y `normalizar_codigo` no cambia | 1,5 |
| EX | **Notebook de Explore del v2:** categorías, vulnerables y no vulnerables, lenguajes, desbalance, frecuencias, matriz API ↔ web | Corre de punta a punta y cada gráfico está interpretado | 1 |
| MD4 | **Desbalance y pipeline reproducible:** pesos de clase y `scripts/preparar_caracteristicas.py` con pruebas | Con la semilla 0 produce las mismas matrices dos veces | 1 |
| ML1 | **Búsqueda:** `StratifiedGroupKFold` y leave-one-source-out (diagnóstico); métrica = F1 por categoría, F1 macro y F1 de «no vulnerable»; cada corrida deja su JSON | Una corrida de prueba se repite igual | 2 |
| H2a | **Adaptar `ajustar_modelo.py` y `evaluar_modelos.py`:** leer `dataset_v2.csv`, `normalizar_codigo_v2`, versión `1.0.0` y salida a `models/vulnminer_v2.joblib` | Corren sin tocar `vulnminer_baseline.joblib` | 1 |
| ML2 | **Algoritmos e hiperparámetros:** regresión logística (`C`, penalización, pesos de clase), LinearSVC, SVM calibrado y Random Forest (árboles, hojas mínimas, `max_features`), con la grilla de TF-IDF | Tabla con media ± desvío por algoritmo | 3 |
| ML3 | **Compuerta y umbrales por categoría**, ajustados solo en val | Umbrales en el JSON de la corrida | 0,75 |
| ML4 | **Selección:** el criterio se escribe **antes** de ver el resultado (F1 macro y F1 de «no vulnerable» en validación agrupada; leave-one-source-out de desempate) | Criterio y decisión en el informe | 0,75 |
| ML5 | **Serialización y contrato:** el artefacto conserva las claves de `predictor.py`; `tests/test_modelos.py` lo valida | Pruebas en verde | 0,75 |
| AS1 | **Evaluación en test, una sola vez (CP2):** precisión, sensibilidad, F1, F1 macro, métricas por categoría y matrices de confusión; `0.3.0` contra v2 sobre el test del v1 y sobre el completo | Tablas y gráficos por script; el JSON del test se guarda una vez | 1,5 |
| EXT | **Pruebas externas (G6):** escanear crAPI, NodeGoat + DVNA y PyGoat con los dos modelos y comparar en las 11 conocidas (notebook 06, secciones 7c a 7e) | Tabla v2 contra `0.3.0` | 2 |
| AS3 | **Errores y G4:** falsos positivos y negativos con ejemplos reales, y la comprobación de memorización sobre el modelo final | Un apartado en el informe | 1,5 |
| AS4 | **Tabla de metas G1–G6:** cumplida, no cumplida y por qué | Tabla honesta en el informe | 0,75 |
| CL1 | **Integrar el v2 en la CLI:** `--model` por defecto solo si gana, versión esperada en `tests/test_cli.py`, excluir `.min.js` y código de terceros (16 de los 72 hallazgos de NodeGoat + DVNA eran librerías minificadas) | `python -m unittest discover -s tests -v` pasa | 1,5 |
| IN | **Informe:** actualizar las secciones con las cifras del v2, salidas de los scripts | Informe completo | 1,5 |
| CLONE | **Clon limpio:** clonar el repo en una carpeta nueva, instalar, correr pruebas y escanear el demo y un proyecto que no conozcas | Todo corre sin ayuda | 0,75 |
| TB | **Traspaso** a Stefany y Zaith (sección 8) | Hecho el viernes | 0,75 |

## 7. Ampliaciones, por orden de valor

Se añaden **solo si hay horas** y, después del viernes, solo si el integrador va a tiempo. Entran como v2.1 sin cambiar el
contrato del artefacto.

| | Ampliación | Qué da | h | Depende de |
|---|---|---|---|---|
| **A1** | **Vocabulario por grupos:** un token entra al modelo solo si aparece en ≥ 3 grupos de train, como transformador compatible con el artefacto | Memorización: ataca la causa en todas las categorías, no solo en las credenciales | 2 | — |
| **A2** | **Palanca de volumen:** CrossVul completo (JS y TS), CVEfixes filtrado por repositorios de frameworks de API y más código común seguro (NestJS, Fastify, FastAPI) para sostener ≥ 40 % de no vulnerables | Volumen: meta de ≥ 3 000 fragmentos y ≥ 100 de TypeScript | 4 | K4 |
| **A3** | **API1, API3 y API5 como piloto:** 20 pares a mano (API1 acceso a un objeto por `id` sin comprobar al dueño; API3 asignación masiva; API5 función de administración sin rol) y 2 aplicaciones más | Categorías de API que hoy no existen | 5,8 | — |
| **A4** | **`contexto_api`:** marca de fragmento de endpoint (`@app.route`, `@router.get`, `@Get()`, `router.get(`), comprobando que también aparezca en código seguro | G3: medir cuánto del dataset es realmente de API | 1 | — |
| **A5** | **Re-etiquetado de candidatas** de CVEfixes y CrossVul en contexto API con CWE de autorización (639, 285, 862, 863) o de propiedades (915): decides la categoría **mirando el código**, no por el CWE | Datos reales para API1, API3 y API5 | 2 | A2 |
| **A6** | **Externos ampliados:** ≥ 6 vulnerabilidades nuevas, ≥ 3 de API | Más evidencia que las 11 conocidas | 2,5 | — |
| **A7** | **Textos de API1, API3 y API5 en `hallazgos.py`** (severidad, recomendación, descripción; el de API3 se retiró en el `0.3.0`) y pruebas | CLI con las categorías nuevas | 1 | A3 |
| **A8** | **OpenAPI** como entrada (casos de KICS, Apache-2.0) y **Java** (`vul4j`, filas Java de los CSV crudos) | Cobertura de especificaciones y del ejemplo Spring Boot del enunciado | 5 + 7 | K4 para Java |
| **P3** | **Adelantar la CLI del integrador:** `--changed-files`, códigos de salida 0/1/2 y `commit` en el reporte (M1, M2 y M4 de `plan_de_trabajo.md`) | Es trabajo del integrador, no del modelo | 6 | — |

Con A1 + A2 + A3 el plan se acerca a lo que pedías sobre datos de API y volumen: ≈ 12 h más.

## 8. Traspaso y defensa

Que lo haga una sola persona resuelve la velocidad, no la defensa: el integrador pregunta por el modelo (2 de sus 10 puntos
de defensa) y se califica por persona. Por eso el viernes se hace un **traspaso de 45 minutos** a Stefany y Zaith:

1. **SEMMA con los archivos reales** (10 min): qué salió de cada fase y dónde está en el repo.
2. **Qué cambió respecto al `0.3.0` y por qué** (15 min): los tres fallos de la sección 1 y cómo se corrigió cada uno.
3. **Correr la CLI** sobre un proyecto en vivo y leer un hallazgo completo (10 min).
4. **Limitaciones y metas no cumplidas** (10 min).

Zaith conoce el `0.3.0` y Stefany la CLI, así que el v2 solo les cambia datos, preprocesador y cifras.

**Andrés debe poder hacer sin ayuda** (es el autor):

- [ ] Explicar SEMMA con el producto real de cada fase.
- [ ] Decir de dónde sale cada fuente, su licencia y por qué un fragmento concreto es vulnerable.
- [ ] Reconstruir dataset → características → entrenamiento → evaluación, con los comandos.
- [ ] Explicar el fallo de `hgfedcba`, cómo se corrigió y mostrar la prueba (SHAP).
- [ ] Explicar la comparación de algoritmos, los hiperparámetros y por qué se eligió el modelo.
- [ ] Explicar precisión, sensibilidad, F1, F1 macro, multietiqueta y matriz de confusión.
- [ ] Explicar test, validación y pruebas externas, y por qué el test se abrió una sola vez.
- [ ] Correr la CLI sobre un proyecto desconocido y explicar un hallazgo completo.
- [ ] Decir qué metas no se cumplieron y qué limitaciones quedan.

**Preguntas de práctica:** (1) ¿Qué corrigió el sobreajuste y con qué evidencia? (2) ¿Por qué se vacía el literal de una
contraseña y no se pone un marcador? (3) ¿Qué detecta leave-one-source-out que la validación por grupos no? (4) ¿Cómo sabes
que una categoría API no es solo su gemela web? (5) ¿Por qué se conservó el test del v1? (6) ¿Por qué se ajustaron los
hiperparámetros después de limpiar los datos? (7) ¿Qué habría pasado si ajustas un umbral en test? (8) ¿Cómo evitaste que
tus propios casos se memoricen? (9) ¿Qué mejoró y qué empeoró frente al `0.3.0`? (10) ¿Qué parte la decide el modelo y cuál
las reglas estáticas? ¿Por qué cumple el enunciado?

## 9. Riesgos y recortes

| Riesgo | Qué hacemos |
|---|---|
| **Los CSV crudos no aparecen** (K4) | Sin ellos no hay A2 ni A5; el v2 parte del v1 y el volumen sale de casos y aplicaciones |
| Una aplicación no existe o su licencia no sirve | Se verifica antes de copiar; se anota y se pasa a otra |
| Son ≈ 37 h para una persona en 4 días | Se lanzan los entrenamientos y se avanza mientras corren; si no alcanza, ver el orden de recortes |
| Tu atraso frena el integrador | No: el integrador arranca con el `0.3.0` (D6) |
| El v2 rinde menos que el `0.3.0` en test | Es posible y es honesto: el test del v2 es más duro. Se reporta, se compara en el test del v1 y en los externos, y D6 decide cuál usa el integrador |
| Tus casos a mano se memorizan | ≥ 3 frameworks, estilos distintos y G1 |

**Si faltan horas, se recorta en este orden:** (1) EXT, de 3 proyectos a 1; (2) ML2, de 4 algoritmos a 3 (sin SVM
calibrado); (3) CA, de 24 a 16 pares; (4) AP, de 2 aplicaciones a 1; (5) EX y la matriz G3. **No se recorta:** las
credenciales (CA de credenciales, MD1, G4s), la comparación con el `0.3.0` sobre el mismo test ni abrir el test una sola vez.
