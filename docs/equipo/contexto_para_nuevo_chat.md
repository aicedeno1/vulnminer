# Contexto para continuar en un chat nuevo (traspaso del 1-dic-2026)

Pensado para un chat nuevo abierto **en este mismo repo**: no hay que copiar nada, solo pedirle que lo lea (prompt al
final). No contiene datos personales ni credenciales.

**Decisión del 1-dic: no se crea ni se clona un repo nuevo.** Todo se hace en `aicedeno1/vulnminer`, sobre la rama
`modelo-v2`, porque un repo vacío obligaría a reescribir la CLI, el dataset y los scripts.

## 1. Quiénes y qué trabajos

Equipo de tres: **Andrés** (dueño del repo, administrador), **Stefany** y **Zaith**. Materia: Desarrollo de Software
Seguro, ESPE, docente Prof. Geovanny Cudco. Hay **dos trabajos encadenados**, con responsables distintos:

| | Trabajo | Quién | Fecha | Plan |
|---|---|---|---|---|
| **A** | **Modelo nuevo** (`vulnminer` v2): corregir el modelo de minería de datos del Laboratorio 1 | **Andrés, solo** | **vie 4-dic-2026** | `plan_nuevo_modelo.md` |
| **B** | **Proyecto Integrador Parcial II**: pipeline DevSecOps con GitHub Actions | **Los tres** | **entrega y defensa mar 15-dic-2026** | `plan_de_trabajo.md` y `preparacion_defensa.md` |

**Por qué el modelo lo hace una sola persona:** el integrador necesita un modelo que funcione, no que lo rehaga todo el
equipo; repartirlo añadía más coordinación (≈ 18 h) que velocidad. A Stefany y Zaith solo se les pide pasar los CSV crudos
(Zaith), revisar el PR final (Zaith) y asistir a un traspaso de 45 minutos el viernes.

**El integrador no espera al v2:** arranca con el modelo `0.3.0`, que ya funciona, y cambia con `--model` si el v2 gana la
comparación. Su calendario está en **5–15 dic** y se construye en este mismo repo. La defensa del integrador es
**individual**: cada uno defiende todo el sistema, incluido el modelo (2 de 10 puntos), y el docente puede pedir ejecutar
escenarios y modificar código en vivo.

## 2. Por qué existe esta organización

En el Laboratorio 1 casi todo lo hizo una persona (el modelo, sobre todo Zaith) y otra tuvo que defenderlo: nota baja para
todo el grupo. En el integrador la regla sigue siendo **que cada pieza la construya una persona y la entiendan las tres**
(dueño / respaldo / revisor, nadie aprueba su propio PR, los escenarios los ejecuta quien no construyó el frente,
simulacros). En el modelo se cambió a propósito: lo hace Andrés, y el traspaso del viernes cubre el conocimiento de los
otros dos.

## 3. Estado al 1-dic-2026

- **Laboratorio 1 entregado.** Repo `aicedeno1/vulnminer`. Modelo `0.3.0`: regresión logística sobre TF-IDF, 9 categorías
  evaluadas, **F1 macro 0,484 y recall 0,63** en test; CLI `vulnminer scan` con reportes JSON y HTML; 90 pruebas que pasan;
  dataset v1 de 1 919 fragmentos (`data/processed/dataset_v1.csv`).
- **Hecho en esta conversación:** solo planificación y documentos en `docs/equipo/`. **No se escribió código ni se ejecutó
  ningún workflow.** Los documentos entraron a `main` con el **PR #8** (mezclado el 1-dic por Andrés, sin revisión de
  Stefany ni Zaith). La rama `modelo-v2` sigue en GitHub como rama de trabajo del modelo.
- **Falta lo que queda de K2** (plan A): actualizar `modelo-v2` con `main`, etiqueta `lab1-0.3.0` y versiones fijas en
  `requirements.txt`.
