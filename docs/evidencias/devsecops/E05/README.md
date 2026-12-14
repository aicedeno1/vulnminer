# E05 · Rechazo de `dev` → `main`

Stefany · 13 de diciembre de 2026, 11:42:06 (UTC−5)

[PR #30](https://github.com/aicedeno1/vulnminer/pull/30) · [Ejecución de Actions](https://github.com/aicedeno1/vulnminer/actions/runs/49135720050) · [Commit de origen](https://github.com/aicedeno1/vulnminer/commit/8bceff3229bea18241c75cb79b46ce990dadafc3)

## Procedimiento y resultado esperado

Abrir el PR desde `dev` hacia `main`. Solo `test` puede integrarse en `main`.
Se espera que falle la validación de ramas y que el control de integración bloquee la mezcla.

## Resultado obtenido

| Control | Esperado | Observado en Actions |
|---|---|---|
| `analisis-modelo` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135720050/job/151148919760) |
| `control-de-integracion` | failure | [failure](https://github.com/aicedeno1/vulnminer/actions/runs/49135720050/job/151148920109) |
| `notificar-telegram` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135720050/job/151148920327) |
| `pruebas` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135720050/job/151148921146) |
| `validacion-final` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135720050/job/151148921193) |
| `validar-ramas` | failure | [failure](https://github.com/aicedeno1/vulnminer/actions/runs/49135720050/job/151148887990) |

**Escenario superado.** El flujo se detuvo antes del análisis, por lo que no se generó un reporte del modelo ni se ejecutó Telegram. Se cerró el PR sin mezclar.

## Ramas del PR #30

GitHub muestra el destino primero (`into main`) y luego el origen (`from dev`).

![PR #30 cerrado sin mezclar, de dev a main](captura-pr.png)

## Captura de GitHub Actions

![E05 · Fallos de validar-ramas y control-de-integracion](captura-checks.png)
