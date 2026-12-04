# Plan de trabajo en equipo · Proyecto Integrador Parcial II

Pipeline DevSecOps con GitHub Actions y `vulnminer`. Equipo: **Andrés, Stefany y Zaith**.
Entrega y defensa: **martes 15-dic-2026**.

**Calendario reajustado el 1-dic.** El modelo nuevo lo rehace **Andrés solo** y se entrega el **viernes 4-dic**
(`plan_nuevo_modelo.md`); este trabajo corre del **viernes 4 por la noche al martes 15: 11 días (5–15 dic)**, no los 14 del
plan original. Se construye en **este mismo repo** (`aicedeno1/vulnminer`). **El integrador no espera al v2:** arranca con
el modelo `0.3.0` y cambia con `--model` solo si el v2 gana la comparación (D6 de ese plan).

> **Decidido el 1-dic:** este trabajo **no se adelanta**. Stefany y Zaith empiezan el 5-dic, cuando el modelo ya esté en el
> pipeline, porque necesitan tenerlo para ir haciendo commits.

Los números de sección (§) y las tablas citadas son los del enunciado del Proyecto Integrador Parcial II (PDF del
docente, Prof. Geovanny Cudco). El PDF no está en el repo: cada uno debe tenerlo a mano.

## 0. La regla que organiza todo

El enunciado dice tres cosas que cambian la forma de trabajar respecto al Laboratorio 1:

- La defensa es **individual** y se evalúa «independientemente de la calificación obtenida en la entrega grupal» (§7.4).
- Cada integrante debe demostrar el dominio «conceptual y práctico de la solución» **completa**, y el docente puede pedir
  ejecutar escenarios y **modificar el código en vivo** (§7.2.2).
- La participación se evidencia con **commits y Pull Requests** de cada uno (§7.4), y las capturas sin demostración
  funcional no bastan.

> **Cada frente lo construye una persona y lo entienden, hasta poder defenderlo, las tres.**
> En la defensa nadie puede decir «eso lo hizo otro»: vale cero en esa pregunta.

Todo lo demás de este documento (dueño, respaldo y revisor, parejas, demos internas, escenarios ejecutados por quien no
los construyó, simulacros) existe para cumplir esa frase. La preparación de la defensa está en
[`preparacion_defensa.md`](preparacion_defensa.md).

## 1. Qué se califica y qué frente lo cubre

| Criterio de la entrega (§7.2.1) | Puntos | Frente |
|---|---|---|
| Arquitectura de la solución y organización del repositorio | 1 | F6 |
| Gestión, protección y validación del flujo de ramas | 2 | F2 |
| Integración del modelo y clasificación de vulnerabilidades | 2 | F1 |
| Implementación y automatización del pipeline con GitHub Actions | 2 | F3 y F4 |
| Notificaciones con Telegram | 1 | F5 |
| Validación de escenarios y evidencias | 1 | F6 |
| Documentación técnica y organización de los entregables | 1 | F6 |

La defensa (10 puntos) pregunta lo mismo por criterio: conceptos (1), arquitectura y flujo de ramas (2), modelo (2),
workflows (2), demostración de escenarios (2) y argumentación (1). **Los seis los responde cada integrante.**

## 2. Punto de partida (revisado en el repo el 1-dic)

Ya existe: la CLI `vulnminer scan` con el modelo 0.3.0, reportes JSON y HTML con los 13 campos por hallazgo, y 90 pruebas
que pasan (`python -m unittest discover -s tests`). También un proyecto de muestra con cinco microservicios
(`samples/demo_microservices`), **vulnerable a propósito**.

Ese es el estado del 1-dic. El viernes 4 llega el modelo v2 a `main`: las cifras del modelo y de las pruebas pueden
cambiar, pero la brecha de la tabla de abajo sigue igual, salvo lo que adelante la tarea P3, opcional, del plan del modelo (M1, M2
y M4, que el viernes por la tarde pasarían a revisión).

