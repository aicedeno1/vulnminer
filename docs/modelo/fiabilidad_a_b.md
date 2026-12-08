# Fiabilidad del escáner: fases A y B (resultados)

Objetivo: que `vulnminer scan` sirva para decidir si un proyecto tiene vulnerabilidades, no solo que tenga buen F1 por
fragmento. Se hizo **A** (medir bien y quitar ruido, sin reentrenar) y **B** (representación del código con estructura).
No se usó `test` y no se tocó `models/vulnminer_baseline.joblib` (0.3.0). Los candidatos se entrenan con
`scripts/construir_candidato_v2.py`; el candidato A está en `models/vulnminer_v2_candidato_A.joblib` (no es el modelo por defecto).

## Qué se hizo

| Fase | Cambio | Dónde |
|---|---|---|
| A1 | La CLI excluye minificados, librerías de terceros, pruebas, migraciones y código generado (se cuentan y se informan; `--no-exclude` los analiza). **Ampliado el 8-dic-2026:** también el JavaScript y TypeScript dentro de `static/`, `public/` y `assets/` (motivo `estaticos`) y las librerías conocidas por nombre de archivo, como `jquery*` o `materialize*` (motivo `libreria`); ver `ampliacion_banco.md` | `descubrimiento.py`, `__main__.py` |
| A2 | `--analyze-all` analiza el código fuera de los microservicios (monolitos, apps sin marcador). **No es el valor por defecto**: la raíz nunca es un microservicio es una decisión del equipo y tiene prueba | `descubrimiento.py` |
| A3 | Banco de fiabilidad: recall sobre vulnerabilidades conocidas, hallazgos por 1000 líneas, pendientes y bloqueantes (política D2) | `scripts/banco_fiabilidad.py`, `data/fiabilidad/verdad_conocida.json` |
| B | `RepresentacionV2`: credenciales vaciadas, vocabulario por grupos (opcional), reglas de `reglas.py` y ≈ 60 indicadores de seguridad como columnas (con interacciones entrada → sumidero sin contraparte segura) | `representacion_v2.py` |

## B: ablación (regresión logística, mismo protocolo que `ajustar_modelo.py`)

Puntaje = media de (F1 macro de 9 categorías, F1 de «no vulnerable»). Tabla completa en
[`representacion_v2.md`](representacion_v2.md). **El desvío entre pliegues es ≈ 0,045: las diferencias de CV menores
que eso son ruido.** LOSO retira una fuente entera (CodeQL, KICS, CVEfixes, CrossVul, casos controlados, librerías).

| Configuración | CV | Val | LOSO | LOSO F1 macro |
|---|---:|---:|---:|---:|
| `v1_base` (el 0.3.0) | 0,557 | 0,528 | 0,315 | 0,073 |
| `v2_credenciales` | 0,560 | 0,510 | 0,312 | 0,072 |
| `v2_grupos3` (vocabulario de ≥ 3 grupos) | 0,530 | 0,513 | 0,303 | 0,049 |
| `v2_proyectos2` (vocabulario de ≥ 2 proyectos) | 0,536 | 0,544 | 0,305 | 0,049 |
| `v2_reglas` | 0,565 | 0,589 | 0,360 | 0,153 |
| `v2_estructura` | 0,567 | 0,556 | 0,341 | 0,126 |
| `v2_indicadores` (reglas + estructura) | 0,568 | 0,559 | 0,363 | 0,157 |
| `v2_literales3_indicadores_x3` | 0,553 | 0,576 | 0,363 | 0,157 |

- **Lo que ayuda:** los indicadores. En CV la mejora es ruido, pero en validación sube 0,03–0,06 y en LOSO el F1 macro
  se duplica (0,07 → 0,16): generalizan mejor a fuentes que el modelo no vio.
- **Lo que no ayuda:** el vocabulario por grupos empeora todo (CV −0,03, LOSO macro 0,049). Se descarta. Quitar los
  tokens de pocos proyectos quita también señal legítima de las categorías con pocos datos.
