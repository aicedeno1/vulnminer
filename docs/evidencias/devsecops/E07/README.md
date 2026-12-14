# E07 · Promoción test → main

- **Ejecutó:** Andrés · **Fecha y hora:** 13 de diciembre de 2026, 20:12 (UTC−5)
- **Escenario (Tabla 3):** `test → main` con controles exitosos. Frentes probados: F3 y F4.
- **PR:** [#40](https://github.com/aicedeno1/vulnminer/pull/40), mezclado por Zaith a las 20:19 · **Ejecución de Actions:** [49190185891](https://github.com/aicedeno1/vulnminer/actions/runs/49190185891)
- **Commit analizado:** `639cf64de4f83e745a0922b25140edc27bf5cf1a` (`test`; base `main` `91cb935`)
- **Commit resultante en `main`:** `3cd92ab7966815df0b6c62288c7d59154827a65d` · **Etiqueta:** `v1.0.0`
- **Pasos:** [`escenarios_andres.md`](../../../equipo/escenarios_andres.md#e07--promoción-test--main)

## Procedimiento
1. E06 mezclado (`test` en `639cf64`, con su `post-merge` en verde).
2. Ensayo local de `validacion-final` sobre un checkout limpio de `test`: escaneo completo de `servicios/` con la política, código 0, 0 bloqueantes.
3. `gh pr create --base main --head test --title "E07: promoción test → main"`, con Zaith como revisora.
4. Zaith aprobó (20:19) y lo mezcló con un commit de fusión: `main` quedó en `3cd92ab`.
5. El `post-merge` de `main` ([49190983430](https://github.com/aicedeno1/vulnminer/actions/runs/49190983430)) repitió el análisis y las pruebas y el job `version-estable` creó la etiqueta `v1.0.0` sobre ese commit.

## Resultado esperado
`validar-ramas` OK (`test → main`), `analisis-modelo` OK, `pruebas` OK con `--etapa main`, `validacion-final` OK (el origen es
`test`, el reporte del PR es exitoso y corresponde al commit, y el escaneo completo de `servicios/` sale con código 0 y
0 bloqueantes) y `control-de-integracion` OK con el merge habilitado.

## Resultado obtenido

| Check | Resultado | Esperado | Duración | Job |
|---|---|---|---|---|
| `validar-ramas` | OK (`test → main`) | OK | 6 s | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49190185891/job/151323237869) |
| `analisis-modelo` | OK, código 0 | OK, código 0 | 30 s | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49190185891/job/151323281438) |
| `notificar-telegram` | omitido | omitido | | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49190185891/job/151323485047) |
| `pruebas` | OK (`--etapa main`: 14 de Python y 5 de Node) | OK | 14 s | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49190185891/job/151323482587) |
| `validacion-final` | OK | OK | 20 s | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49190185891/job/151323578558) |
| `control-de-integracion` | OK, «Merge habilitado» | OK | 4 s | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49190185891/job/151323716734) |

Merge: ☒ habilitado ☐ bloqueado. El ruleset pidió además 1 aprobación con revisión de un code owner (Zaith).

**Análisis del PR.** [`reporte.json`](reporte.json), del artefacto `reportes`: `exitoso`, 0 bloqueantes, modo `cambios`, 109 archivos
en la lista (86 ignorados), 13 analizados y 42 fragmentos. El campo `commit` es `639cf64…`, el del PR, que es lo que verifica `validacion-final`.

**Control final.** [`reporte-final.json`](reporte-final.json), del artefacto `reportes-final`: escaneo completo de `servicios/` con
`vulnminer-politica.json`, `exitoso`, 0 bloqueantes, modo `completo`, 13 archivos analizados y 42 fragmentos. Trae los mismos 5
hallazgos potenciales sin bloqueo que se detallan en [E06](../E06/README.md#resultado-obtenido).

El paso «Procedencia» confirmó el origen (`HEAD_REF: test`) y el paso de verificación imprimió
`Reporte del PR verificado: 639cf64de4f83e745a0922b25140edc27bf5cf1a`.

**Escenario superado.**

## Versión estable
Al entrar a `main`, el job `version-estable` de `post-merge` creó la etiqueta anotada **`v1.0.0`** («Versión estable v1.0.0»)
sobre `3cd92ab`. No existía ninguna etiqueta `v*` (la anterior, `lab1-0.3.0`, no cuenta), así que el job empieza en `v1.0.0`.
Esta documentación (evidencias de E06 y E07 y filas del índice) llega a `main` con un ciclo solo de documentación
(`feature → dev → test → main`). Ese último merge crea `v1.0.1`: el job sube el último número de la mayor etiqueta, y las
etiquetas no se mueven, así que `v1.0.0` se queda en `3cd92ab`, el commit de E07.

## Qué pasó y por qué
1. `validar-ramas` acepta `test → main`: es la única combinación que admite `main`.
2. `analisis-modelo` y `pruebas` repiten los controles de la etapa; `pruebas` usa `--etapa main`, que ejecuta el mismo conjunto que `test`.
3. `validacion-final` solo corre hacia `main`: comprueba el origen, que el reporte del análisis del PR sea exitoso y del mismo commit, y escanea
   `servicios/` completo. Pasó los tres.
4. `control-de-integracion` resume los controles y habilita el merge. Zaith lo aprobó y lo mezcló; el `post-merge` de `main` salió en verde y creó la etiqueta.

## Archivos de esta carpeta
- `reporte.json`: del artefacto `reportes` del PR.
- `reporte-final.json`: del artefacto `reportes-final` (escaneo completo).
- `captura-checks.png`: resumen de la ejecución del PR #40: los cinco checks en verde, incluido `validacion-final`, y solo
  `notificar-telegram` omitido. Duración total: 1 min 25 s, con dos artefactos (`reportes` y `reportes-final`).
- `captura-control.png`: resumen del job `control-de-integracion`: destino `main`, los cuatro controles en `success` y
  «Merge habilitado».

![E07 · resumen de la ejecución del PR #40](captura-checks.png)

![E07 · control de integración: Merge habilitado](captura-control.png)
