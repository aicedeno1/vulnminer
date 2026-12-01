# Preparación de la defensa individual

La defensa vale **10 de 20 puntos** y se califica **por persona** (§7.2.2, §7.4). El docente puede pedir ejecutar un
escenario, modificar un workflow o el código en vivo y explicar cualquier decisión. Cada uno responde por el sistema
completo, no por su frente. Este documento es el material de estudio y de ensayo; el reparto del trabajo está en
[`plan_de_trabajo.md`](plan_de_trabajo.md).

Lo que el enunciado exige demostrar (§7.4), sin capturas de pantalla como sustituto:

1. Que **no se puede mezclar** cuando hay vulnerabilidades bloqueantes.
2. Que **no se puede mezclar** cuando falla el análisis.
3. Que **no se puede mezclar** saltándose una etapa del flujo.

## 1. Qué debe poder hacer cada uno sin ayuda

Marca la casilla solo cuando otro integrante te vio hacerlo, sin mirar notas. Se revisa en cada demo interna.

| # | Capacidad | Andrés | Stefany | Zaith |
|---|---|---|---|---|
| 1 | Dibujar de memoria el flujo `feature → dev → test → main`, nombrar las tres rutas permitidas y las bloqueadas, y decir **quién** bloquea cada una (el job `validar-ramas` o el ruleset) | ☐ | ☐ | ☐ |
| 2 | Abrir en GitHub los rulesets y explicar cada regla: sin push directo, PR obligatorio, aprobación, checks obligatorios, sin bypass | ☐ | ☐ | ☐ |
| 3 | Correr `vulnminer scan` en local, obtener los códigos **0, 1 y 2** y decir por qué sale cada uno | ☐ | ☐ | ☐ |
| 4 | Abrir un `reporte.json` y explicar cada campo: microservicio, archivo y línea, categoría, severidad, confianza, estado, recomendación, resultado general | ☐ | ☐ | ☐ |
| 5 | Explicar el modelo en dos minutos: SEMMA, fragmentos, TF-IDF, regresión logística, compuerta, umbrales por categoría y sus cifras reales | ☐ | ☐ | ☐ |
| 6 | Explicar las limitaciones y por qué el pipeline **no** garantiza que no haya vulnerabilidades | ☐ | ☐ | ☐ |
| 7 | Recorrer `pipeline.yml` de arriba abajo: eventos, jobs, `needs`, permisos, cómo llega el código de salida al bloqueo | ☐ | ☐ | ☐ |
| 8 | Modificar un workflow en vivo y comprobar el cambio con un PR | ☐ | ☐ | ☐ |
| 9 | Provocar y explicar un escenario bloqueado y uno exitoso, en vivo | ☐ | ☐ | ☐ |
| 10 | Explicar cómo se protegen el token de Telegram y los archivos del pipeline y del modelo, y por qué el bloqueo no depende de Telegram | ☐ | ☐ | ☐ |
| 11 | Correr las pruebas de cada etapa y decir qué cubre cada una (unitarias, integración, funcionales, API, autenticación) | ☐ | ☐ | ☐ |
| 12 | Corregir un hallazgo, empujar el commit y mostrar la nueva ejecución del pipeline | ☐ | ☐ | ☐ |

## 2. Matriz de dominio

Califícate de 0 a 3 en cada tema y actualiza tu columna al cerrar cada hito. No es una nota: sirve para saber qué
sesión de pareja falta.

| Nivel | Significado |
|---|---|
| 0 | No lo sé |
| 1 | Lo reconozco cuando lo veo |
| 2 | Lo explico sin ayuda |
| 3 | Lo explico, lo ejecuto y lo modifico en vivo |

**Meta:** antes del domingo 13-dic, **nadie por debajo de 2 en ningún tema**; en su propio frente y en el que respalda,
3.

| Tema | Frente | Andrés | Stefany | Zaith |
|---|---|---|---|---|
| Conceptos: DevSecOps, Shift Left, Secure by Design | — | | | |
| Flujo de ramas y rulesets | F2 | | | |
| CLI, modo PR y códigos de salida | F1 | | | |
| Política de bloqueo y reporte JSON | F1 | | | |
| Modelo (SEMMA, algoritmo, métricas, límites) | F1 | | | |
| Clasificación OWASP Top 10:2025 / API 2023 y CWE | F1 | | | |
| Workflows de GitHub Actions | F3 | | | |
| Pruebas por etapa y microservicios | F4 | | | |
| Telegram y protección de secretos | F5 | | | |
| Escenarios E01–E12 | F6 | | | |