- **Selección:** criterio escrito antes de ver la segunda mitad: media de CV y LOSO. Gana `v2_indicadores` (0,466); las
  variantes con indicadores quedan dentro de ±0,01 entre sí.

## `hgfedcba`: vaciar por nombre no basta

`vaciar_credenciales` vacía `password = "…"`, pero `hgfedcba` también entra como argumento posicional
(`createHmac('sha256', 'hgfedcba')`, `basicAuth('username', 'hgfedcba')`). El candidato A (`v2_indicadores`) lo sigue
teniendo como 5.º–6.º token de A07 y API2. La opción `min_grupos_literales` (vaciar los literales de una palabra que salen
de < 3 grupos) lo elimina del vocabulario (candidato B), pero **en el banco B da más ruido que A**. Otros tokens
memorizados (`__version__`, `execute`, `msg self.xmpp.event`, `get_cluster_remote_url`) siguen en los dos.

## A3: el banco, a igual nivel de ruido

Con los umbrales por defecto el candidato dispara más en código limpio, y comparar así es injusto. El barrido sube el
umbral global de la CLI (`--threshold`, se suma a los umbrales de cada categoría). Detalle en
[`fiabilidad_barrido.md`](fiabilidad_barrido.md). «Bloqueantes» = severidad alta y estado «potencial».

| Modelo @ `--threshold` | Demo: detectadas de 12 | Hallazgos en `joblib` por 1000 líneas | Bloqueantes por 1000 líneas |
|---|---:|---:|---:|
| 0.3.0 @ 0,5 (la CLI de hoy) | 9 | 17,1 | 6,03 |
| 0.3.0 @ 0,6 | 8 | 9,5 | 1,59 |
| 0.3.0 @ 0,7 | 6 | 3,7 | 0,11 |
| 0.3.0 @ 0,8 | 5 | 0,7 | 0,11 |
| A @ 0,5 | 10 | 16,7 | 7,72 |
| A @ 0,6 | 10 | 10,6 | 3,28 |
| A @ 0,7 | 10 | 5,8 | 0,42 |
| A @ 0,8 | 10 | 1,3 | 0,11 |
| B @ 0,8 | 9 | 4,4 | 0,32 |

Con el mismo ruido en `joblib` (0,11 bloqueantes por 1000 líneas), A detecta 10 de 12 en el demo y el 0.3.0 detecta 5. La
diferencia grande no es que A encuentre más que el 0.3.0 con su umbral de hoy (10 frente a 9), sino que **A conserva sus
aciertos cuando se sube el umbral** para quitar falsos positivos, y el 0.3.0 no.

**A1 (exclusiones):** en `joblib` quitan 90 de 252 hallazgos (36 %), todos de pruebas y código incluido, pero la densidad
en el resto es la misma (16,1 → 17,1 por 1000 líneas): ayudan por volumen, no por precisión.

## Validación en proyectos externos (los que no se usaron para elegir nada)

Se repitió el banco con proyectos que no se usaron para entrenar ni para elegir el umbral: DVNA, NodeGoat, PyGoat y crAPI
(47 vulnerabilidades documentadas, `data/fiabilidad/verdad_conocida.json`) y, como código limpio, express (JavaScript) y flask
(Python) además de joblib. Umbrales fijados antes de mirar: 0,5 / 0,6 / 0,7 / 0,8. Detalle completo en
[`fiabilidad_externos.md`](fiabilidad_externos.md).

> **Corrección (7-dic-2026): express no es un corpus independiente.** El dataset v1 trae 40 fragmentos de `expressjs/express`
> 5.2.1 como código limpio (fuente `libreria`, todos en `train`), así que el modelo los vio al entrenar. Se detectó al preparar
> la ampliación del banco (`scripts/comprobar_independencia.py`). Las columnas de express de abajo se dejan por transparencia,
> pero **no valen como prueba fuera de muestra**; flask, joblib y los 4 proyectos vulnerables no están en el entrenamiento. Lo
> que dependía de express se corrigió más abajo (ruido en código limpio y «decisión por proyecto»).