Lo que falta frente al enunciado:

| El enunciado pide | Hoy |
|---|---|
| Códigos de salida 0, 1 y 2 (§4.3.1) | `main()` devuelve 0 aunque haya hallazgos. Solo «sin microservicios» da 2. Un error no capturado (p. ej. falta el modelo) termina con traceback y **código 1, que el pipeline leería como «vulnerabilidades»** |
| Analizar los archivos modificados con `git diff` (§4.3) | `scan` recorre toda la ruta; no hay `--changed-files` ni `--base` |
| Reporte con id del commit y resultado general (§4.3.7) | El JSON no trae `commit` ni `resultado_general` |
| Saber qué es una vulnerabilidad *bloqueante* | No hay política: todo hallazgo es «potencial» o «pendiente de revisión» |
| Workflows en `.github/workflows/` (§4.4) | No existe la carpeta |
| Ramas `dev` y `test`, con protección (§4.2) | Solo existen `main` y ramas de trabajo, sin reglas |
| Notificaciones por Telegram (§4.5) | Nada |
| Compilación y pruebas unitarias, de integración, funcionales, de API y de autenticación (Tabla 2) | El demo no tiene pruebas; las 90 pruebas actuales son del modelo y la CLI |
| Un proyecto **sin hallazgos** para E01 | El demo siempre bloquearía: tiene 12 vulnerabilidades puestas a propósito |

## 3. Reparto

Cada frente tiene tres roles:

- **Dueño:** lo construye y responde por él. Abre los PR del frente.
- **Respaldo:** lo co-construye en dos sesiones de pareja, debe poder explicarlo y reemplazar al dueño.
- **Revisor:** aprueba los PR del frente. No aprueba sin haberlo ejecutado.

El respaldo es quien más sabe del tema y el dueño quien menos: **se aprende construyendo lo que no se domina, con el
experto al lado.** Es lo contrario de lo que pasó en el Laboratorio 1. El reparto parte de lo que dice el README de
entonces (Zaith, el modelo; Stefany, la CLI y el informe; Andrés, los datos y las muestras). Si alguien se siente
cómodo en otro rol, se cambian los nombres en el kickoff: la estructura no cambia.

| Frente | Qué incluye | Dueño | Respaldo | Revisor |
|---|---|---|---|---|
| **F1** Modelo en CI | CLI en modo PR, códigos de salida, política de bloqueo, reporte JSON | Andrés | Stefany (hizo la CLI) | Zaith (hizo el modelo) |
| **F2** Ramas y protección | Validación de ramas, rulesets, CODEOWNERS, protección del pipeline y del modelo | Zaith | Andrés (administra el repo) | Stefany |
| **F3** Workflows | GitHub Actions por etapa (Tabla 2), artefactos, control final | Zaith | Stefany | Andrés |
| **F4** Microservicios y pruebas | Proyecto base seguro, compilación, pruebas unitarias, de integración, funcionales, de API y de autenticación | Stefany | Zaith | Andrés |
| **F5** Telegram | Notificador, secretos, fallo de envío | Stefany | Andrés | Zaith |
| **F6** Evidencias y documentación | Diagrama, README, evidencias E01–E12, entregables | Los tres (sección 8) | — | — |

Horas de construcción por persona (estimación orientativa, sin contar parejas, demos ni simulacros):

| | Preparación | Frentes como dueño | Documentación | Escenarios | Total |
|---|---|---|---|---|---|
| Andrés | 3 | F1: 19 | 3 | 6 | **31** |
| Stefany | 0 | F4: 16 + F5: 7 | 1 | 6 | **30** |
| Zaith | 0 | F2: 8 + F3: 12 | 5 | 6 | **31** |

