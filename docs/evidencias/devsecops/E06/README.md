# E06 · Promoción dev → test

- **Ejecutó:** Andrés · **Fecha y hora:** 13 de diciembre de 2026, 19:35 (UTC−5)
- **Escenario (Tabla 3):** `dev → test` con controles exitosos. Frentes probados: F3 y F4.
- **PR:** [#39](https://github.com/aicedeno1/vulnminer/pull/39), mezclado por Zaith a las 20:10 · **Ejecución de Actions:** [49186050897](https://github.com/aicedeno1/vulnminer/actions/runs/49186050897)
- **Commit analizado:** `b505215a18806a63f9c434dc8d82dba0ac4a7be6` (`dev`; base `test` `91cb935`, el mismo commit que `main`)
- **Pasos:** [`escenarios_andres.md`](../../../equipo/escenarios_andres.md#e06--promoción-dev--test)

## Procedimiento
1. Ya no quedaba ningún PR de escenarios abierto: #38 (E12) fue el último que se mezcló en `dev`.
2. Ensayo local con el mismo comando del job `analisis-modelo`, sobre un checkout limpio de `dev` contra `test`: código 0, `exitoso`, 0 bloqueantes.
3. `gh pr create --base test --head dev --title "E06: promoción dev → test"`, con Zaith como revisora: el PR toca rutas de `CODEOWNERS` y yo soy el autor.
4. Zaith aprobó (20:10) y lo mezcló con un commit de fusión: `test` quedó en `639cf64`.

## Resultado esperado
`validar-ramas` OK, `analisis-modelo` OK (código 0), `pruebas` OK con `--etapa test`, `validacion-final` omitido y
`control-de-integracion` OK con el merge habilitado.

## Resultado obtenido

| Check | Resultado | Esperado | Duración | Job |
|---|---|---|---|---|
| `validar-ramas` | OK (`dev → test`) | OK | 5 s | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49186050897/job/151309845674) |
| `analisis-modelo` | OK, código 0 | OK, código 0 | 28 s | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49186050897/job/151309885801) |
| `notificar-telegram` | omitido | omitido | | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49186050897/job/151310059137) |
| `pruebas` | OK (`--etapa test`: 14 de Python y 5 de Node) | OK | 15 s | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49186050897/job/151310057332) |
| `validacion-final` | omitido | omitido (solo corre hacia `main`) | | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49186050897/job/151310166821) |
| `control-de-integracion` | OK, «Merge habilitado» | OK | 3 s | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49186050897/job/151310165277) |

Merge: ☒ habilitado ☐ bloqueado. El ruleset pidió además 1 aprobación con revisión de un code owner (Zaith).
Después de mezclar, el `post-merge` de `test` ([49189956952](https://github.com/aicedeno1/vulnminer/actions/runs/49189956952)) también salió en verde.

**Análisis.** [`reporte.json`](reporte.json), del artefacto `reportes` de la ejecución: `resultado_general: exitoso`,
`bloqueantes: 0`, modo `cambios`. La lista del PR tiene 109 archivos (todo lo que `dev` añadió desde que `test` y `main`
coincidían): 86 quedan ignorados por estar fuera de los microservicios y 13 se analizan con el modelo (42 fragmentos);
los microservicios modificados son `auth`, `catalog`, `common`, `files`, `orders` y `users`.

Hay 5 hallazgos, todos **sin bloqueo**. La política bloquea los de severidad alta en estado «potencial» que una regla estática
confirma o que el modelo da con confianza ≥ 0,70. Aquí los dos «potenciales» tienen 0,66 y 0,49 y ninguna regla los respalda, y
los otros tres están «pendientes de revisión», un estado que no bloquea. Se listan como advertencias:

| Archivo | Categorías | Confianza del modelo | Estado |
|---|---|---|---|
| `auth/app.js:10` | A04:2025 | 0,66 | potencial (requiere verificación) |
| `auth/app.js:50` | A07:2025, API2:2023 | 0,42 | pendiente de revisión |
| `common/security.py:14` | A04:2025, A07:2025, API2:2023 | 0,49 | potencial (requiere verificación) |
| `files/app.py:5` | A01:2025 | 0,67 | pendiente de revisión |
| `files/app.py:19` | A05:2025 | 0,42 | pendiente de revisión |

**Escenario superado.**

## Qué pasó y por qué
1. `validar-ramas` acepta la combinación `dev → test`: es la única que admite `test`.
2. El análisis en modo PR recorre todo lo que `dev` aporta a `test`, incluida la carpeta `servicios/`. Los 5 hallazgos son
   potenciales y no cumplen la política de bloqueo, así que el código de salida es 0 y `notificar-telegram` no corre.
3. `pruebas` ejecuta la etapa `test`: las pruebas unitarias, de integración y las HTTP completas.
4. `validacion-final` se omite porque solo se exige hacia `main`; `control-de-integracion` lo acepta como omitido y habilita el merge.

## Archivos de esta carpeta
- `reporte.json`: del artefacto `reportes` de la ejecución.
- `captura-checks.png`: resumen de la ejecución del PR #39: `validar-ramas`, `analisis-modelo`, `pruebas` y
  `control-de-integracion` en verde; `notificar-telegram` y `validacion-final` omitidos. Duración total: 59 s.
- `captura-control.png`: resumen del job `control-de-integracion`: destino `test`, los cuatro controles en `success` o
  `skipped` (aceptado) y «Merge habilitado».

![E06 · resumen de la ejecución del PR #39](captura-checks.png)

![E06 · control de integración: Merge habilitado](captura-control.png)