**Vulnerabilidades detectadas, de 47 (excluye el demo):**

| `--threshold` | 0.3.0 | A |
|---|---:|---:|
| 0,5 | 15 | 16 |
| 0,6 | 10 | 16 |
| 0,7 | 8 | 15 |
| 0,8 | 5 | 13 |

**Bloqueantes por 1000 líneas en código limpio:**

| Modelo @ `--threshold` | express (en el entrenamiento: no vale) | flask | joblib |
|---|---:|---:|---:|
| 0.3.0 @ 0,5 (la CLI de hoy) | 29,55 | 2,84 | 6,03 |
| 0.3.0 @ 0,8 | 11,40 | 0,00 | 0,11 |
| A @ 0,5 | 15,62 | 4,48 | 7,72 |
| A @ 0,7 | 8,86 | 1,35 | 0,42 |
| A @ 0,8 | 1,27 | 0,75 | 0,11 |

**Bloqueantes por 1000 líneas en los proyectos vulnerables (A @ 0,8):** demo 72,2 · PyGoat 5,1 · NodeGoat 7,1 · DVNA 5,7 ·
crAPI 1,55. Con el 0.3.0 @ 0,5 los mismos proyectos dan 92,8 · 11,9 · 7,1 · 8,6 · 5,2. *(Cifras repetidas el 8-dic-2026 con la
exclusión ampliada de librerías de terceros y `--analyze-all` en todos los proyectos: PyGoat pasó de 3 126 a 5 523 líneas y NodeGoat de
1 404 a 1 270. Las detecciones no cambiaron: 15, 16, 13 y 5 de 47 como en las tablas de arriba.)*

- **A @ 0,8 frente a la CLI de hoy:** detecta 13 en vez de 15 (−2) y baja el ruido en código limpio de 2,84 a 0,75 (flask) y de
  6,03 a 0,11 (joblib). La cifra de express (29,55 → 1,27) no cuenta: express está en el entrenamiento.
- **Frente al 0.3.0 con el mismo umbral, A detecta más con un ruido parecido:** a 0,8 el 0.3.0 da 0,00 (flask) y 0,11 (joblib)
  y detecta 5; A da 0,75 y 0,11 y detecta 13.
- **Con el umbral por defecto A no es mejor:** 16 frente a 15 es un empate, y en Python limpio da más bloqueantes que el 0.3.0.
  La ventaja depende de subir el umbral, y el umbral 0,8 es el que se anunció como candidato en la sección anterior.
- **A @ 0,8 aguanta y el 0.3.0 no:** de 0,5 a 0,8 A pasa de 16 a 13 aciertos; el 0.3.0 de 15 a 5.
- **Decidir «este proyecto tiene vulnerabilidades» por densidad de bloqueantes:** *(corregido)* con express dentro parecía que
  solo A @ 0,8 separaba los proyectos vulnerables de los limpios, pero era porque express, al estar en el entrenamiento, daba
  un valor que no es de código nuevo. Sin él, varias combinaciones separan, incluido el 0.3.0 (ver «Decisión por proyecto»).

**Qué detecta y qué no (A @ 0,8):** inyección SQL / de comandos / de código (DVNA 01, 02, 09; NodeGoat 01; PyGoat 01, 02, 03;
crAPI 06), SSRF (PyGoat 04), criptografía débil (PyGoat 07), modo debug (PyGoat 10) y secretos JWT débiles (PyGoat 11, 12).
**No detecta casi nada de control de acceso** (BOLA, IDOR, BFLA, falta de rol, redirección abierta, falta de TLS): es una
ausencia de comprobación y no hay un patrón de texto que el modelo aprenda. **En Java no se analiza nada:** la CLI descubre los
`.java` pero no los clasifica (`LENGUAJES_SIN_MODELO`), así que las 7 vulnerabilidades Java de crAPI no se podían detectar con ningún
modelo. El recall externo es 28 % (A @ 0,8) y 34 % (A @ 0,5): ningún punto de operación es fiable para decir qué
vulnerabilidades tiene un proyecto.