A eso se suman unas 12 horas por persona de coordinación y defensa (kickoff, parejas, tres demos, tres simulacros):
**unas 40 horas en 11 días, unas 3,6 al día**, justo después del esfuerzo del modelo. Si no alcanza, el orden de recortes
está en la sección 11.

## 4. Reglas del equipo

1. **Nadie aprueba su propio PR.** Los rulesets exigen una aprobación de otra persona y se activan desde el día 2, así
   que también rige para nuestro trabajo. El revisor ejecuta el cambio en su máquina y escribe en el PR dos líneas:
   *qué entendí* y *qué probé*.
2. **Dos sesiones de pareja por frente** (45–60 min, videollamada con pantalla compartida): una al inicio (diseño) y una
   al final (repaso). **Maneja el que no es dueño:** el dueño dicta y el respaldo teclea. El commit lleva
   `Co-authored-by:` del otro, para que la pareja quede en el historial.
3. **Demo interna al cerrar cada hito** (20–30 min, los tres). El dueño muestra el frente funcionando; los otros dos
   preguntan como lo haría el docente. Lo que no se sepa responder se anota en el tablero como `brecha`.
4. **Stand-up escrito a diario** en el grupo, tres líneas: *hice / haré / me bloquea.* Quien lleva 24 horas bloqueado
   lo dice; el respaldo entra.
5. **Los escenarios los ejecuta quien no construyó el frente que prueban** (sección 9).
6. **Matriz de dominio** (0–3 por tema, en `preparacion_defensa.md`): cada quien se califica en cada demo. Meta antes
   del 13-dic: nadie por debajo de 2 en ningún tema.
7. **Ramas y commits:** el flujo del enunciado también es el nuestro: `feature/<iniciales>-<tema>` creada desde `dev`,
   PR a `dev`. Commits en español con el frente al inicio (`F1: códigos de salida 0/1/2`). Cada quien commitea su
   propio trabajo; no se commitea «por otro».
8. **Tablero:** un proyecto de GitHub con las columnas *Por hacer / En curso / En revisión / Hecho*, una tarjeta por
   tarea de la sección 8 (`M1`, `R2`...) y las etiquetas `F1`…`F6` y `brecha`.
9. **Prueba del clon limpio** (12–13 dic): alguien que no es dueño clona desde cero y sigue el README hasta correr la CLI
   y las pruebas. Lo que falle, se corrige.
10. **Congelamiento: domingo 13-dic, 22:00.** Después solo se corrigen errores, nada nuevo.
11. **Ningún secreto en chats ni commits.** El token del bot va directo a GitHub Secrets. Si se filtra, se revoca con
    `/revoke` en BotFather y se crea otro.

## 5. Contratos entre frentes

Para trabajar en paralelo, cada frente necesita saber qué le entregan los demás. Se confirman en el kickoff (vie 4-dic por la noche)
y se cambian solo avisando al dueño del otro lado. Los nombres son una propuesta; el dueño del frente puede ajustarlos
ese día.

**C1. CLI y reporte (F1 → F3, F5).**
Códigos de salida: `0` sin bloqueantes, `1` con bloqueantes, `2` ante cualquier error de ejecución.
Invocación propuesta: `vulnminer scan servicios --changed-files cambios.txt --commit <sha> --policy vulnminer-politica.json --format json,html --output reportes`.
El `reporte.json` añade `commit`, `resultado_general` (`exitoso` / `vulnerabilidades` / `error`) y `bloqueantes` (número),
además de lo que ya trae.

**C2. Nombres de los checks (F3 → F2).**
`validar-ramas`, `analisis-modelo`, `pruebas`, `validacion-final` (solo hacia `main`) y `control-de-integracion`
(el control final, que falla si falla cualquiera de los anteriores). Son los que exigirán los rulesets.

**C3. Comandos de prueba (F4 → F3).**
Un solo comando por etapa, escrito en Python para que corra igual en Windows y en el runner Linux:
`python scripts/ci/pruebas.py --etapa dev|test|main`. Devuelve 0 si todo pasa y distinto de 0 si algo falla.