- **Decidido el 1-dic: el integrador (B) no se adelanta.** Stefany y Zaith empiezan el 5-dic, cuando el modelo esté en el
  pipeline, porque lo necesitan para ir haciendo commits. El plan B solo cambia en que el modelo lo hace Andrés solo.

## 4. Fallos del modelo `0.3.0` (medidos en el repo)

- **Credenciales repetidas:** 11 fragmentos con el literal `hgfedcba`, todos de CodeQL, todos en train, todos A07 + API2. En
  7 de 9 categorías la mayoría de los 10 tokens de más peso salen de 1 o 2 proyectos (notebook 05).
- **Sin ejemplos propios de API:** API2 coincide con A07 en 77 de 77 fragmentos, API7 con A01 en 50 de 50, API8 con A02 en
  52 de 61. Solo API2, API4, API7 y API8 tienen etiquetas; API1, API3, API5, API6, API9 y API10 no tienen ninguna. VAmPI
  aporta 4 filas. Solo 15 fragmentos son de TypeScript.
- **Concentración por fuente:** API7 86 % CodeQL, API8 66 % KICS, API4 59 % casos controlados.
- **Generaliza poco:** en crAPI, DVNA y NodeGoat detectó 3 de 11 vulnerabilidades conocidas (2 con categoría equivocada, 6
  sin marcar); entre el 50 y el 61 % de los hallazgos externos quedan «pendientes de revisión».
- **Los hiperparámetros no eran la causa:** las diferencias entre algoritmos estaban dentro del desvío entre pliegues.

## 5. Decisiones y trampas que no se deben olvidar

**Modelo (plan A, lo hace Andrés):**
- **Núcleo de ≈ 37 h** hasta el viernes (credenciales, datos de API, hiperparámetros) y **ampliaciones ordenadas** (A1–A8)
  si hay horas: vocabulario por grupos, volumen con CrossVul y CVEfixes, API1/API3/API5 como piloto, etc.
- **Mismo repo, rama `modelo-v2`**: etiquetar `lab1-0.3.0` en `main` antes de empezar y no ejecutar
  `scripts/entrenar_modelo.py` (pisa el modelo con el `0.1.0`). El viernes se mezcla `modelo-v2` en `main` por PR, revisado
  por Zaith.
- **Los CSV crudos (CVEfixes, CrossVul) no están en la máquina de Andrés**: pedirlos a Zaith (armó el v1) o lanzar la
  descarga de CrossVul (Hugging Face, `hitoshura25/crossvul`). Sin ellos, el v2 parte de `dataset_v1.csv` y no hay
  ampliaciones de volumen.
- **No correr `scripts/evaluar_modelos.py` para reproducir la línea base**: sobrescribe `models/vulnminer_baseline.joblib`.
  El modelo nuevo se guarda aparte como `models/vulnminer_v2.joblib`.
- `normalizar_codigo` va dentro del artefacto por referencia: **crear `normalizar_codigo_v2`, no editar la función actual**.
- Credenciales: **vaciar el contenido del literal, sin marcador** (en el v1 un marcador fijo, `id_oculto`, acabó siendo el
  token más pesado).
- Partición: el **test del v1 se conserva dentro del test del v2**, para comparar con el `0.3.0` sobre el mismo test. El
  test se abre **una sola vez**.
- Casos controlados **escritos a mano** y con `autor`: el enunciado del Lab 1 dice «NO SE ACEPTAN LLM» y no está confirmado si
  valen casos escritos con ayuda de uno. **Falta escribir a la docente.**
- Mismas versiones en toda máquina o runner (scikit-learn 1.8.0, numpy 2.3.3, pandas 2.3.3); con otra versión las corridas no
  coinciden y la carga del modelo avisa.
- Fuentes **descartadas**: OWASP BenchmarkPython (GPL-3.0) y reglas de Semgrep (uso interno). **Reservados para prueba
  externa**: crAPI, NodeGoat, DVNA y PyGoat. Por verificar antes de usar: Damn Vulnerable RESTaurant (en el núcleo), DVGA,
  dvws-node, Tiredful-API y Juice Shop.