**Cómo se escribió la verdad externa.** Cada vulnerabilidad sale de la documentación del proyecto (tutoriales, soluciones y
retos), y las líneas se comprobaron en el código del commit indicado. **La localización de archivo y líneas la hizo
Claude (un LLM) leyendo esa documentación y el código**, no una persona del equipo. No es un dato de entrenamiento ni se
incluye en el dataset del Lab 1, pero el enunciado prohíbe LLM en los casos escritos a mano: conviene que alguien del equipo
revise `verdad_conocida.json` antes de citarlo como medición propia.

## Decisión por proyecto: ¿se puede decir «este proyecto tiene vulnerabilidades»?

Se probó con más rigor (`scripts/decision_proyecto.py`, resultado completo en [`decision_proyecto.md`](decision_proyecto.md)).
Se resume cada proyecto en un número con una de cuatro reglas fijas (bloqueantes por 1000 líneas, cantidad de bloqueantes,
hallazgos por 1000 líneas, confianza de los 5 mejores hallazgos) y se mide con tres cosas: el **AUC** (si un vulnerable puntúa más
que un limpio, sin elegir ningún corte), el **p exacto** (cuántos repartos de etiquetas darían un AUC igual o mejor) y **dejar un
proyecto fuera** (el corte se elige con los demás y se aplica al que falta). Se usan los 4 externos vulnerables y **solo 2 limpios
(flask y joblib)**: el demo queda fuera porque lo escribió el equipo y `reglas.py` y el umbral 0,8 se hicieron mirándolo, y
**express queda fuera porque está en el entrenamiento** (ver la corrección más arriba).

| Modelo @ umbral | Regla | AUC | p exacto | ¿Los separa? | Dejar uno fuera |
|---|---|---:|---:|:---:|---:|
| 0.3.0 @ 0,5 (la CLI de hoy) | bloqueantes por 1000 líneas | 0,88 | 0,13 | no | 3/6 |
| 0.3.0 @ 0,8 | bloqueantes por 1000 líneas | 1,00 | 0,067 | sí | 6/6 |
| A @ 0,5 | bloqueantes por 1000 líneas | 0,75 | 0,27 | no | 4/6 |
| A @ 0,8 | bloqueantes por 1000 líneas | 1,00 | 0,067 | sí | 5/6 (falla crAPI) |
| A @ 0,8 | cantidad de bloqueantes | 0,88 | 0,13 | no | 3/6 |

De las 32 combinaciones (2 modelos × 4 umbrales × 4 reglas), **11 separan del todo**, 7 de ellas del 0.3.0.

- **Con la versión anterior (con express) parecía que solo A @ 0,8 separaba; era un artefacto.** Express, que el modelo vio al
  entrenar, daba un valor que no corresponde a código nuevo. Sin él, el 0.3.0 @ 0,8 separa igual de bien que A @ 0,8 (y no falla
  al dejar uno fuera). **Con 4 + 2 proyectos no se puede distinguir un modelo del otro.**
- **No hay una regla validada.** Con 4 vulnerables y 2 limpios, el p exacto mínimo posible es 1/15 (6,7 %), que es lo que sale,
  y se miraron 32 combinaciones: por azar se esperan ≈ 2 que separen del todo, y salen 11 porque las combinaciones se parecen
  entre sí (mismo modelo, umbrales vecinos). Un banco de 6 proyectos no prueba nada.
- **La separación no se debe a que encuentre las vulnerabilidades reales.** De los 63 bloqueantes de A @ 0,8 en los 4 proyectos
  vulnerables, solo 10 (16 %) son una vulnerabilidad documentada (DVNA 3 de 4, PyGoat 6 de 28, NodeGoat 1 de 9, **crAPI 0 de 22**);
  en flask y joblib los 6 son falsos positivos. La densidad refleja sobre todo qué tan «peligroso» parece el código, no que el
  modelo haya dado con el fallo. Con el 0.3.0 @ 0,5 son 10 de 154 (6 %).