**C4. Notificador (F5 ← F1, F3).**
`python scripts/ci/notificar_telegram.py --reporte reportes/reporte.json`. Lee el contexto de GitHub de variables de
entorno. Solo el paso que lo ejecuta recibe `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`.

## 6. Decisiones del kickoff

Cada una con una recomendación; se decide en el kickoff (vie 4-dic) y se anota aquí.

| | Decisión | Recomendación | Por qué |
|---|---|---|---|
| **D1** | ¿Dónde vive el proyecto de microservicios? | En este mismo repo, carpeta nueva `servicios/`, con la versión **segura**. `samples/demo_microservices` queda como fuente de código vulnerable para E02 | Un solo enlace de entrega con modelo, workflows y servicios (§6.1–6.2). El escaneo solo mira archivos cambiados, así que `samples/` no estorba mientras nadie lo toque |
| **D2** | ¿Qué es una vulnerabilidad *bloqueante*? | Hallazgo de severidad **alta** y estado `potencial (requiere verificación)`. Los de severidad media y los `pendiente de revisión` se listan como advertencia y no bloquean. La política vive en un archivo versionado y protegido | El modelo tiene falsos positivos documentados (`samples/demo_microservices/README.md`) y recall 0,63. Si todo bloquea, E01 es imposible. Hoy son severidad alta A01, A04, A05, A07 y API2 (`hallazgos.py`) |
| **D3** | Permisos del repo | Los tres como administradores y **sin bypass** para nadie en los rulesets | Solo un administrador ve y cambia rulesets y secretos; en la defensa cada uno debe poder mostrarlos. Sin bypass, ni el dueño se salta los controles (política 6 de §4.2) |
| **D4** | ¿Un workflow o varios? | Un `pipeline.yml` en `pull_request` hacia `dev`, `test` y `main`, con jobs que dependen de `github.base_ref`, más un `post-merge.yml` en `push` | Es lo más corto de explicar en la defensa: un archivo, un recorrido |
| **D5** | ¿Cómo provocamos E08 (fallo del modelo)? | Un PR de prueba que reemplaza el `.joblib` que usa la CLI (`models/vulnminer_v2.joblib` o el `baseline`, según gane en D6 del plan del modelo) por un archivo corrupto: la CLI sale con 2 y el merge se bloquea | Es un fallo real del modelo y no obliga a dejar una puerta trasera en la CLI |

Riesgo conocido de Telegram: en un `pull_request` de una rama del mismo repositorio, el workflow corre con los secretos
antes de que alguien lo revise. Se mitiga con colaboradores de confianza, revisión obligatoria de `.github/**` y
`scripts/ci/**` antes del merge (R3), secretos solo en el paso que notifica y un bot con permisos mínimos. Se declara
como riesgo residual en el README; la mejora (un `workflow_run` separado) queda para el final si hay tiempo.

## 7. Calendario

| Hito | Fechas | Debe estar listo | Cierre |
|---|---|---|---|
| **H0** Arranque | vie 4 (noche) – sáb 5 dic | Decisiones D1–D5 y contratos C1–C4 acordados. `dev` y `test`, plantilla de PR y tablero (T01), bot y secretos (T02), rulesets de fase 1. Cada uno abre un PR trivial `feature → dev` para comprobar permisos | Kickoff vie 4 por la noche o sáb 5 por la mañana (90 min, los tres) |
| **H1** Piezas base | dom 6 – mar 8 | M1, M2, M4 (o su revisión, si P3 los adelantó), R1, W1, S1, S2, N1. Un PR `feature → dev` ya pasa por `validar-ramas`, modelo y build, y manda un mensaje real a Telegram | Demo interna n.º 1, mar 8 por la noche |
| **H2** Integración | mié 9 – vie 11 | M3, M5, M6, R2 fase 2, R3, W2, W3, S3–S5, N2, N3. Se pueden ejecutar E01–E07 | Demo interna n.º 2, vie 11 |
| **H3** Escenarios y evidencias | sáb 12 – dom 13 | W4, S6, E08–E12, evidencias, README, diagrama. Prueba del clon limpio | Simulacro n.º 1 sáb 12, simulacro n.º 2 dom 13. **Congelamiento dom 13, 22:00** |
| **H4** Ensayo | lun 14 | Simulacro general, revisión de los entregables (sección 10) | Simulacro n.º 3 |
| **Entrega** | mar 15 | Entrega y defensa individual | |

