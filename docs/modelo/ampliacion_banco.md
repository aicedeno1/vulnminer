# Ampliación del banco de decisión por proyecto

**Estado (8-dic-2026): terminado. Con la regla fijada en desarrollo, `reservado` dio 10 de 13 y el criterio (12 de 13) no se cumple.**
Resultado en la sección «Resultado en reservado».

Por qué hace falta: con 4 proyectos vulnerables y 2 limpios independientes no se puede decir si alguna regla de decisión por
proyecto funciona ni cuál modelo es mejor ([`fiabilidad_a_b.md`](fiabilidad_a_b.md), «Decisión por proyecto»). Aun sin errores,
6 proyectos solo permiten afirmar (95 %) que se acierta más del 61 % de las veces; hacen falta del orden de 30.

El registro legible por máquina es [`data/fiabilidad/banco_decision.json`](../../data/fiabilidad/banco_decision.json): repositorio,
**commit fijado**, clase, grupo, licencia y líneas analizables de cada proyecto.

## Qué se descargó

Se clonaron **30 repositorios públicos de GitHub** (más `vulnshop`, que entró después como reemplazo) en `C:\ext\banco\<nombre>`, fuera del repositorio y cada uno en el commit fijado del
registro (comprobado: los 30 quedaron en su commit). Solo se leen: el escáner no ejecuta nada de lo descargado y no se copia código al
repositorio de vulnminer. **24 entran al banco**; los otros 6 (Java) se descargaron antes de saber que no sirven y están sin usar.

## Java queda fuera: la CLI no lo clasifica

Al contar líneas se vio que **ninguno de los 6 proyectos Java aporta una sola línea de Java al modelo**. `LENGUAJES_SIN_MODELO`
(`src/vulnminer/descubrimiento.py`) incluye `java`: la CLI descubre los `.java` pero no los clasifica, igual que el dataset v1 no tiene
Java. Es lo que explica el «0 de 7 en crAPI» de las pruebas anteriores. Proyectos fuera: `webgoat`, `java-sec-code`, `vulnerableapp`,
`spring-petclinic`, `spring-petclinic-microservices` y `ewolff-microservice` (286 MB). Se pueden borrar de `C:\ext\banco`.

*(Una versión anterior de este documento y de `fiabilidad_a_b.md` decía que la CLI analiza `.java`. No es así.)*

## Protocolo, fijado antes de escanear

1. **Los 24 proyectos y su grupo quedan fijados en el registro** (commits incluidos). El grupo sale de una regla sin intervención: dentro
   de cada clase se ordena por SHA-256 de `vulnminer-banco|<repositorio en minúsculas>` y las posiciones pares son `reservado`, las
   impares `desarrollo`. `tests/test_independencia.py` la recalcula.
2. **Independencia:** `python scripts/comprobar_independencia.py` confirma que ningún proyecto ni reserva aparece como origen en
   `dataset_v1.csv` (resultado: solo `express`, que ya está fuera). Límite: CrossVul (564 fragmentos de Python) no trae el repositorio
   de origen y no se puede comprobar.
3. **Modo de escaneo único: `--analyze-all` en todos.** Sin él, la raíz nunca es un microservicio: 18 de los 24 proyectos analizarían
   menos de 300 líneas y 11 darían 0. Elegir el modo por proyecto sería una decisión por proyecto, no una regla.
4. **Sustitución:** solo si el escáner analiza menos de 300 líneas (se decide por el conteo, sin mirar hallazgos). Se sustituye por
   una reserva de la misma clase y hereda su grupo.
5. **Desarrollo** (17 proyectos: 11 nuevos y los 6 ya vistos): se prueban las cuatro reglas y los umbrales 0,5 / 0,6 / 0,7 / 0,8 y se
   elige **una** regla con su corte. Se escribe en este documento y se confirma con un commit **antes** de abrir `reservado`.
6. **Reservado** (13 proyectos: 6 vulnerables y 7 limpios): se escanea **una sola vez** con la regla y el corte ya elegidos y se
   informa tal cual: aciertos con su intervalo de Wilson, AUC y qué proyectos fallan.
