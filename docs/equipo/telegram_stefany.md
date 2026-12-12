# F5 · Notificaciones de Stefany

`scripts/ci/notificar_telegram.py` implementa C4 con biblioteca estándar. Los diez datos del
plan se derivan del reporte C1 y del contexto de Actions. Los hallazgos son potenciales;
el mensaje no los presenta como vulnerabilidades confirmadas.

## Prueba local sin red

```bash
python -m unittest discover -s tests -p test_telegram.py -v
python scripts/ci/notificar_telegram.py --reporte docs/equipo/ejemplo_reporte_ci.json --dry-run
```

El JSON de ejemplo es **simulado** para probar el contrato; no demuestra un escaneo ni una
ejecución de Actions. En CI se usa `reportes/reporte.json` generado por F1.
El reporte legacy del modelo 0.3.0 carece de `commit`, `resultado_general` y `bloqueantes`:
se rechaza explícitamente, sin inventar una decisión de seguridad.

## Contrato con F1 y F3

- Invocación: `python scripts/ci/notificar_telegram.py --reporte reportes/reporte.json`.
- Contexto: `GITHUB_REPOSITORY`, `GITHUB_ACTOR`, `GITHUB_SHA`, `GITHUB_HEAD_REF`,
  `GITHUB_BASE_REF`, `GITHUB_REF_NAME`, `GITHUB_RUN_ID`, `GITHUB_SERVER_URL` y `GITHUB_EVENT_PATH`.
- En PR se compara `commit` con `pull_request.head.sha`, no con el SHA sintético de merge.
  F1 y F3 deben usar el mismo commit para analizar y reportar.
- En push se compara contra `GITHUB_SHA`.
- Los únicos secretos son `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`, disponibles únicamente
  en el paso de envío. El script no acepta el token como argumento ni lo imprime.
- Salidas del **notificador**: 0 enviado (o dry-run), 1 fallo de envío, 2 entrada inválida.
  Son independientes de los códigos de la CLI y nunca modifican el reporte.

Se envía texto plano sin `parse_mode`; `<`, `>` y `&` no se interpretan como HTML. Solo se
leen archivo, línea, categoría, severidad y microservicio de cada hallazgo. No se envían
fragmentos, evidencias, líneas de código, tokens explicativos ni el JSON completo.
El mensaje tiene un máximo conservador de 3900 unidades UTF-16 e incluye hasta ocho
ubicaciones; el enlace a Actions permite consultar el artefacto completo con sus permisos.

El cliente usa HTTPS, timeout de 10 s, respuesta limitada a 64 KiB y no sigue redirecciones.
No reintenta automáticamente: un timeout podría ocurrir después de que Telegram recibiera
el mensaje y repetirlo causaría duplicados. Los errores son mensajes fijos sin URL/token.

## Integración que debe revisar Zaith

El job de notificación debe obtener el script desde una revisión **confiable**, por ejemplo
el SHA de la base del PR que ya contiene F5 aprobado. No debe hacer checkout del head del
PR y luego ejecutarlo con secretos. Tampoco instala dependencias ni ejecuta servicios del PR:
solo descarga el artefacto JSON y ejecuta el script de la base con Python estándar.
En un PR de F5 la base aún no contiene el script; usar dry-run en las pruebas sin secretos
y habilitar el envío real después de integrar F5.

Después de esos pasos, el paso de envío tendrá esta configuración dentro del workflow de F3:

```yaml
- name: Notificar resultado a Telegram
  if: always()
  continue-on-error: true
  env:
    TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
    TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}
  run: python scripts/ci/notificar_telegram.py --reporte reportes/reporte.json
```

`control-de-integracion` debe conservar la decisión de los checks de seguridad y pruebas.
El job de notificación con `needs` también requiere `if: always()` para ejecutarse si falla
el análisis; la condición del paso por sí sola no habilita un job omitido. La descarga del
artefacto debe permitir continuar ante ausencia, para que el notificador registre el diagnóstico.

Si no existe `reporte.json`, la política es **no enviar un resultado a Telegram**: se registra
«análisis sin resultado disponible» en stderr y se devuelve 2, también en dry-run. No se
fabrica un reporte vacío ni se interpreta como cero vulnerabilidades. F3 debe mostrar ese
aviso en Actions y mantener bloqueado el merge cuando falte el resultado del análisis.
Un JSON corrupto o que incumpla C1 también se rechaza sin envío. Si el reporte válido
contiene `resultado_general: error`, sí se notifica ese estado por el flujo normal.

En consolas cp1252, dry-run conserva esa codificación y representa los caracteres no
compatibles mediante escapes; el envío real conserva Unicode. Los fallos de protocolo
HTTP (incluida una respuesta incompleta) se registran sin publicar la excepción ni el token.

No debe usar el éxito del envío como permiso para mezclar. El fallo de Telegram se registra
como aviso; el fallo del modelo o pruebas debe seguir bloqueando. No usar
`pull_request_target` para ejecutar código de la rama propuesta con secretos.
El grupo debe tener únicamente miembros autorizados a ver los metadatos del repositorio.

## Figura 9 y estados de seguridad

El código 1 muestra «MERGE BLOQUEADO» y prioriza las ubicaciones marcadas como
bloqueantes por F1. El código 2 indica «BLOQUEO PREVENTIVO» sin publicar detalles
del error ni interpretar la falta de medición como cero hallazgos. El código 0 solo
confirma el control de seguridad. Los demás controles de Actions deciden si se puede integrar.

En modo PR, `microservicios_modificados` indica el alcance del cambio. Se omite esa
línea si la CLI no entrega el campo. Los servicios con hallazgos se calculan por separado.
Se conserva el SHA completo para identificar el commit analizado.

## Validación en Actions

Andrés confirmó T02 y el mensaje manual. Falta comprobar el envío desde Actions (N1). Después Andrés
ejecuta E12: provocar un 401 de Telegram en un PR bloqueado y guardar el log redactado,
el reporte sin cambios y la evidencia de que el merge sigue bloqueado. No modificar ni
revocar el token compartido para probarlo: usar un valor inválido solo en esa ejecución.

Referencia: [Telegram Bot API, sendMessage](https://core.telegram.org/bots/api#sendmessage).
