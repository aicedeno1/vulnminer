# E04 · Rechazo de `feature/st-e03-e04-flujo` → `main`

Stefany · 13 de diciembre de 2026, 11:42:05 (UTC−5)

[PR #29](https://github.com/aicedeno1/vulnminer/pull/29) · [Ejecución de Actions](https://github.com/aicedeno1/vulnminer/actions/runs/49135717343) · [Commit de origen](https://github.com/aicedeno1/vulnminer/commit/41c6e3344c96f8493df439859b6bfc27226a11a1)

## Procedimiento y resultado esperado

Abrir el PR desde `feature/st-e03-e04-flujo` hacia `main`. Solo `test` puede integrarse en `main`.
Se espera que falle la validación de ramas y que el control de integración bloquee la mezcla.

## Resultado obtenido

| Control | Esperado | Observado en Actions |
|---|---|---|
| `analisis-modelo` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135717343/job/151148912385) |
| `control-de-integracion` | failure | [failure](https://github.com/aicedeno1/vulnminer/actions/runs/49135717343/job/151148912027) |
| `notificar-telegram` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135717343/job/151148912273) |
| `pruebas` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135717343/job/151148913041) |
| `validacion-final` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135717343/job/151148912675) |
| `validar-ramas` | failure | [failure](https://github.com/aicedeno1/vulnminer/actions/runs/49135717343/job/151148879308) |

**Escenario superado.** El flujo se detuvo antes del análisis, por lo que no se generó un reporte del modelo ni se ejecutó Telegram. Se cerró el PR sin mezclar.

## Ramas del PR #29

GitHub muestra el destino primero (`into main`) y luego el origen (`from feature/st-e03-e04-flujo`).

![PR #29 cerrado sin mezclar, de feature/st-e03-e04-flujo a main](captura-pr.png)

## Captura de GitHub Actions

![E04 · Fallos de validar-ramas y control-de-integracion](captura-checks.png)