Frente al plan original de 14 días, H1 y H2 pasan de 4 a 3 días y H3 de 3 a 2; el congelamiento y la entrega no se
mueven. Para que quepa: si Andrés llega a hacer P3 (opcional, plan del modelo), la CLI (M1, M2, M4) ya viene adelantada; las parejas son videollamadas de 45 minutos
que se hacen en paralelo con las demás tareas, no encima de ellas; y los escenarios que no mezclan ramas (E03–E05, E11)
se ejecutan en cuanto exista `validar-ramas` y no al final. Si H2 se atrasa, se recorta según la sección 11 y **nunca**
E01–E12.

## 8. Tareas por frente

Horas orientativas del dueño. «Hecho cuando» es la prueba que el revisor repite antes de aprobar.

### F1 · Modelo en CI — dueño Andrés · respaldo Stefany · revisor Zaith

| ID | Tarea | Hecho cuando | Hito | h |
|---|---|---|---|---|
| M1 | **Modo PR en la CLI** (§4.3.1–2, 4): `--changed-files` toma la lista de `git diff --name-only <base>...HEAD`. Analiza solo esos archivos, pero descubre los microservicios en todo el proyecto | Un cambio en un archivo de `servicios/orders` analiza solo ese archivo y lo atribuye a `orders` | H1 | 5 |
| M2 | **Códigos de salida 0/1/2** (Tabla 1). Cualquier excepción (modelo ausente, ruta inválida, `--threshold` fuera de rango) sale con 2, nunca con el 1 de Python | Una prueba unitaria por código, incluida «modelo inexistente → 2» | H1 | 3 |
| M3 | **Política de bloqueo** (D2) en un archivo versionado: severidad mínima, estados que bloquean y confianza mínima | Cambiar solo el archivo cambia el resultado de un mismo escaneo | H2 | 4 |
| M4 | **Reporte JSON** con `commit`, `resultado_general` y `bloqueantes`; comprobar uno por uno los campos de §4.3.7 | Un `reporte.json` real cumple la lista de §4.3.7 | H1 | 2 |
| M5 | **Pruebas** de M1–M4 en `tests/`; las 90 actuales siguen en verde | `python -m unittest discover -s tests -v` pasa | H2 | 3 |
| M6 | **Medir el código limpio de F4**: escanear `servicios/` y anotar hallazgos y bloqueantes. Si hay bloqueantes falsos, ajustar la política (no reentrenar) y documentarlo como limitación | Nota en el README con el resultado y la decisión | H2 | 2 |

### F2 · Ramas y protección — dueño Zaith · respaldo Andrés · revisor Stefany

| ID | Tarea | Hecho cuando | Hito | h |
|---|---|---|---|---|
| R1 | **Job `validar-ramas`**: acepta `feature/* → dev`, `dev → test`, `test → main` y rechaza el resto con un mensaje claro, usando `github.head_ref` y `github.base_ref` | E03, E04 y E05 se bloquean y E01, E06 y E07 pasan este job | H1 | 3 |
| R2 | **Rulesets de `dev`, `test` y `main`** (§4.2): sin push directo, solo PR, una aprobación de otra persona, checks de C2 obligatorios, sin bypass. Exportar el JSON de cada ruleset a `.github/rulesets/` (entregable §6.4). **Fase 1** (día 2): PR + aprobación + sin push. **Fase 2** (H2): se añaden los checks | `git push origin dev` es rechazado y un PR sin checks verdes no se puede mezclar | H0 y H2 | 3 |
| R3 | **CODEOWNERS** y protección de `.github/**`, `scripts/ci/**`, `models/**`, `src/vulnminer/**` y el archivo de política (política 9 de §4.2) | Un PR que toca `models/` no se mezcla sin la revisión de otro | H2 | 2 |