## 3. Banco de preguntas

Se sortean en los simulacros, siempre de un frente que **no** sea del que responde. Cada pregunta dice dónde está la
respuesta en el repo, para estudiarla ahí.

### Conceptos de DevSecOps (1 punto)

1. ¿Qué es *Shift Left* y dónde se ve en nuestro pipeline?
2. ¿En qué se diferencian *Secure by Design* y DevSecOps? Da un ejemplo concreto del repo para cada uno.
3. ¿Por qué el análisis corre sobre el Pull Request y no después del merge?
4. ¿Por qué un resultado limpio del modelo no garantiza ausencia de vulnerabilidades? (§4.3.1; recall en
   `docs/GUIA_INICIO_Y_PENDIENTES_TECNICOS.md`, sección 7)
5. ¿Por qué ningún hallazgo sale «confirmado»? ¿Qué significan `potencial` y `pendiente de revisión`? (`src/vulnminer/hallazgos.py`)
6. ¿Qué riesgos introduce el propio pipeline (secretos, workflows editables) y cómo los mitigamos?

### Arquitectura y flujo de ramas (2 puntos)

1. Dibuja el flujo. ¿Qué rutas se bloquean y qué lo hace: el job `validar-ramas` o el ruleset?
2. ¿Por qué se bloquea `dev → main` si `dev` ya tiene todo validado?
3. Si alguien hace `git push origin test`, ¿qué pasa y qué regla lo impide? Demuéstralo.
4. ¿Qué diferencia hay entre la protección de ramas clásica y los rulesets? ¿Cuál usamos y por qué?
5. ¿Cómo evitamos que alguien con permisos se salte los controles? ¿Y que cambie el workflow o el modelo? (CODEOWNERS, sin bypass)
6. ¿Qué pasa con un PR ya aprobado si se añade un commit? ¿Los controles se ejecutan de nuevo?
7. ¿Por qué cada integrante trabaja en su propia rama `feature/*` creada desde `dev`?

### Modelo y clasificación (2 puntos)

1. Explica SEMMA y qué salió de cada fase que hoy usa el pipeline (`src/vulnminer/fragmentos.py`, `dataset_v1`, modelo 0.3.0).
2. ¿Qué entra y qué sale del modelo? ¿Qué es la compuerta y para qué sirven los umbrales por categoría? (`models/README.md`)
3. ¿Por qué regresión logística y no SVM o Random Forest? (`docs/modelo/evaluacion_modelos.md`)
4. ¿Qué significan F1 macro 0,484 y recall 0,63 y qué implican para un pipeline que bloquea?
5. ¿Qué categorías evalúa y cuáles no? ¿Por qué API3 quedó fuera?
6. ¿Cómo pasa una categoría a OWASP Top 10:2025, a API Security 2023 y a un CWE? (`docs/owasp/cwe_owasp.md`)
7. ¿Qué es la memorización y cómo se ve en los falsos positivos? (`notebooks/05_explicabilidad.ipynb`)
8. ¿Qué hace `reglas.py` y por qué no asigna categorías?
9. ¿Cómo decide la política que un hallazgo es bloqueante y por qué no bloquea todo?
10. ¿Qué hace `--changed-files` y qué parte del contexto del proyecto sigue necesitando la CLI?

### Workflows de GitHub Actions (2 puntos)

1. Recorre `pipeline.yml`: eventos, jobs, `needs`, `permissions`.
2. ¿Cómo sabe el workflow qué archivos cambiaron? ¿Por qué `fetch-depth: 0`?
3. ¿Cómo llega el código de salida de la CLI a bloquear el merge?
4. ¿Qué hace `control-de-integracion` y por qué usa `if: always()`?
5. ¿Por qué un workflow requerido no puede tener un filtro `paths:`?
6. ¿Dónde quedan los reportes, cuánto duran y quién puede verlos?
7. ¿Por qué se fija la versión de scikit-learn en el workflow?
8. ¿Qué cambia entre las etapas `dev`, `test` y `main` y dónde está ese `if` en el YAML? (Tabla 2)

### Demostración práctica (2 puntos)

