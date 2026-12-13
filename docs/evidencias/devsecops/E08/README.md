# E08 · Fallo del modelo

- **Ejecutó:** Zaith · **Fecha y hora:**
- **Escenario (Tabla 3):** `feature → dev` con el modelo corrupto (39 bytes de texto en `vulnminer_baseline.joblib`). Frentes probados: F1.
- **PR:** pendiente · **Ejecución de Actions:** pendiente
- **Commit analizado:** pendiente
- **Pasos:** [`escenarios_zaith.md`](../../../equipo/escenarios_zaith.md#e08--fallo-del-modelo)

## Resultado esperado
`validar-ramas` OK, `analisis-modelo` rojo (código 2, `resultado_general: "error"`), `notificar-telegram` envía «BLOQUEO PREVENTIVO»
y `control-de-integracion` rojo con el merge bloqueado. El PR se cierra sin mezclar.

## Resultado obtenido
Pendiente de la ejecución.

## Qué pasó y por qué
Pendiente.

## Archivos de esta carpeta
Pendiente: `captura-checks.png`, `log-analisis.txt`, `reporte.json` y `captura-telegram.png`.
