# E03 · Rechazo de `feature/st-e03-e04-flujo` → `test`

Stefany · 13 de diciembre de 2026, 11:42:03 (UTC−5)

[PR #28](https://github.com/aicedeno1/vulnminer/pull/28) · [Ejecución de Actions](https://github.com/aicedeno1/vulnminer/actions/runs/49135714018) · [Commit de origen](https://github.com/aicedeno1/vulnminer/commit/41c6e3344c96f8493df439859b6bfc27226a11a1)

## Procedimiento y resultado esperado

Abrir el PR desde `feature/st-e03-e04-flujo` hacia `test`. Solo `dev` puede integrarse en `test`.
Se espera que falle la validación de ramas y que el control de integración bloquee la mezcla.

## Resultado obtenido

| Control | Esperado | Observado en Actions |
|---|---|---|
| `analisis-modelo` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135714018/job/151148906814) |
| `control-de-integracion` | failure | [failure](https://github.com/aicedeno1/vulnminer/actions/runs/49135714018/job/151148906483) |
| `notificar-telegram` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135714018/job/151148907184) |
| `pruebas` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135714018/job/151148907923) |
| `validacion-final` | skipped | [skipped](https://github.com/aicedeno1/vulnminer/actions/runs/49135714018/job/151148907478) |
| `validar-ramas` | failure | [failure](https://github.com/aicedeno1/vulnminer/actions/runs/49135714018/job/151148868832) |

**Escenario superado.** El flujo se detuvo antes del análisis, por lo que no se generó un reporte del modelo ni se ejecutó Telegram. Se cerró el PR sin mezclar.

## Ramas del PR #28

GitHub muestra el destino primero (`into test`) y luego el origen (`from feature/st-e03-e04-flujo`).

![PR #28 cerrado sin mezclar, de feature/st-e03-e04-flujo a test](captura-pr.png)

## Captura de GitHub Actions

![E03 · Fallos de validar-ramas y control-de-integracion](captura-checks.png)
