# E12 · Fallo de Telegram

- **Ejecutó:** Andrés · **Fecha y hora:**
- **Escenario (Tabla 3):** PR con bloqueantes y token de Telegram inválido. Frente probado: F5.
- **PR:** pendiente · **Ejecución de Actions:** pendiente
- **Commit analizado:** pendiente
- **Pasos:** [`escenarios_andres.md`](../../../equipo/escenarios_andres.md#e12--fallo-de-telegram)

## Resultado esperado
`analisis-modelo` rojo (código 1, 1 bloqueante), `notificar-telegram` registra el error de envío sin cambiar el resultado, no
llega ningún mensaje al grupo y `control-de-integracion` sigue rojo con el merge bloqueado.

## Resultado obtenido
Pendiente de la ejecución.

## Qué pasó y por qué
Pendiente.

## Archivos de esta carpeta
Pendiente: log del paso con el error, captura del grupo sin mensaje nuevo, `captura-checks.png` y `reporte.json`.
