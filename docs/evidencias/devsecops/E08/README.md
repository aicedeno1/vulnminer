# E08 · Fallo del modelo

- **Ejecutó:** Zaith · **Fecha y hora:** 13-dic-2026, 10:45 (intento 1) y 16:40 (intento 2, tras mezclar #19), hora de Ecuador
- **Escenario (Tabla 3):** `feature → dev` con el modelo corrupto (39 bytes de texto en `vulnminer_baseline.joblib`). Frentes probados: F1.
- **PR:** [#27](https://github.com/aicedeno1/vulnminer/pull/27) · **Ejecución de Actions:** [49129752062](https://github.com/aicedeno1/vulnminer/actions/runs/49129752062) (intentos 1 y 2)
- **Commit analizado:** `1e1e760ace7bed89afc6023148d9e230205c6f65` (base `dev` `8bceff3`)
- **Pasos:** [`escenarios_zaith.md`](../../../equipo/escenarios_zaith.md#e08--fallo-del-modelo)

## Resultado esperado
`validar-ramas` OK, `analisis-modelo` rojo (código 2, `resultado_general: "error"`), `notificar-telegram` envía «BLOQUEO PREVENTIVO»
y `control-de-integracion` rojo con el merge bloqueado. El PR se cierra sin mezclar.

## Resultado obtenido

| Check | Resultado | Esperado |
|---|---|---|
| `validar-ramas` | OK | OK |
| `analisis-modelo` | FALLA, código 2 | FALLA, código 2 |
| `pruebas` | omitido | omitido u OK |
| `validacion-final` | omitido | omitido |
| `control-de-integracion` | FALLA, «Merge bloqueado» | FALLA |
| `notificar-telegram` | OK, «Telegram: mensaje enviado.» | envía la alerta |

Merge: ☐ habilitado ☒ bloqueado. El PR se cerró sin mezclar.

## Qué pasó y por qué
`joblib` no puede deserializar 39 bytes de texto y lanza `IndexError: pop from empty list`. La CLI lo captura como error de
ejecución: sale con código 2 y escribe un reporte con `resultado_general: "error"`, así que el merge se bloquea de forma
preventiva en vez de pasar en verde por no tener hallazgos. El intento 1 notificó con el formato anterior. Tras mezclar el #19
se relanzaron los jobs fallidos (`notificar-telegram` usa el código de `dev`), y el intento 2 envió «⚠ BLOQUEO PREVENTIVO» con
el formato de la Figura 9. La captura muestra los dos mensajes.

## Archivos de esta carpeta
- `captura-telegram.png`: los dos mensajes del grupo (10:46, formato anterior; 16:40, «BLOQUEO PREVENTIVO»).
- `log-analisis.txt`: paso «Analizar con vulnminer» del intento 2, con el error de carga y `exit code 2`.
- `reporte.json`: del artefacto `reportes` del intento 2.
- `captura-checks.png`: resumen de la ejecución (intento 2): `analisis-modelo` y `control-de-integracion` en rojo,
  `notificar-telegram` en verde, `pruebas` y `validacion-final` omitidos.

![Checks de E08](captura-checks.png)

![Mensajes de Telegram de E08](captura-telegram.png)
