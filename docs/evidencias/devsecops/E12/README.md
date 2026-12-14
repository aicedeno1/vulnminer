# E12 · Fallo de Telegram

- **Ejecutó:** Andrés · **Fecha y hora:** 13 de diciembre de 2026, 16:36 (UTC−5)
- **Escenario (Tabla 3):** PR con bloqueantes y token de Telegram inválido. Frente probado: F5.
- **PR:** [#33](https://github.com/aicedeno1/vulnminer/pull/33), cerrado sin mezclar · **Ejecución de Actions:** [49167119171](https://github.com/aicedeno1/vulnminer/actions/runs/49167119171)
- **Commit analizado:** `ef724a5f4ec900d103c110ce8d6248dce78f2223`
- **Pasos:** [`escenarios_andres.md`](../../../equipo/escenarios_andres.md#e12--fallo-de-telegram)

## Procedimiento
Rama `feature/an-e12-fallo-telegram` creada desde `dev` (`1ca6378`), con dos commits:
1. `servicios/orders/diagnostico.py`: el caso del demo, `subprocess.check_output(request.args["command"], shell=True)`, en un
   archivo pequeño. Así el análisis en modo PR lo marca y bloquea; el parche de E02 de Stefany, dentro de una función de
   48 líneas, no se detecta.
2. `.github/workflows/pipeline.yml`, solo en la copia de este PR: el paso «Enviar alerta» usa el token falso
   `123456789:token-invalido-E12`. El secreto real `TELEGRAM_BOT_TOKEN` no se tocó y `TELEGRAM_CHAT_ID` sigue siendo el real.

## Resultado esperado
`analisis-modelo` en rojo (código 1, 1 bloqueante); `notificar-telegram` corre, registra el error de envío sin cambiar el
resultado del análisis y no llega ningún mensaje al grupo; `pruebas` y `validacion-final` omitidos;
`control-de-integracion` en rojo y merge bloqueado.

## Resultado obtenido

| Check | Resultado | Esperado | Job |
|---|---|---|---|
| `validar-ramas` | success | success | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49167119171/job/151249125390) |
| `analisis-modelo` | **failure** | failure | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49167119171/job/151249160077) |
| `notificar-telegram` | success (el paso de envío falló; `continue-on-error`) | success | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49167119171/job/151249304872) |
| `pruebas` | skipped | skipped | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49167119171/job/151249306308) |
| `validacion-final` | skipped | skipped | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49167119171/job/151249307101) |
| `control-de-integracion` | **failure** | failure | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49167119171/job/151249305491) |

Merge: ☐ habilitado ☒ bloqueado

**Análisis.** [`reporte.json`](reporte.json), del artefacto `reportes` de la ejecución: `resultado_general: vulnerabilidades`,
`bloqueantes: 1`, modo `cambios` (2 archivos en la lista, 1 analizado, servicio modificado `orders`). El hallazgo es
`orders/diagnostico.py:8`, categoría A05, severidad alta, confianza 0,76, confirmado por la regla `ejecucion_de_comandos`.

**Telegram.** Fragmento del log del paso «Enviar alerta»:

```text
TELEGRAM_BOT_TOKEN: 123456789:token-invalido-E12
TELEGRAM_CHAT_ID: ***
Telegram: Telegram devolvió HTTP 401. El resultado del análisis no cambia.
Error: Process completed with exit code 1.
```

El token que aparece es el falso; el chat id sale enmascarado.

**Escenario superado.**

## Qué pasó y por qué
1. El PR añade un archivo con una vulnerabilidad deliberada y `analisis-modelo` la bloquea: sale con código 1 y 1 bloqueante.
   Como falló el análisis, se ejecuta `notificar-telegram`, que intenta enviar la alerta con un token inválido.
2. Telegram responde 401. El script registra `Telegram devolvió HTTP 401. El resultado del análisis no cambia.` y sale con 1;
   el paso lleva `continue-on-error`, así que el job termina en verde y el bloqueo lo sigue decidiendo
   `control-de-integracion`, que falla con «Merge bloqueado». No se envía ningún mensaje al grupo.
3. GitHub deja el botón de mezcla deshabilitado, con `analisis-modelo` y `control-de-integracion` como checks obligatorios
   en rojo. El cuadro de mezcla pide además la revisión de un code owner, porque el PR toca `.github/`. El PR se cerró sin
   mezclar y su rama se borró.

## Capturas
Resultado de la ejecución de Actions:

![E12 · resultado de la ejecución](captura-checks.png)

Paso «Enviar alerta» del job `notificar-telegram`, con el error 401 registrado:

![E12 · log del envío fallido](captura-telegram-log.png)

Cuadro de mezcla del PR #33, con dos checks obligatorios en rojo y el botón deshabilitado:

![PR #33 con merge bloqueado](captura-pr.png)

Grupo «Vulnminer CI» tras la ejecución de E12, que terminó a las 16:37. El último mensaje del pipeline es el de las 10:46 (E08,
PR #27); no hay ninguno del PR #33 ni del commit `ef724a5`:

![Grupo de Telegram sin mensaje de E12](captura-grupo.png)

El mensaje de las 16:40, «BLOQUEO PREVENTIVO», es del PR #27 (E08): Zaith volvió a lanzar esa ejecución cuando Stefany mezcló
el PR #19 con el formato de la Figura 9. No pertenece a E12:

![Grupo de Telegram a las 16:40, con el mensaje de E08](captura-grupo-despues.png)

> Esta evidencia corresponde a una ejecución real en GitHub Actions. Las pruebas locales no la sustituyen.
