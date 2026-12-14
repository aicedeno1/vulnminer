# E10 · Corrección y nuevo commit

- **Ejecutó:** Zaith · **Fecha y hora:** 13-dic-2026, 16:45 (hora de Ecuador)
- **Escenario (Tabla 3):** corrección del PR de E02 con un commit nuevo; el pipeline se ejecuta solo otra vez. Frentes probados: F1 y F3.
- **PR:** [#34](https://github.com/aicedeno1/vulnminer/pull/34) · **Ejecuciones de Actions:** roja (E02) [49167952511](https://github.com/aicedeno1/vulnminer/actions/runs/49167952511), verde (E10) [49168092141](https://github.com/aicedeno1/vulnminer/actions/runs/49168092141)
- **Commits analizados:** E02 `e8788f7460564ba85ec3bb37ec43ab0fb7e87bb7` → E10 `9bb039a4ac69c1b6926ab5b811ce7efc64056e85`
- **Pasos:** [`escenarios_zaith.md`](../../../equipo/escenarios_zaith.md#e10--corrección-y-nuevo-commit)

## Resultado esperado
Una ejecución nueva del `pipeline` sin intervención, con otro commit que el de E02: `analisis-modelo` OK (código 0),
`pruebas` OK y `control-de-integracion` OK con el merge habilitado. La ejecución roja de E02 sigue visible. El PR se cierra sin mezclar.

## Resultado obtenido

| Check | E02 (`e8788f7`) | E10 (`9bb039a`) |
|---|---|---|
| `validar-ramas` | OK | OK |
| `analisis-modelo` | FALLA, código 1 | OK, código 0 |
| `pruebas` | omitido | OK (`--etapa dev`) |
| `validacion-final` | omitido | omitido |
| `control-de-integracion` | FALLA, «Merge bloqueado» | OK, «Merge habilitado» |
| `notificar-telegram` | mensaje enviado | omitido |

Merge: ☒ habilitado tras la corrección. El PR se cerró sin mezclar (decisión del runbook: el cambio neto frente a `dev` está
vacío y no se mete la inyección deliberada en la historia de `dev`).

## Qué pasó y por qué
El commit `9bb039a` (`git rm servicios/orders/diagnostico.py`) se empujó al mismo PR sin `--force`. El evento
`synchronize` disparó una ejecución nueva sin ninguna acción manual (75 s después de la de E02). Sin el archivo, el diff
frente a `dev` no toca ningún microservicio: el reporte sale `exitoso`, con 0 bloqueantes y `microservicios_modificados: []`.
Las pruebas de etapa pasan y el merge queda habilitado. La ejecución roja de E02 y su reporte siguen en Actions.

## Archivos de esta carpeta
- `reporte.json`: ejecución verde de E10 (`resultado_general: "exitoso"`).
- `reporte-e02.json`: ejecución roja de E02 (`resultado_general: "vulnerabilidades"`, 1 bloqueante).
- `log-analisis.txt`: paso «Analizar con vulnminer» de E10.
- `captura-pr.png`: PR #34 con los dos commits: `e8788f7` (E02) con ✗ y `9bb039a` (E10) con ✓.
- `captura-checks.png`: resumen de la ejecución de E10 (evento `synchronize`), todos los checks requeridos en verde.

![Commits del PR #34](captura-pr.png)

![Checks de E10](captura-checks.png)