### F3 · Workflows — dueño Zaith · respaldo Stefany · revisor Andrés

| ID | Tarea | Hecho cuando | Hito | h |
|---|---|---|---|---|
| W1 | **Esqueleto de `pipeline.yml`**: evento, `checkout` con `fetch-depth: 0`, Python con versiones fijadas (scikit-learn 1.8.0, por el `.joblib`), `pip install -e .`, archivos cambiados, CLI, `reportes/` subido como artefacto. **Sin secretos en este job** | Un PR de prueba deja el `reporte.json` descargable en la ejecución | H1 | 4 |
| W2 | **Controles por etapa** (Tabla 2). `dev`: build, unitarias, integración. `test`: además funcionales, API y autenticación. `main`: además validación final (escaneo del proyecto completo y comprobar que el origen es `test`). Llama al comando de C3 | Los PR hacia `dev`, `test` y `main` ejecutan cada uno su lista de controles | H2 | 5 |
| W3 | **Job `control-de-integracion`** con `if: always()`: falla si algún job anterior falló o se omitió. Resumen en `$GITHUB_STEP_SUMMARY` | Romper un job intermedio deja este job en rojo | H2 | 2 |
| W4 | **`post-merge.yml`** en `push` a `dev`, `test` y `main` (§5.4): repite los controles; en `main` registra la versión estable con un tag (§5.6) | Tras mezclar a `main` aparece el tag | H3 | 1 |

### F4 · Microservicios y pruebas — dueño Stefany · respaldo Zaith · revisor Andrés

| ID | Tarea | Hecho cuando | Hito | h |
|---|---|---|---|---|
| S1 | **Proyecto base `servicios/`**: la estructura del demo (cinco servicios Flask y Express con `docker-compose.yml`) en versión segura. Añadir al menos una llamada entre dos servicios, para poder probar la comunicación (§5.4) | `vulnminer scan servicios` da 0 bloqueantes (se confirma con M6) | H1 | 4 |
| S2 | **Compilación** de cada servicio (`python -m compileall`, `npm ci`, `docker build` si cabe en el runner) | Falla si se rompe la sintaxis de un servicio | H1 | 2 |
| S3 | **Pruebas unitarias** por servicio | Pasan en local y en el runner | H2 | 3 |
| S4 | **Pruebas de integración**: levantar los servicios y comprobar `/health` y la llamada entre dos de ellos | Fallan si un servicio no responde | H2 | 2 |
| S5 | **Pruebas funcionales, de API y de autenticación y autorización**: códigos HTTP, forma de las respuestas, sin token → 401, token de otro usuario → 403 | Cubren la lista de `test` de la Tabla 2 | H2 | 4 |
| S6 | **Variantes para los escenarios**: una rama con una vulnerabilidad copiada del demo (E02), una con una prueba rota (E09) y la corrección (E10) | Las tres existen y se describen en el tablero | H3 | 1 |

### F5 · Telegram — dueño Stefany · respaldo Andrés · revisor Zaith