7. **Criterio de éxito, fijado ahora:** la regla se declara «decide con fiabilidad aceptable» solo si **acierta 12 de los 13**
   reservados (límite inferior del 95 % ≈ 0,67). Con menos, el resultado es «no se logra» y así se informa.

## Los 24 proyectos y sus líneas

«Líneas ahora» son las que la CLI analiza con `--analyze-all` **después de la exclusión ampliada (8-dic-2026)**, contadas sin el
modelo. Incluyen las líneas de Dockerfile y docker-compose, que el modelo también clasifica. «Antes» es el conteo con la exclusión
anterior: la ampliación quitó entre el 42 % y el 94 % de las líneas de 7 de los 11 vulnerables nuevos (jquery, bootstrap,
materialize, foundation, three.js…) y no cambió ningún limpio. Commits en el registro; los 6 ya vistos (DVNA, NodeGoat, PyGoat,
crAPI, flask, joblib) son todos `desarrollo`.

| Nombre | Repositorio | Clase | Grupo | Líneas ahora | Antes de excluir terceros | Por lenguaje (ahora) |
|---|---|---|---|---:|---:|---|
| brokencrystals | [BrightSec/brokencrystals](https://github.com/BrightSec/brokencrystals) | vulnerable | desarrollo | 12 527 | 12 584 | typescript 12 052, javascript 279, docker-compose 159, dockerfile 37 |
| django-nv | [NetSPI/django.nV](https://github.com/NetSPI/django.nV) | vulnerable | desarrollo | 818 | 11 224 | python 818 |
| dvga | [dolevf/Damn-Vulnerable-GraphQL-Application](https://github.com/dolevf/Damn-Vulnerable-GraphQL-Application) | vulnerable | desarrollo | 1 067 | 16 746 | python 1 041, dockerfile 26 |
| dvpwa | [anxolerd/dvpwa](https://github.com/anxolerd/dvpwa) | vulnerable | desarrollo | 537 | 7 734 | python 513, docker-compose 24 |
| dvws-node | [snoopysecurity/dvws-node](https://github.com/snoopysecurity/dvws-node) | vulnerable | desarrollo | 3 428 | igual | javascript 3 226, typescript 152, docker-compose 35, dockerfile 15 |
| juice-shop | [juice-shop/juice-shop](https://github.com/juice-shop/juice-shop) | vulnerable | reservado | 21 402 | 48 948 | typescript 20 918, javascript 345, docker-compose 78, dockerfile 61 |
| lets-be-bad-guys | [mpirnat/lets-be-bad-guys](https://github.com/mpirnat/lets-be-bad-guys) | vulnerable | reservado | 336 | 3 230 | python 336 |
| pixi | [DevSlop/Pixi](https://github.com/DevSlop/Pixi) | vulnerable | reservado | 1 907 | 5 176 | javascript 1 867, dockerfile 24, docker-compose 16 |
| tiredful-api | [payatu/Tiredful-API](https://github.com/payatu/Tiredful-API) | vulnerable | reservado | 662 | 4 147 | python 649, dockerfile 13 |
| vulnerable-node | [cr0hn/vulnerable-node](https://github.com/cr0hn/vulnerable-node) | vulnerable | reservado | 1 328 | 1 522 | javascript 1 248, docker-compose 58, dockerfile 22 |
| vulnshop | [nr-yolo/vulnshop](https://github.com/nr-yolo/vulnshop) | vulnerable | reservado | 2 198 | igual | javascript 2 134, docker-compose 45, dockerfile 19 |
| full-stack-fastapi-template | [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) | limpio | desarrollo | 9 178 | igual | typescript 8 032, python 1 049, docker-compose 67, dockerfile 30 |
| helmet | [helmetjs/helmet](https://github.com/helmetjs/helmet) | limpio | desarrollo | 1 061 | igual | typescript 1 061 |
| microservices-demo | [GoogleCloudPlatform/microservices-demo](https://github.com/GoogleCloudPlatform/microservices-demo) | limpio | desarrollo | 1 029 | igual | python 464, javascript 345, dockerfile 220 |
| realworld-express | [gothinkster/node-express-realworld-example-app](https://github.com/gothinkster/node-express-realworld-example-app) | limpio | desarrollo | 1 352 | igual | typescript 1 340, dockerfile 10, javascript 2 |
| realworld-flask | [gothinkster/flask-realworld-example-app](https://github.com/gothinkster/flask-realworld-example-app) | limpio | desarrollo | 713 | igual | python 713 |
| werkzeug | [pallets/werkzeug](https://github.com/pallets/werkzeug) | limpio | desarrollo | 18 603 | igual | python 18 311, javascript 292 |
| hapi | [hapijs/hapi](https://github.com/hapijs/hapi) | limpio | reservado | 4 472 | igual | javascript 4 472 |
| httpx | [encode/httpx](https://github.com/encode/httpx) | limpio | reservado | 6 550 | igual | python 6 550 |
| json-server | [typicode/json-server](https://github.com/typicode/json-server) | limpio | reservado | 738 | igual | typescript 738 |
| knex | [knex/knex](https://github.com/knex/knex) | limpio | reservado | 24 297 | igual | javascript 19 569, typescript 4 728 |
| koa | [koajs/koa](https://github.com/koajs/koa) | limpio | reservado | 934 | igual | javascript 934 |
| realworld-django | [gothinkster/django-realworld-example-app](https://github.com/gothinkster/django-realworld-example-app) | limpio | reservado | 772 | igual | python 772 |
| starlette | [Kludex/starlette](https://github.com/Kludex/starlette) | limpio | reservado | 6 605 | igual | python 6 605 |

«Limpio» = sin vulnerabilidades puestas a propósito. No prueba que no tengan ninguna. De los limpios, 6 son aplicaciones (3 de ellas
backends de ejemplo con login y CRUD) y 7 son bibliotecas; todos los vulnerables son aplicaciones.

**Reservas** (verificadas, para sustituir según el punto 4): `honojs/hono`, `aio-libs/aiohttp`, `falconry/falcon`, `tornadoweb/tornado`,
`sequelize/sequelize`, `pallets/jinja`, `expressjs/multer`, `expressjs/session` y `nestjs/typescript-starter`. **No hay reserva de
vulnerables de JavaScript o Python.**

## Cómo se elige la regla en desarrollo (escrito el 8-dic-2026 antes de escanear)

Se escanean los 17 proyectos de `desarrollo` (9 vulnerables y 8 limpios) con el 0.3.0 y el candidato A en los umbrales 0,5 / 0,6 / 0,7 /
0,8, y se miden las cuatro reglas con `scripts/decision_proyecto.py`: 2 modelos × 4 umbrales × 4 reglas = **32 combinaciones**. La
elección es mecánica (`elegir_combinacion`, con pruebas) y sin criterio de nadie:

1. Gana la combinación con mayor **exactitud balanceada al dejar un proyecto fuera** (media de la sensibilidad y la especificidad de las
   17 predicciones).
2. Empates: mayor AUC; después este orden de reglas: bloqueantes por 1000 líneas, hallazgos por 1000 líneas, cantidad de bloqueantes,
   confianza de los 5 mejores; después el modelo que ya está en la CLI (0.3.0) antes que el candidato; después el umbral más bajo.
3. El **corte** es el que `corte_optimo` calcula con los 17 proyectos de la combinación ganadora (el del medio entre los que empatan).
4. **Puerta:** si la ganadora no llega a **0,75** de exactitud balanceada al dejar uno fuera, el resultado es «ninguna regla pasa el
   desarrollo»: **no se abre `reservado`** (se guarda para un intento con mejores datos) y así se informa.
5. Con 32 combinaciones mirando 17 proyectos, la ganadora saldrá optimista: por eso su cifra de desarrollo **no se informa como
   resultado**; el resultado es solo el de `reservado`.

## Resultado en desarrollo (8-dic-2026)

Se escanearon los 11 proyectos nuevos de `desarrollo` (`scripts/banco_fiabilidad.py --registro --grupo desarrollo`, sin omitir ninguno:
los 11 clones estaban en su commit fijado), se unieron con los 6 ya vistos (`fiabilidad_hallazgos.json`, sin el demo) y se aplicó el
criterio de arriba. Detalle completo en [`decision_desarrollo.md`](decision_desarrollo.md); las listas de hallazgos de los 11 nuevos
están en `banco_desarrollo_hallazgos.json`.

**Combinación elegida: `vulnminer_v2_candidato_A` con `--threshold 0.8`, regla «bloqueantes por 1000 líneas», corte 1,012** (un proyecto con
1,012 o más bloqueantes por 1000 líneas se declara vulnerable). Pasa la puerta: 0,9375 de exactitud balanceada al dejar uno fuera (16 de
17), AUC 0,903.

| | Bloqueantes por 1000 líneas, A @ 0,8 |
|---|---|
| Vulnerables (9) | dvga 13,1 · nodegoat 7,1 · dvna 5,7 · pygoat 5,1 · dvws-node 3,8 · dvpwa 3,7 · django-nv 2,4 · crAPI 1,6 · brokencrystals 1,3 |
| Limpios (8) | **microservices-demo 5,8** · flask 0,75 · werkzeug 0,70 · fastapi-template 0,33 · joblib 0,11 · helmet, realworld-express y realworld-flask 0 |

- **Los 9 vulnerables quedan por encima del corte y 7 de los 8 limpios por debajo.** El único fallo es `microservices-demo` (5,8): 6
  bloqueantes: 5 en herramientas auxiliares (4 del `locustfile.py`, el generador de carga, y 1 de un script de `kustomize`) y 1 en
  un servicio (`shoppingassistantservice`). No se cambia la regla por esto: se anota.
- **Ninguna de las 32 combinaciones separa del todo.** En desarrollo el 0.3.0 queda lejos: solo 1 de sus 16 combinaciones pasa la puerta
  de 0,75 (la mejor, 0,764: 0.3.0 @ 0,7 con la cantidad de bloqueantes), contra 9 de 16 del candidato A, cuya mejor llega a 0,9375. Con
  17 proyectos sí se distingue un modelo del otro, a diferencia de con 6.
- **Es una cifra de desarrollo y es optimista:** salió de la mejor de 32 combinaciones mirando estos 17 proyectos (el p exacto de la
  ganadora, 0,0019, no cuenta tras 32 intentos). **No es el resultado.** El corte (1,012) queda en el hueco entre `flask` (0,75), el
  limpio más alto que queda por debajo, y `brokencrystals` (1,28), el vulnerable más bajo: a 0,27 de cada lado.
- El corte depende del tamaño: con `--analyze-all` y estas exclusiones, un proyecto grande con pocas vulnerabilidades (crAPI, 14 000
  líneas) queda cerca del límite, como ya pasaba.

**Siguiente paso, y qué queda fijado si el equipo lo confirma con un commit:** la regla es *«con `vulnminer scan <proyecto>
--analyze-all --model models/vulnminer_v2_candidato_A.joblib --threshold 0.8`, un proyecto con 1,012 o más bloqueantes por 1000 líneas
analizadas se declara vulnerable»*. `reservado` (13 proyectos: 6 vulnerables y 7 limpios) se escanea **solo con ese modelo y ese umbral** y
se informa contra el criterio de 12 de 13. No se cambia ninguna cifra de esta sección después de abrirlo.

## Resultado en reservado (8-dic-2026): el criterio NO se cumple

Con la regla fijada en el commit `e5cc8a4` (candidato A, `--threshold 0.8`, 1,012 bloqueantes por 1000 líneas) se escaneó `reservado` **una
sola vez** (`--abrir-reservado`), sin omitir ningún proyecto y sin ajustar nada. Detalle en [`decision_reservado.md`](decision_reservado.md);
las listas de hallazgos, en `banco_reservado_hallazgos.json`.

**Aciertos: 10 de 13** (exactitud 0,77; intervalo de Wilson 95 %: 0,50 a 0,92). **El criterio escrito antes de escanear era acertar 12 de 13:
no se cumple, y el resultado es «la regla no se logra con estos proyectos».**

| | Valor (bloqueantes por 1000 líneas) | Resultado |
|---|---|---|
| Vulnerables (6) | vulnerable-node 15,1 · tiredful-api 6,0 · vulnshop 5,5 · pixi 4,7 · lets-be-bad-guys 3,0 · juice-shop 1,17 | los 6 bien (sensibilidad 6/6) |
| Limpios (7) | **realworld-django 3,9 · knex 1,9 · json-server 1,36** · httpx 0,31 · starlette 0,30 · hapi 0,22 · koa 0 | 4 bien, **3 falsos positivos** (especificidad 4/7) |

- **El ranking es bueno y el corte no.** AUC 0,905: casi todos los vulnerables puntúan por encima de casi todos los limpios, pero tres limpios
  (y `juice-shop`, el vulnerable más bajo, a solo 0,16 del corte) quedan del lado equivocado de 1,012. Por tipo: aplicaciones 6 de 8 (fallan
  `realworld-django` y `json-server`), bibliotecas 4 de 5 (falla `knex`).
- **Qué hay detrás de los tres falsos positivos** (mirado después, **sin cambiar nada** y solo como pista para un próximo intento):
  - `json-server` tiene **1** bloqueante en 738 líneas: con menos de 1 000 líneas, un solo bloqueante ya supera el corte de 1,012. La
    densidad es muy ruidosa en proyectos chicos (el vulnerable `lets-be-bad-guys`, de 336 líneas, también se «acierta» con 1 bloqueante).
  - `realworld-django` tiene 3 bloqueantes (autenticación, `settings.py` y utilidades) en 772 líneas. Puede que algunos sean reales: el
    proyecto no se auditó, y «limpio» solo significa «sin vulnerabilidades puestas a propósito».
  - `knex` tiene 46 bloqueantes en 24 297 líneas, 36 de ellos A05 (inyección) en los compiladores de consultas. Es una biblioteca que
    **construye SQL por concatenación a propósito**: para este modelo es un negativo difícil.
- **Con el desarrollo**, el resultado era 16 de 17 al dejar uno fuera. La caída a 10 de 13 es lo esperable de elegir la mejor de 32
  combinaciones mirando 17 proyectos: la cifra de desarrollo era optimista, como se avisó.

**Lo que se concluye:** con esta regla y estos datos, el escáner **no decide con fiabilidad aceptable** si un proyecto tiene
vulnerabilidades. Ordena bien (AUC 0,9) y no deja pasar ninguna aplicación vulnerable a propósito (11 de 11 entre desarrollo y reservado
por encima del corte), pero da falsos positivos en proyectos chicos y en bibliotecas que generan SQL. Sirve para priorizar qué
proyecto revisar primero, no como veredicto.

**`reservado` queda gastado para esta regla.** Cualquier regla nueva (por ejemplo, exigir un mínimo de líneas o usar el conteo en vez de
la densidad, o entrenar con negativos difíciles como `knex`) necesita proyectos nuevos que no se hayan visto, elegidos y fijados antes de
escanear; ajustar el corte con estos 13 sería repetir el error que el protocolo evita.

## Qué se descartó y por qué

| Proyecto | Motivo |
|---|---|
| `expressjs/express` | **Está en el entrenamiento** (fuente `libreria`, 40 fragmentos de 5.2.1, todos en `train`). Se había usado como limpio independiente: ver la corrección en `fiabilidad_a_b.md` |
| `psf/requests` | Un fragmento suyo (`sessions.py`) está en el entrenamiento (CVEfixes, `train`) |
| Resto de la familia Express (`body-parser`, `cors`, `morgan`, `serve-static`, `compression`, `router`, `send`, `finalhandler`), `axios`, `ws`, `qs`, `node-postgres`, `undici`, `node-jsonwebtoken` | Fuente `libreria` del entrenamiento |
| Los 197 proyectos de CVEfixes (por ejemplo `fastify/fastify`, `django/django`, `Pylons/pyramid`, `jaredhanson/passport`, `TryGhost/Ghost`, `NodeBB/NodeBB`) | Están en el entrenamiento como origen de fragmentos vulnerables |
| VAmPI, Damn Vulnerable RESTaurant | VAmPI está en el entrenamiento y RESTaurant está previsto para el modelo nuevo |
| OWASP BenchmarkPython, BenchmarkJava | BenchmarkPython es GPL-3.0 y se descartó como fuente; BenchmarkJava es Java y sintético |
| Los 6 proyectos Java | La CLI no clasifica Java (ver arriba) |
| `ScaleSec/vulnado`, `microsoft/TypeScript-Node-Starter` | No existen con ese nombre (404 en la API de GitHub) |

La lista de repositorios del entrenamiento sale de `python scripts/comprobar_independencia.py`.

## Sesgos que este banco no corrige

- **Mide una versión optimista del problema.** Los «vulnerables» lo son a propósito y suelen tener nombres, comentarios y rutas que lo
  delatan (`vuln`, `insecure`, `exploit`); los «limpios» son proyectos maduros y muy revisados.
- **Los limpios son mitad bibliotecas y mitad aplicaciones; los vulnerables son todas aplicaciones.** Una regla podría estar separando
  «aplicación» de «biblioteca»: hay que informar el resultado por tipo.
- **«Limpio» no es «sin vulnerabilidades».** Koa, hapi o werkzeug han tenido CVE. Los backends RealWorld no se han auditado.
- **El escáner no ve el HTML, el EJS ni el Svelte**; el XSS en plantillas queda fuera, y varios vulnerables lo tienen (pixi, lets-be-bad-guys, django-nv).
- **Solapes de estilo con el entrenamiento que no se pueden descartar:** CrossVul no dice de qué repositorio sale cada fragmento.

## Resuelto: las librerías de terceros dentro del proyecto

En 7 de los 11 vulnerables nuevos, entre el 42 % y el 94 % de las líneas eran jquery, bootstrap, materialize, foundation o three.js,
sin minificar y fuera de `vendor/`, así que A1 no los quitaba; con la densidad por 1000 líneas como regla, la regla habría medido cuánto
jQuery trae el proyecto. **Decisión del equipo (8-dic-2026): ampliar la exclusión.** `src/vulnminer/descubrimiento.py` ahora excluye:

- **`estaticos`:** JavaScript y TypeScript dentro de carpetas `static`, `staticfiles`, `public` o `assets` (sin distinguir mayúsculas).
  Un Python o un Dockerfile en esas carpetas no se toca.
- **`libreria`:** archivos cuyo nombre es el de una librería de terceros que no suele ser código propio (`jquery*`, `materialize*`,
  `owl.carousel*`, `raphael*`, `modernizr*`, `select2*`, `datatables*`, `fullcalendar*`, `tinymce*`, `ckeditor*`, `lodash*`,
  `underscore*`), en cualquier carpeta. `bootstrap.js`, `three.js` o `angular.js` **no** se excluyen fuera de las carpetas estáticas,
  porque pueden ser el arranque de la aplicación.
- Se decide solo por nombres de carpeta y de archivo, sin mirar hallazgos. Las exclusiones anteriores (minificado, vendor, pruebas,
  migraciones, generado) van antes y no cambian; `--no-exclude` sigue analizándolo todo.
- Comprobado: **ningún archivo con una vulnerabilidad documentada** de `verdad_conocida.json` queda excluido.
- Costo: quita JavaScript propio del cliente que viva en `public/` o `assets/` (por ejemplo `public/js/app.js` en `vulnerable-node`, 132
  líneas): una vulnerabilidad de DOM en el navegador queda fuera, como ya quedaba el XSS en plantillas.
- Como cambia lo que se mide, **se repitieron las mediciones de los proyectos ya vistos** con la misma regla y el mismo modo
  (`--analyze-all` en todos): ver `fiabilidad_a_b.md` y `decision_proyecto.md`.

## Sustituir `vulnerable-flask-app` (278 líneas, mínimo 300)

El criterio dice sustituirlo y no había reserva de vulnerables de JavaScript o Python. El equipo pidió buscar otro (8-dic-2026). No se
cambia el mínimo después de ver el conteo. Con la exclusión ampliada, el siguiente más chico es `lets-be-bad-guys` (336 líneas, todo
Python), muy cerca del mínimo.

**Criterios de búsqueda, fijados antes de mirar candidatos concretos de la lista:** una aplicación web o API vulnerable a propósito según
su propio README, en Python, JavaScript o TypeScript, que no esté en el entrenamiento ni en el banco, con **al menos 600 líneas
analizables estimadas** (el doble del mínimo, para no volver a sustituir) y, entre las que cumplan, **la de más estrellas**. Las
líneas se estimaron **sin descargar**: lista de archivos y tamaños de la API de GitHub, las reglas de exclusión de la CLI por ruta y
nombre, y 38 bytes por línea. Hereda el grupo del sustituido (`reservado`). Se miraron solo metadatos públicos (temas, estrellas,
lenguaje, descripción y archivos); no se escaneó nada con el modelo.

Se buscó en GitHub por los temas `vulnerable-web-application`, `intentionally-vulnerable`, `vulnerable-app`, `vulnerable-api`,
`damn-vulnerable`, `vulnerable-application` e `insecure-by-design` en cada uno de los tres lenguajes (128 repositorios, ninguno en el
entrenamiento). Los de más estrellas:

| Repositorio | Estrellas | Resultado |
|---|---:|---|
| logicalhacking/dvhma | 273 | No: aplicación móvil híbrida, no web ni API |
| r3dshad0w7/promptme, owasp/www-project-promptme | 115 / 47 | No: laboratorio de vulnerabilidades de LLM |
| joshuajebaraj/gcp-goat | 82 | No: seguridad de infraestructura en GCP |
| sasanlabs/vulnerableapp-facade | 59 | No: es la interfaz (TypeScript); las vulnerabilidades están en el backend Java |
| ersilh0x/wildwebapps | 43 | No: colección de laboratorios con la versión vulnerable **y la corregida** del mismo código, y con `node_modules` versionados |
| **nr-yolo/vulnshop** | **32** | **Elegida:** una aplicación (backend Express y frontend React), «más de 40 vulnerabilidades» según su descripción, ≈ 2 265 líneas estimadas |
| sonuoffsec/dvap | 31 | No (y no hace falta mirar más): laboratorio de seguridad de IA, LLM y MCP |
| naryal2580/vfapi | 17 | No: ≈ 251 líneas estimadas |
| jvlsg/headpage | 12 | No: ≈ 531 líneas estimadas |

Los descartes por tipo (móvil, LLM, nube, interfaz, colección de ejercicios) se aplicaron mirando la lista de candidatos, no resultados del
modelo; el orden entre los que cumplen lo decide solo el número de estrellas. Siguiente en la fila si `vulnshop` falla:
`jozeta/owasp-lab` (3 estrellas, Flask, ≈ 8 400 líneas estimadas).

**Elegida: [nr-yolo/vulnshop](https://github.com/nr-yolo/vulnshop)**, commit `10e5bcf6bfa3d219e2877c078f89c15c08e6cc43`, rama `main`, sin
licencia declarada, ≈ 0,1 MB en GitHub, no archivada. Pasa `comprobar_independencia.py`. **Hecho (8-dic-2026, con el visto bueno del equipo):** se clonó en `C:\ext\banco\vulnshop` en ese commit y se contaron sus
líneas reales: **2 198** con `--analyze-all` (javascript 2 134, docker-compose 45, dockerfile 19; nada excluido), contra las ≈ 2 265
estimadas y el mínimo de 300. Entró al registro con el grupo `reservado` de la sustituida; `vulnerable-flask-app` quedó en `sustituidos`.

## Qué falta después

1. Que `scripts/banco_fiabilidad.py` lea este registro: hoy exige la verdad por líneas de `verdad_conocida.json` para un proyecto
   vulnerable, y aquí basta la etiqueta.
2. ~~Escanear **solo `desarrollo`**, elegir regla y corte, escribirlos aquí~~ (hecho el 8-dic-2026, regla fijada en el commit `e5cc8a4`).
3. ~~Escanear `reservado` una vez e informar contra el criterio del punto 7~~ (hecho el 8-dic-2026: **10 de 13, no se cumple**).
4. Un próximo intento necesita proyectos nuevos (ver «Resultado en reservado»).