**Integrador (plan B):**
- Hoy la CLI devuelve 0 aunque haya hallazgos, y un error no capturado sale con **código 1, que el pipeline leería como
  «vulnerabilidades»**: la CLI debe capturar todo y salir con 2.
- Faltan `--changed-files`, `commit` y `resultado_general` en el reporte, una política de qué es *bloqueante*, la carpeta
  `.github/`, las ramas `dev` y `test`, el notificador de Telegram y las pruebas de los microservicios.
- Un workflow requerido no puede tener filtro `paths:`; un job omitido cuenta como exitoso (de ahí el job final
  `control-de-integracion` con `if: always()`); `actions/checkout` necesita `fetch-depth: 0` para `git diff`.
- Riesgo declarado: en un `pull_request` de una rama del mismo repo, el workflow corre con secretos antes de revisión.

## 6. Pendientes inmediatos (en este orden)

1. **Escribir a la docente** si valen casos escritos con ayuda de un LLM.
2. **K2, K3 y K4** del plan A: preparar el repo, línea base sin reentrenar y pedir los CSV crudos a Zaith.
3. Stefany y Zaith **no empiezan el integrador antes del 5-dic** (decidido). Si eso cambia, reajustar `plan_de_trabajo.md`.
4. Confirmar cuántas horas tiene Andrés: el núcleo del modelo supone ≈ 37 h hasta el viernes 4.
5. El viernes 4: traspaso del modelo (45 min) y kickoff del integrador (90 min).

## 7. Dónde está cada cosa

| Archivo | Para qué |
|---|---|
| `docs/equipo/plan_nuevo_modelo.md` | Plan A para una sola persona: diagnóstico, metas G1–G6, decisiones, calendario por día, catálogo de tareas, ampliaciones, traspaso. La versión de tres personas está en el historial de git (commit `f03abbe`) |
| `docs/equipo/plan_de_trabajo.md` | Plan B completo: frentes F1–F6, contratos C1–C4, decisiones D1–D5, calendario 5–15 dic, escenarios E01–E12, entregables |
| `docs/equipo/preparacion_defensa.md` | Defensa individual del integrador: capacidades, matriz de dominio, banco de preguntas, ejercicios, simulacros |
| `docs/GUIA_INICIO_Y_PENDIENTES_TECNICOS.md`, `docs/datos/`, `docs/modelo/`, `docs/informe/informe.md` (§5.2), `models/README.md` | Referencia técnica del Lab 1 (ya están en el repo) |
| Dos PDFs del docente, **fuera del repo** | Enunciado del Lab 1 (`Modelo_mineria_datos (2).pdf`) y del Integrador (`proyecto_integrador_segundo_parciall (1).pdf`), ambos en `Descargas` |

## 8. Cómo trabajar con Claude

- Responder en **español**.
- Informar con honestidad lo que no se hizo o no se verificó; los planes son propuestas hasta que el equipo las confirme.
- Pedir confirmación antes de commits, pushes, issues o publicar algo; no inventar fuentes ni licencias (las marcadas «por
  verificar» deben comprobarse). **Nada de coautoría de Claude en commits ni PR** (ya está en la memoria de la carpeta).

**Prompt sugerido para abrir el chat nuevo:**

> Lee `docs/equipo/contexto_para_nuevo_chat.md` y `docs/equipo/plan_nuevo_modelo.md`. Soy Andrés y voy a rehacer el modelo
> yo solo (plan de una persona). Estamos en el día 1 (martes 1-dic). Empieza por K2 (actualizar `modelo-v2` con `main`,
> etiquetar `lab1-0.3.0`, versiones fijas) y K3 (línea base sin reentrenar), y avísame de cualquier cosa del plan que no
> cuadre con el repo.
