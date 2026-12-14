# E01 · Cambio inofensivo

- **Ejecutó:** Zaith · **Fecha y hora:** 13-dic-2026, 16:48 (hora de Ecuador)
- **Escenario (Tabla 3):** `feature → dev` con un comentario en `servicios/catalog/app.js`. Frentes probados: F1 y F3.
- **PR:** [#35](https://github.com/aicedeno1/vulnminer/pull/35) · **Ejecución de Actions:** [49168279818](https://github.com/aicedeno1/vulnminer/actions/runs/49168279818)
- **Commit analizado:** `a40921324f81c8052a18f2dbbd2df6997621cedc` (base `dev` `25395d2`)
- **Pasos:** [`escenarios_zaith.md`](../../../equipo/escenarios_zaith.md#e01--cambio-inofensivo)

## Resultado esperado
Los cinco checks en verde (`validacion-final` omitido fuera de `main`): `analisis-modelo` con código 0 y `bloqueantes: 0`,
`pruebas` OK con `--etapa dev` y `control-de-integracion` OK con el merge habilitado. Sin mensaje en Telegram. Se mezcla con la aprobación de Andrés.

## Resultado obtenido

| Check | Resultado | Esperado |
|---|---|---|
| `validar-ramas` | OK | OK |
| `analisis-modelo` | OK, código 0 | OK, código 0 |
| `pruebas` | OK (`--etapa dev`) | OK |
| `validacion-final` | omitido | omitido |
| `control-de-integracion` | OK, «Merge habilitado» | OK |
| `notificar-telegram` | omitido (sin mensaje) | omitido |

Merge: ☒ habilitado por los checks; el ruleset exige además 1 aprobación porque Zaith es la autora.

## Qué pasó y por qué
El análisis en modo PR revisa solo `catalog` (`microservicios_modificados: ["catalog"]`) y sale `exitoso` con 0 hallazgos:
el cambio es un comentario. Como el análisis no falla, `notificar-telegram` no corre y el grupo no recibe nada. Las pruebas de la
etapa `dev` pasan y `control-de-integracion` habilita el merge.

## Archivos de esta carpeta
- `reporte.json`: del artefacto `reportes` (`resultado_general: "exitoso"`, `bloqueantes: 0`).
- `captura-checks.png`: cuadro de mezcla del PR #35: «All checks have passed» (4 OK, 2 omitidos); lo único que bloquea es
  la aprobación que exige el ruleset (Zaith es la autora).
- `captura-telegram.png`: el grupo a las 17:25 (hora del teléfono); el último mensaje es la alerta de E02 de las 16:45, así
  que E01 (16:48) no envió nada.

![Cuadro de mezcla del PR #35](captura-checks.png)

![Grupo de Telegram sin mensaje tras E01](captura-telegram.png)
