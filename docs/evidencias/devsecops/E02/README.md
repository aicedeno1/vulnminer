# E02 · Bloqueo por vulnerabilidad

- **Ejecutó:** Zaith · **Fecha y hora:**
- **Escenario (Tabla 3):** `feature → dev` con una inyección de comandos deliberada en `servicios/orders/`. Frentes probados: F1 y F5.
- **PR:** pendiente · **Ejecución de Actions:** pendiente
- **Commit analizado:** pendiente
- **Pasos:** [`escenarios_zaith.md`](../../../equipo/escenarios_zaith.md#e02--bloqueo-por-vulnerabilidad)

## Resultado esperado
`analisis-modelo` rojo (código 1, al menos 1 bloqueante), `notificar-telegram` envía «MERGE BLOQUEADO» sin código ni secretos y
`control-de-integracion` rojo con el merge bloqueado. El PR queda abierto: E10 continúa sobre él.

## Resultado obtenido
Pendiente de la ejecución.

## Qué pasó y por qué
Pendiente.

## Archivos de esta carpeta
Pendiente: `captura-checks.png`, `log-analisis.txt`, `reporte.json` y `captura-telegram.png`.