| ID | Tarea | Hecho cuando | Hito | h |
|---|---|---|---|---|
| N1 | **`notificar_telegram.py`**: solo biblioteca estándar, HTTPS a `api.telegram.org`. Mensaje con los diez datos de §4.5: repositorio, usuario, commit, n.º de PR, ramas, microservicios afectados, n.º de vulnerabilidades, categorías y severidades, estado y enlace a la ejecución | Llega un mensaje real al grupo | H1 | 4 |
| N2 | **Seguridad** (§4.5.2): secretos solo en el paso que notifica; `continue-on-error` en ese paso, de modo que el bloqueo lo decide `control-de-integracion` y no el envío; el token no se imprime; el mensaje lleva archivo, línea y categoría, **nunca fragmentos de código**; el job no instala ni ejecuta nada del PR | El log de una ejecución no muestra el token y el merge sigue bloqueado aunque falle el envío | H2 | 2 |
| N3 | **E12**: forzar el fallo (token inválido en una prueba) y comprobar que se registra el error y el bloqueo no cambia. Pruebas unitarias del formato del mensaje, sin red | Pruebas verdes y E12 documentado | H2–H3 | 1 |

### F6 · Evidencias y documentación — los tres

| ID | Tarea | Responsable | Hito | h |
|---|---|---|---|---|
| D1 | **Diagrama de arquitectura** (§6.5): ramas, Actions, CLI y modelo, Telegram, reportes. Quien lo dibuja entrevista a los otros dos: es la forma de que entienda todo el sistema | Andrés | H3 | 2 |
| D2 | **README técnico** (§6.6): instalación, configuración y ejecución. **Cada dueño escribe la sección de su frente** (1 h cada uno); Zaith ensambla y revisa el índice | Los tres · Zaith ensambla | H3 | 1 + 3 |
| D3 | **Evidencias E01–E12** en `docs/evidencias/devsecops/`: por escenario, enlace al PR, captura de los checks, el `reporte.json` y tres líneas de «qué pasó y por qué». La escribe quien lo ejecutó | Cada ejecutor | H2–H3 | (en §9) |
| D4 | **Índice de evidencias y lista de entregables** (sección 10) | Zaith | H3 | 1 |

### Preparación

| ID | Tarea | Responsable | Hito | h |
|---|---|---|---|---|
| T01 | Crear `dev` y `test` desde `main` (con el modelo v2 mezclado, o con el `0.3.0` si el v2 no gana), plantilla de PR, tablero y tarjetas. `main` se protege aquí con los rulesets de R2 | Andrés (administra) | H0 | 2 |
| T02 | Crear el bot con BotFather y el grupo; guardar `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` en GitHub Secrets, en videollamada con Stefany | Andrés | H0 | 1 |

## 9. Escenarios (Tabla 3) y quién los ejecuta

El que ejecuta un escenario **no** construyó el frente que prueba: tiene que entenderlo para provocarlo y explicarlo.

| ID | Escenario | Frente probado | Lo ejecuta | Cómo provocarlo |
|---|---|---|---|---|
| E01 | `feature → dev` sin bloqueantes | F1, F3 | Zaith | PR con un cambio inofensivo en `servicios/` |
| E02 | `feature → dev` con bloqueantes | F1, F5 | Zaith | PR que reintroduce un caso del demo (p. ej. `shell=True`): código 1 y mensaje en Telegram |
| E03 | `feature → test` | F2 | Stefany | Abrir el PR y ver fallar `validar-ramas` |
| E04 | `feature → main` | F2 | Stefany | Ídem |
| E05 | `dev → main` | F2 | Stefany | Ídem |
| E06 | `dev → test` con controles exitosos | F3, F4 | Andrés | PR de promoción con todo en verde |
| E07 | `test → main` con controles exitosos | F3, F4 | Andrés | PR de promoción con todo en verde |
| E08 | Fallo del modelo | F1 | Zaith | PR de prueba con el `.joblib` corrupto (D5): código 2 |
| E09 | Fallo de pruebas | F4 | Andrés | PR con una prueba rota |
| E10 | Corrección y nuevo commit | F1, F3 | Zaith | Corregir E02 y hacer `push` a su rama: el pipeline se ejecuta de nuevo y pasa |
| E11 | Push directo a rama protegida | F2 | Stefany | `git push origin dev`: rechazado |
| E12 | Fallo de Telegram | F5 | Andrés | Sobre un PR con bloqueantes, invalidar el token en una prueba: error registrado y merge sigue bloqueado |