- **Un veredicto «proyecto limpio» sería engañoso.** Con 28 % de recall, que no salgan bloqueantes no dice que el proyecto esté
  libre de vulnerabilidades. La CLI **no** emite un veredicto por proyecto, y con esta evidencia no debería.
- **Cuántos proyectos hacen falta.** Aun sin ningún error, 6 proyectos solo permiten afirmar (95 %) que se acierta más del 61 %
  de las veces; con 30 sin errores, más del 89 %. Un banco para decidir necesita del orden de 30 proyectos (15 y 15),
  **elegidos y fijados antes de escanear** y partidos en un grupo para elegir la regla y el corte y otro, que no se toca, para
  informar el resultado. La lista propuesta está en [`ampliacion_banco.md`](ampliacion_banco.md).

**Actualización (8-dic-2026): con 17 proyectos de desarrollo ya se distingue un modelo del otro.** Se ampliaron los proyectos a 9
vulnerables y 8 limpios (`ampliacion_banco.md`, `decision_desarrollo.md`). Ninguna de las 32 combinaciones separa del todo, pero la mejor
(candidato A @ 0,8 con bloqueantes por 1000 líneas, corte 1,012) acierta 16 de 17 al dejar uno fuera (exactitud balanceada 0,9375, AUC
0,90) y el 0.3.0 llega como mucho a 0,764. **Es una cifra de desarrollo, la mejor de 32 mirando los mismos proyectos: no es el
resultado.** El resultado será el de 13 proyectos reservados, y solo si la regla se confirma antes con un commit. Lo de arriba (6 proyectos, sin
conclusión) se deja como estaba: era lo que se podía decir entonces.

**Resultado en los 13 reservados (8-dic-2026): 10 de 13, el criterio (12 de 13) no se cumple.** Con la regla fijada en el commit `e5cc8a4`
(candidato A @ 0,8, 1,012 bloqueantes por 1000 líneas) y un solo escaneo: los 6 vulnerables bien y 3 de los 7 limpios mal (`realworld-django`,
`knex` y `json-server`); exactitud 0,77 (Wilson 95 %: 0,50 a 0,92), AUC 0,905. **El escáner no decide con fiabilidad aceptable si un proyecto
tiene vulnerabilidades**; sirve para ordenar qué revisar primero. Detalle y lectura en [`ampliacion_banco.md`](ampliacion_banco.md) y
[`decision_reservado.md`](decision_reservado.md).

## Límites, para leerlo con cuidado

- **El demo ya no es una prueba limpia.** `reglas.py` se escribió mirando ese demo. Frente al 0.3.0, A suma solo `demo-12`
  (secreto JWT escrito en el código), que recupera con el indicador `est_credencial_literal`, de la misma familia que la regla
  `credencial_en_codigo`. Sigue sin detectar `demo-11` (Dockerfile sin `USER`) y `demo-10` (objeto sin autorización, API1). Una
  primera versión de los indicadores, sin interacciones, sí detectaba `demo-11`; no se conservó. Es una ventaja de diseño, no
  evidencia de generalización.
- **A @ 0,8 no detecta más que A @ 0,5, solo mantiene sus 10 aciertos con menos ruido** (`demo-10` ya no sale como categoría
  equivocada, sale sin hallazgo). El 0.3.0, en cambio, pierde casi la mitad de sus aciertos al subir el umbral.
- **El banco sigue siendo chico:** 5 proyectos vulnerables y 2 corpus limpios independientes (flask y joblib; express está en el
  entrenamiento). crAPI es en su mayoría Java, que la CLI no clasifica: su recall mide solo la parte en Python y JavaScript.
- **Java queda fuera del escáner:** la CLI descubre los `.java` pero no los clasifica (`LENGUAJES_SIN_MODELO`), y el dataset v1 no
  tiene ni un fragmento de Java (solo JavaScript 981, Python 855, Dockerfile 39, docker-compose 29 y TypeScript 15). Si el escáner debe
  cubrir el proyecto de la docente (Java), hace falta un modelo con datos de Java.