1. Muestra un PR bloqueado por vulnerabilidades, abre el reporte y explica un hallazgo completo.
2. Provoca un fallo del modelo (E08) y explica por qué sale 2 y no 1.
3. Abre `feature → main` y enseña el motivo exacto del bloqueo.
4. Corrige el hallazgo, empuja y muestra la nueva ejecución (E10).
5. Muestra el mensaje de Telegram: qué datos lleva y cuáles **no** (código, secretos).
6. Provoca el fallo de Telegram (E12) y demuestra que el merge sigue bloqueado.
7. Haz un push directo a una rama protegida (E11) y explica el mensaje de rechazo.

### Argumentación y resolución de problemas (1 punto)

1. ¿Por qué bloqueamos solo la severidad alta? ¿Qué pasaría con una política más estricta o más laxa?
2. Un falso positivo bloquea el trabajo de un compañero: ¿qué haces? (la respuesta correcta no es desactivar el check)
3. ¿Cómo mejorarías el recall sin romper el contrato entre el modelo y la CLI? (`models/README.md`)
4. Si se filtra el token del bot, ¿qué haces, en qué orden?
5. ¿Qué cambiarías con una semana más?

## 4. Ejercicios de modificación en vivo

El docente puede pedir un cambio en el momento (§7.2.2). Antes del domingo 13, **cada uno hace con sus manos al menos
seis** de estos, en una rama `feature/*`, con su PR y la verificación en el pipeline.

1. Hacer que `dev` acepte también ramas `hotfix/*` (`validar-ramas`) y probarlo con un PR.
2. Cambiar la confianza mínima de la política y ver cómo cambia el resultado de un mismo escaneo.
3. Hacer que los hallazgos de severidad media también bloqueen.
4. Añadir un campo nuevo al mensaje de Telegram (por ejemplo, la lista de archivos afectados).
5. Excluir un microservicio del análisis, o añadir uno nuevo y escanearlo.
6. Añadir un paso al workflow que escriba el número de hallazgos en `$GITHUB_STEP_SUMMARY`.
7. Hacer que la CLI salga con 2 si no hay ningún archivo analizable y escribir la prueba.
8. Añadir una prueba unitaria que falle y mostrar el bloqueo en el job `pruebas`.
9. Añadir una regla estática en `reglas.py` con su prueba.
10. Renombrar un check obligatorio y adaptar el ruleset sin dejar el PR bloqueado para siempre.

## 5. Simulacros

| Simulacro | Fecha | Alcance |
|---|---|---|
| n.º 1 | sáb 12-dic | Criterios de arquitectura, ramas y demostración, con lo que ya funcione |
| n.º 2 | dom 13-dic | Defensa completa, antes del congelamiento |
| n.º 3 | lun 14-dic | General: se simula el día real, con los entregables ya cerrados |

**Formato (30 min por persona, los otros dos hacen de docente):**

| Min | Qué pasa |
|---|---|
| 5 | Dibuja la arquitectura de memoria y explica el flujo |
| 10 | Ejecuta en vivo un escenario sorteado |
| 5 | Hace en vivo una modificación sorteada de la sección 4 |
| 10 | Responde preguntas del banco, sorteadas de frentes ajenos |

**Reglas del simulacro**

- Los «docentes» puntúan con la Tabla 5 del enunciado (0 a 10 en total) y escriben tres cosas: lo que salió bien, lo que
  falló y qué sesión de pareja hace falta.
- Responder «eso lo hizo otro» vale cero en esa pregunta, igual que el día real.
- Lo que falle se vuelve una tarjeta `brecha` en el tablero y se cierra con una pareja **antes** del siguiente simulacro.
- Si alguien queda por debajo de 2 en un tema, el dueño de ese frente le dedica una sesión, aunque no sea su respaldo.

## 6. La noche anterior (lun 14-dic)

- [ ] Repo clonado en la laptop de cada uno, con `pip install -e .` hecho y la CLI corriendo.
- [ ] Sesión de GitHub abierta con acceso a rulesets, Actions y secretos.
- [ ] Un PR de cada escenario (E01–E12) listo para mostrar, en una pestaña o en el tablero.
- [ ] Telegram abierto con el grupo del bot visible.
- [ ] Una grabación de pantalla de cada escenario **como respaldo** (si falla internet). No sustituye la demostración.
- [ ] Los tres hicieron la prueba del clon limpio y sus correcciones están mezcladas en `main` por el flujo.
- [ ] Cada uno repasó la sección 1 de este documento y tiene todas sus casillas marcadas.