**Orden recomendado**, porque los únicos escenarios que mezclan ramas son E01, E06 y E07:
E11 → E03–E05 → E02, E08, E09 y E12 (PR que se cierran sin mezclar) → E10 → E01 → E06 → E07.
Después de E07 `main` queda distinto: si hay que repetir algo, se repite desde una rama nueva.

## 10. Entregables (§6)

| § | Entregable | Responsable | Dónde |
|---|---|---|---|
| 1 | Enlace al repositorio | Andrés | README |
| 2 | Código y archivos del modelo | Andrés (F1) | `src/vulnminer/`, `models/` |
| 3 | YAML de los workflows | Zaith (F3) | `.github/workflows/` |
| 4 | Configuración de la protección de ramas | Zaith (F2) | `.github/rulesets/` y capturas en `docs/evidencias/devsecops/` |
| 5 | Diagrama de arquitectura | Andrés | `docs/` y README |
| 6 | README con instalación, configuración y ejecución | Zaith ensambla | `README.md` |
| 7 | Reportes del modelo | Cada ejecutor | `docs/evidencias/devsecops/E##/` y artefactos de Actions |
| 8 | Evidencias de Telegram | Andrés (E12) y Zaith (E02) | `docs/evidencias/devsecops/` |
| 9 | Evidencias de los nueve escenarios | Cada ejecutor | `docs/evidencias/devsecops/E##/` |

## 11. Trampas técnicas y riesgos

**Trampas conocidas**

- Un `scikit-learn` distinto al del `.joblib` lo rompe o lo altera: fijar la versión en el workflow (`models/README.md`).
- Excepción no capturada = código 1 = «vulnerabilidades». Por eso M2 captura todo y sale con 2.
- Un workflow requerido con filtro `paths:` deja el PR en «pendiente» para siempre. No se filtra por rutas. Un job omitido
  cuenta como exitoso: por eso existe `control-de-integracion` con `if: always()`.
- Con `actions/checkout` por defecto (historial parcial), `git diff base...head` falla: usar `fetch-depth: 0`.
- Un ruleset solo deja elegir checks que ya corrieron hace poco: primero se ejecuta el workflow, luego se crea la regla.
- Si se activa todo el primer día, el equipo se bloquea a sí mismo: de ahí las fases 1 y 2. Plan B: el administrador puede
  pasar un ruleset a modo *Evaluate*, avisando antes. E11 y la defensa exigen que estén en *Active*.
- Windows local, Linux en el runner: scripts en Python, no `.sh` ni `.ps1`; el repo ya tiene `.gitattributes`.
- Telegram corta los mensajes a 4096 caracteres y, con `parse_mode` HTML, exige escapar `<`, `>` y `&`.

**Riesgos**

| Riesgo | Qué hacemos |
|---|---|
| Los falsos positivos hacen imposible E01 | M6 y la política de D2. Documentar el límite; no reentrenar el modelo en estas dos semanas |
| Alguien se atrasa o se enferma | Stand-up diario; el respaldo entra a las 24 h de bloqueo |
| Un ruleset mal puesto bloquea a todos | Fases 1 y 2, plan B de la sección anterior |
| Alguien llega a la defensa sin dominar un tema | Matriz de dominio, demos con preguntas y los tres simulacros |
| No hay tiempo | Recortar en este orden: (1) HTML y SHAP en el reporte, que no se exigen; (2) `workflow_run` separado para Telegram; (3) `post-merge.yml`; (4) pruebas de API más allá de los endpoints principales. **No se recorta:** E01–E12, los controles de la Tabla 2, el flujo de ramas ni los simulacros |