- **CrossVul (564 fragmentos de Python) no dice de qué repositorio sale cada uno**: no se puede descartar que algún proyecto de
  Python del banco esté ahí (`scripts/comprobar_independencia.py` solo comprueba las fuentes que traen repositorio).
- **El umbral 0,8 se había elegido mirando el demo y joblib**; la sección de proyectos externos es su prueba fuera de
  muestra, y se sostiene en lo importante (ruido y separación de proyectos), pero cualquier umbral que se elija ahora mirando
  esa misma tabla ya sería optimista.
- **DVNA, NodeGoat, PyGoat y crAPI ya se habían escaneado en las pruebas externas del equipo**
  (`docs/evidencias/pruebas_externas/`), así que `reglas.py` pudo escribirse con ellos a la vista.
- Con las reglas como columnas del modelo, «una regla coincide con el modelo» deja de ser una confirmación independiente:
  el estado «potencial» / «pendiente» hay que revisarlo antes de usarlo como política de bloqueo.
- No se evaluó en `test` ni se tocó `models/`.

## Reproducir

```powershell
python scripts/experimentar_representacion.py            # ≈ 12 min; escribe representacion_v2.{json,md}
python scripts/construir_candidato_v2.py --config v2_indicadores --salida C:\ruta\candidato_A.joblib
python scripts/banco_fiabilidad.py --modelo models/vulnminer_baseline.joblib --modelo C:\ruta\candidato_A.joblib `
    --limpio <carpeta de código limpio> --threshold 0.5 --threshold 0.7 --threshold 0.8
```

Proyectos externos: clonar cada uno **fuera del repositorio**, en una carpeta propia, en el commit de `verdad_conocida.json`
(`git clone --filter=blob:none --no-checkout <url> <carpeta>` y luego `git checkout <commit>`), tratarlo como código no
confiable (el escáner solo lo lee) y pasar la ruta con `--proyecto`:

```powershell
python scripts/banco_fiabilidad.py --modelo models/vulnminer_baseline.joblib --modelo C:\ruta\candidato_A.joblib `
    --proyecto dvna=C:\ext\dvna --proyecto nodegoat=C:\ext\nodegoat --proyecto pygoat=C:\ext\pygoat --proyecto crapi=C:\ext\crapi `
    --limpio C:\ext\flask --threshold 0.5 --threshold 0.8
```

Para la decisión por proyecto, `--hallazgos` guarda la lista compacta de hallazgos y `decision_proyecto.py` la analiza sin volver a
escanear (`fiabilidad_hallazgos.json` es esa salida, sin código ni rutas locales; el 0.3.0 y A se midieron con los `.joblib` de
`models/`):

```powershell
python scripts/banco_fiabilidad.py --modelo models/vulnminer_baseline.joblib --modelo models/vulnminer_v2_candidato_A.joblib `
    --proyecto dvna=C:\ext\dvna --proyecto nodegoat=C:\ext\nodegoat --proyecto pygoat=C:\ext\pygoat --proyecto crapi=C:\ext\crapi `
    --limpio C:\ext\flask --limpio C:\ruta\site-packages\joblib `
    --threshold 0.5 --threshold 0.6 --threshold 0.7 --threshold 0.8 --hallazgos --analizar-todo --salida C:\ruta\banco
python scripts/decision_proyecto.py --banco docs/modelo/fiabilidad_hallazgos.json --sin demo_microservices `
    --salida docs/modelo/decision_proyecto
```

`fiabilidad_hallazgos.json` es la corrida del 8-dic-2026: exclusión ampliada de librerías de terceros, `--analizar-todo` en todos los
proyectos y **sin express** (está en el entrenamiento). `fiabilidad_externos.{json,md}` son la corrida anterior, con express y sin la
exclusión ampliada; se dejan por transparencia. Antes de usar un proyecto como prueba fuera de muestra:
`python scripts/comprobar_independencia.py`.

Usar las versiones de `requirements.txt` (scikit-learn 1.8.0): un `.joblib` solo es fiable con la misma versión.
