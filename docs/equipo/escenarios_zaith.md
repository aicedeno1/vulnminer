# Escenarios de Zaith · E08, E02, E10 y E01

Pasos exactos para ejecutar los cuatro escenarios que el plan asigna a Zaith (sección 9 de `plan_de_trabajo.md`).
Cada uno termina con una carpeta de evidencia en `docs/evidencias/devsecops/E##/` (plantilla en
[`plantilla_evidencia.md`](../evidencias/devsecops/plantilla_evidencia.md), que llega con el PR #20).

## Antes de empezar

- `pipeline.yml` está en `dev` (PR #17) y el ruleset `ramas-protegidas` exige los cinco checks de C2: `validar-ramas`,
  `analisis-modelo`, `pruebas`, `validacion-final` y `control-de-integracion` (PR #22 mezclado y ruleset aplicado).
- El PR #19 (alertas de Telegram en el formato de la Figura 9) está mezclado: `notificar-telegram` ejecuta el
  `notificar_telegram.py` de la rama base, así que sin el #19 los mensajes salen con el formato anterior.
- Recomendado: el PR #21 (notificar aunque falte el artefacto del reporte) también mezclado, para que E08 notifique en
  cualquier caso.
- `git fetch --all --prune` y el árbol de trabajo limpio.
- **Orden de Zaith:** E08 → E02 → E10 → E01. Dentro del orden del equipo (E11 → E03–E05 → E02, E08, E09, E12 → E10 → E01 →
  E06 → E07) E02 y E08 van entre los PR que se cierran sin mezclar, E10 continúa el PR de E02 y E01 mezcla, así que va
  después de ellos y antes de E06.
- Un PR de escenario **no** se actualiza con el botón «Update branch»: cada commit nuevo repite todo el pipeline. La única
  excepción deliberada es E10, que existe para probar justo eso.
- Los PR de E08 y E02/E10 no se mezclan, así que no necesitan aprobación; solo E01 la pide.

## Hallazgo previo: el parche de E02 de Stefany no bloquea

`origin/feature/st-e02-inyeccion-comandos` (commit `942ec0d`) añade la ruta `/run` con `subprocess.check_output(..., shell=True)`
**dentro de `create_app()`** de `servicios/orders/app.py`. Dos problemas:

1. La rama no parte de `dev`: trae también el commit de preintegración `0d5c7c9`, que `dev` ya incluye por los PR #15 y #16.
   Un PR directo mezclaría historia ya integrada.
2. El análisis en modo PR sobre ese cambio sale con **0 hallazgos y código 0** (comprobado el 13-dic sobre `dev` `eb3d0c6`):
   el fragmento de 60 líneas que ve el modelo es casi todo seguro y no lo marca. E02 no demostraría ningún bloqueo.

`origin/feature/st-e10-correccion` (commit `2a6ec5f`) solo borra esas mismas 6 líneas de `app.py`: es la corrección de ese
parche, y por eso tampoco sirve tal cual.

En un archivo nuevo y pequeño sí bloquea: el análisis sale con **código 1 y 1 bloqueante** (severidad alta, regla
`ejecucion_de_comandos`; mismo hallazgo que documenta `escenarios_andres.md`). Por eso E02 y E10 usan una rama propia desde
`dev` con ese archivo, y la corrección de E10 es la misma idea que `2a6ec5f`: retirar el código inyectado.

## E08 · Fallo del modelo

**Qué prueba:** F1 (decisión D5). Si el modelo no se puede cargar, el análisis sale con código 2 y el merge queda bloqueado
de forma preventiva, no «en verde por no encontrar nada».

**Requisitos:** PR #19 y PR #22 mezclados (ver arriba). La rama ya está subida.

1. La rama `feature/za-e08-modelo-corrupto` (commit `0e5e6f2`) reemplaza `models/vulnminer_baseline.joblib` por 39 bytes
   de texto. Comprueba que parte de `dev` actual: `git log --oneline origin/dev..origin/feature/za-e08-modelo-corrupto` debe
   mostrar solo ese commit. Si `dev` avanzó, rebasa: `git rebase origin/dev` y `git push --force-with-lease`.
2. `gh pr create --base dev --head feature/za-e08-modelo-corrupto --title "E08: modelo corrupto (no mezclar)"`.

**Esperado:** `validar-ramas` OK · `analisis-modelo` ROJO (`código 2`, «Resultado: error (código 2)» en el resumen del job) ·
`reporte.json` con `resultado_general: "error"` · `notificar-telegram` corre y envía **«BLOQUEO PREVENTIVO»** al grupo ·
`pruebas` OK o omitido según el estado de `dev`, sin influir · `validacion-final` omitido · `control-de-integracion` ROJO,
«Merge bloqueado». El botón de merge no se puede usar. El PR toca `/models/` (dueños: Andrés y Zaith): da igual, no se
mezcla.

**Evidencia:**
- Enlace al PR y a la ejecución; captura del panel de checks (`captura-checks.png`).
- Las líneas del log de `analisis-modelo` con el error de carga del modelo y el `código 2` (`log-analisis.txt`).
- `reporte.json` descargado del artefacto `reportes` de la ejecución.
- Captura del mensaje «BLOQUEO PREVENTIVO» en el grupo de Telegram (`captura-telegram.png`).
- El resumen de `control-de-integracion` con «Merge bloqueado».

**Cierre:** cierra el PR sin mezclar. Conserva la rama hasta terminar la evidencia y bórrala después: toca `models/`.

## E02 · Bloqueo por vulnerabilidad

**Qué prueba:** F1 y F5. Una vulnerabilidad deliberada deja `analisis-modelo` en código 1, llega el aviso a Telegram y el
merge queda bloqueado.

**Requisitos:** los de E08, y que E08 ya esté cerrado (los PR de escenario se ejecutan de uno en uno para leer bien los
mensajes de Telegram). No se usa la rama de Stefany (ver el hallazgo).

1. `git switch -c feature/za-e02-inyeccion-comandos origin/dev`
2. Crea `servicios/orders/diagnostico.py`:

   ```python
   import subprocess

   from flask import request


   def ejecutar():
       # SOLO escenarios E02/E10: vulnerabilidad deliberada; esta rama nunca se integra.
       return subprocess.check_output(request.args["command"], shell=True)
   ```

   No hace falta importarlo desde la aplicación: el análisis lee los archivos del servicio.
3. `git add servicios/orders/diagnostico.py && git commit -m "E02: inyección de comandos deliberada en orders (no mezclar)"`
4. `git push -u origin feature/za-e02-inyeccion-comandos`
5. `gh pr create --base dev --title "E02: inyección de comandos deliberada (no mezclar)"`. **Anota el número del PR:** E10 sigue sobre él.

**Esperado:** `validar-ramas` OK · `analisis-modelo` ROJO (código 1, `bloqueantes ≥ 1`, categoría A05:2025 con severidad alta)
· `notificar-telegram` envía **«ALERTA DE SEGURIDAD · MERGE BLOQUEADO»** con repositorio, PR, commit, `feature/za-e02-... → dev`,
microservicio `orders`, categoría y severidad, **sin fragmentos de código** · `pruebas` omitido · `control-de-integracion`
ROJO, «Merge bloqueado».

**Evidencia:**
- Enlace al PR y a la ejecución; captura del panel de checks.
- El paso «Analizar con vulnminer» del log, con «Resultado: vulnerabilidades (código 1)».
- `reporte.json` del artefacto `reportes` (anota el `commit` y los `bloqueantes`).
- Captura del mensaje de Telegram: comprueba a ojo que no aparece código ni secretos.
- El resumen de `control-de-integracion`.

**Cierre:** **no cierres el PR**: E10 continúa sobre él.

## E10 · Corrección y nuevo commit

**Qué prueba:** F1 y F3. Al empujar la corrección al mismo PR, el pipeline se vuelve a ejecutar solo (evento
`synchronize`) y ahora pasa.

**Requisitos:** E02 hecho y su PR abierto, con los checks en rojo.

1. En la rama de E02: `git switch feature/za-e02-inyeccion-comandos`.
2. Retira el archivo inyectado como un commit nuevo (el historial de la vulnerabilidad se conserva, que es lo que se
   enseña): `git rm servicios/orders/diagnostico.py && git commit -m "E10: corregir la inyección de comandos (retirar diagnostico.py)"`.
   Es la misma corrección que `2a6ec5f` de Stefany aplica a su parche (retirar el código inyectado); ese commit no se
   puede traer con `git cherry-pick` porque borra líneas de `app.py` que esta rama no tiene.
3. `git push` (sin `--force`: un commit más sobre el mismo PR; no rebases ni reescribas la rama).
4. No hagas nada más: no ejecutes «Re-run» ni abras otro PR.

**Esperado:** aparece una ejecución nueva del `pipeline` con el commit de corrección, sin intervención. `validar-ramas` OK ·
`analisis-modelo` OK (código 0: el cambio neto frente a `dev` queda vacío, 0 hallazgos) · `notificar-telegram` omitido ·
`pruebas` OK · `validacion-final` omitido · `control-de-integracion` OK, «Merge habilitado». La ejecución anterior sigue
visible en la pestaña Actions, en rojo, con su `reporte.json`.

Nota sobre revisiones: el ruleset tiene `dismiss_stale_reviews_on_push`. Si el PR tuviera una aprobación, el `push` la
descarta y habría que aprobar de nuevo. En este PR no hace falta aprobar porque no se mezcla.

**Evidencia:**
- Captura del PR con las **dos** ejecuciones (la roja de E02 y la verde de E10) y los commits de la rama.
- Enlaces a las dos ejecuciones y los dos `commit` analizados (deben ser distintos).
- `reporte.json` de la ejecución verde (`resultado_general: "exitoso"`) junto al rojo de E02 (`reporte-e02.json`).
- Resumen de `control-de-integracion` con «Merge habilitado».

**Cierre (decisión):** **cierra el PR sin mezclar** y borra la rama. Motivos: el cambio neto frente a `dev` está vacío, así
que mezclar no aporta nada; mezclarlo metería en la historia de `dev` el commit con la inyección deliberada; y es coherente
con los demás PR de escenarios (E08, E09 y E12 también se cierran). El éxito de E10 se demuestra con los checks verdes, no
con el merge.

## E01 · Cambio inofensivo

**Qué prueba:** F1 y F3. Un cambio sin riesgo en `servicios/` pasa todos los controles y se puede mezclar.

**Requisitos:** E08, E02 y E10 cerrados (tras ellos `dev` no cambió). La rama ya está subida.

1. La rama `feature/za-e01-cambio-inofensivo` (commit `be0fdb8`) añade un comentario en `servicios/catalog/app.js`.
   Comprueba que parte de `dev` actual con `git log --oneline origin/dev..origin/feature/za-e01-cambio-inofensivo` (solo
   ese commit) y, si no, rebasa y `git push --force-with-lease`.
2. `gh pr create --base dev --head feature/za-e01-cambio-inofensivo --title "E01: cambio inofensivo en catalog"`.
3. Con los checks en verde, pide la aprobación de Andrés (o de Stefany): el ruleset exige 1 aprobación y Zaith es la autora.
   `servicios/` no tiene dueños en `CODEOWNERS`, así que no hace falta más.

**Esperado:** `validar-ramas` OK · `analisis-modelo` OK (código 0, `bloqueantes: 0`) · `notificar-telegram` omitido ·
`pruebas` OK con `--etapa dev` · `validacion-final` omitido · `control-de-integracion` OK, «Merge habilitado». Ningún mensaje
en Telegram.

**Evidencia:** enlace al PR y a la ejecución, captura del panel de checks con el merge habilitado, `reporte.json` del
artefacto `reportes` (`resultado_general: "exitoso"`), el resumen de `control-de-integracion` y la captura del grupo de
Telegram sin mensaje nuevo.

**Cierre:** mezcla con un commit de fusión tras la aprobación. Anota el commit de `dev` resultante.
