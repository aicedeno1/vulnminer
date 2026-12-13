# E02 · Bloqueo por vulnerabilidad

- **Ejecutó:** Zaith · **Fecha y hora:** 13-dic-2026, 16:44 (hora de Ecuador)
- **Escenario (Tabla 3):** `feature → dev` con una inyección de comandos deliberada en `servicios/orders/`. Frentes probados: F1 y F5.
- **PR:** [#34](https://github.com/aicedeno1/vulnminer/pull/34) · **Ejecución de Actions:** [49167952511](https://github.com/aicedeno1/vulnminer/actions/runs/49167952511)
- **Commit analizado:** `e8788f7460564ba85ec3bb37ec43ab0fb7e87bb7` (base `dev` `25395d2`)
- **Pasos:** [`escenarios_zaith.md`](../../../equipo/escenarios_zaith.md#e02--bloqueo-por-vulnerabilidad)

## Resultado esperado
`analisis-modelo` rojo (código 1, al menos 1 bloqueante), `notificar-telegram` envía «MERGE BLOQUEADO» sin código ni secretos y
`control-de-integracion` rojo con el merge bloqueado. El PR queda abierto: E10 continúa sobre él.

## Resultado obtenido

| Check | Resultado | Esperado |
|---|---|---|
| `validar-ramas` | OK | OK |
| `analisis-modelo` | FALLA, código 1 | FALLA, código 1 |
| `pruebas` | omitido | omitido |
| `validacion-final` | omitido | omitido |
| `control-de-integracion` | FALLA, «Merge bloqueado» | FALLA |
| `notificar-telegram` | OK, «Telegram: mensaje enviado.» | envía la alerta |

Merge: ☐ habilitado ☒ bloqueado.

Hallazgo del `reporte.json`: `orders/diagnostico.py`, línea 8, **A05:2025** (Inyección), CWE-78/CWE-77, severidad **alta**,
confianza del modelo **0,76**, `bloqueante: true`. El indicador estático `ejecucion_de_comandos` coincide con el modelo.

## Qué pasó y por qué
El modelo clasifica el fragmento como A05:2025 con confianza 0,76 y severidad alta, que la política (`vulnminer-politica.json`) marca como bloqueante, así que el análisis
sale con código 1 y 1 bloqueante. El paso de análisis falla, `notificar-telegram` envía la alerta con metadatos (sin el
fragmento de código) y `control-de-integracion` bloquea el merge. El PR no se cerró: E10 continuó sobre él.

## Archivos de esta carpeta
- `log-analisis.txt`: paso «Analizar con vulnminer», con `exit code 1`.
- `reporte.json`: del artefacto `reportes` de la ejecución.
- `captura-telegram.png`: mensaje «ALERTA DE SEGURIDAD · MERGE BLOQUEADO» de las 16:45. Solo metadatos: archivo y línea,
  categoría y severidad, sin el fragmento de código ni secretos.
- `captura-checks.png`: resumen de la ejecución: `analisis-modelo` y `control-de-integracion` en rojo, `notificar-telegram`
  en verde, `pruebas` y `validacion-final` omitidos.

![Checks de E02](captura-checks.png)

![Alerta de Telegram de E02](captura-telegram.png)
