# Escenarios de Andrés · E09, E12, E06 y E07

Pasos exactos para ejecutar los cuatro escenarios que el plan asigna a Andrés (sección 9 de `plan_de_trabajo.md`).
Cada uno termina con una carpeta de evidencia en `docs/evidencias/devsecops/E##/` (plantilla en
[`plantilla_evidencia.md`](../evidencias/devsecops/plantilla_evidencia.md)).

## Antes de empezar

- `pipeline.yml` está en `dev` (PR #17 mezclado) y el ruleset `ramas-protegidas` exige los cinco checks de C2:
  `validar-ramas`, `analisis-modelo`, `pruebas`, `validacion-final` y `control-de-integracion`.
- `git fetch --all --prune` y el árbol de trabajo limpio.
- **Orden:** E09 y E12 se cierran **sin mezclar**; E06 y E07 sí mezclan y van al final. Después de E07 `main` queda distinto:
  si hay que repetir algo, se repite desde una rama nueva.
- Un PR de escenario **no** se actualiza con el botón «Update branch» ni se le suben commits extra: cada commit nuevo
  repite todo el pipeline (que es lo que prueba E10).

## Hallazgo previo: el parche de E02 de Stefany no bloquea

`feature/st-e02-inyeccion-comandos` añade la ruta `/run` con `shell=True` **dentro de `create_app()`** de
`servicios/orders/app.py`. Ese fragmento tiene 48 líneas, casi todas seguras, y el modelo no lo marca: el análisis en modo
PR sale con **0 hallazgos y código 0**, así que E02 y E12 no demostrarían ningún bloqueo (comprobado el 12-dic sobre `dev`
`da7afe9`).

En un archivo nuevo y pequeño, como el caso del demo, sí bloquea: A05, confianza 0,73 a 0,76 y la regla
`ejecucion_de_comandos` lo confirma, así que el análisis sale con **código 1 y 1 bloqueante**. Usa este archivo en E02 y E12
en lugar del parche de Stefany:

```python
# servicios/orders/diagnostico.py
import subprocess

from flask import request


def ejecutar():
    # SOLO escenarios E02/E12: vulnerabilidad deliberada; esta rama nunca se integra.
    return subprocess.check_output(request.args["command"], shell=True)
```

No hace falta importarlo desde la aplicación: el análisis lee los archivos del servicio. Limitación a recordar en la defensa:
el modelo mira fragmentos de hasta 60 líneas, así que el mismo código dentro de una función grande y segura puede pasar
desapercibido.

## E09 · Fallo de pruebas

**Qué prueba:** F4. Una prueba rota en `servicios/` deja `pruebas` en rojo y el merge bloqueado.

1. `git switch -c feature/an-e09-prueba-fallida origin/dev`
2. `git cherry-pick bb845a5` (commit de Stefany: cambia el total esperado de 225 a 226 en
   `test_integracion_pedido_consulta_catalogo_real`; conserva su autoría).
3. `git push -u origin feature/an-e09-prueba-fallida`
4. Abre el PR a `dev`, con el título «E09: prueba rota deliberada (no mezclar)».

**Esperado:** `validar-ramas` OK · `analisis-modelo` OK (el archivo cambiado está fuera de los servicios) · `pruebas` ROJO
(`AssertionError: 225 != 226`) · `validacion-final` omitido · `control-de-integracion` ROJO, «Merge bloqueado». El botón de
merge no se puede usar. `notificar-telegram` no corre: solo se dispara cuando falla el análisis.

**Evidencia:** enlace al PR y a la ejecución, captura del panel de checks, las líneas del log con el fallo y el resumen de
`control-de-integracion`.

**Cierre:** cierra el PR sin mezclar. Conserva la rama hasta terminar la evidencia.

## E12 · Fallo de Telegram

**Qué prueba:** F5. Sobre un PR con bloqueantes, el envío a Telegram falla, el error queda registrado y el merge sigue
bloqueado. No se toca el secreto real: el PR sustituye el token por uno inválido en su propia copia del workflow.

1. `git switch -c feature/an-e12-fallo-telegram origin/dev`
2. Crea `servicios/orders/diagnostico.py` con el archivo de arriba.
3. En `.github/workflows/pipeline.yml`, paso «Enviar alerta», cambia solo esta línea:
   - antes: `TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}`
   - después: `TELEGRAM_BOT_TOKEN: "123456789:token-invalido-E12"`
4. Commit, `git push -u origin feature/an-e12-fallo-telegram` y PR a `dev`, «E12: token de Telegram inválido (no mezclar)».

**Esperado:** `analisis-modelo` ROJO (código 1, 1 bloqueante) · `notificar-telegram` corre, el log dice
`Telegram: Telegram devolvió HTTP 4xx. El resultado del análisis no cambia.` y el paso termina en aviso por
`continue-on-error`, sin mensaje en el grupo · `pruebas` omitido · `control-de-integracion` ROJO, «Merge bloqueado».

**Evidencia:** el log del paso con el error, captura del grupo sin mensaje nuevo, el panel de checks y el artefacto `reportes`.

**Cierre:** cierra el PR sin mezclar y borra la rama: toca `.github/`.

## E06 · Promoción dev → test

**Qué prueba:** F3 y F4. El PR de `dev` a `test` pasa todos los controles de su etapa.

1. Todos los PR de escenarios anteriores, cerrados.
2. `gh pr create --base test --head dev --title "E06: promoción dev → test"`
3. Zaith lo aprueba (toca rutas protegidas y tú eres el autor).

**Esperado:** `validar-ramas` OK (`dev → test`) · `analisis-modelo` OK (código 0: el análisis en modo PR recorre todo lo que
`dev` añadió a `test`, incluido `servicios/`, y no hay bloqueantes; en local, sobre `dev` `da7afe9`: 56 archivos en la lista,
13 analizados, 5 advertencias y 0 bloqueantes) · `pruebas` OK con `--etapa test` (las 14 pruebas de
Python y las 5 de Node) · `validacion-final` omitido · `control-de-integracion` OK, «Merge habilitado».

**Evidencia:** PR, ejecución, checks, `reporte.json` del artefacto `reportes` y el resumen de `control-de-integracion`.

**Cierre:** mezcla con un commit de fusión. `test` queda igual que `dev`.

## E07 · Promoción test → main

**Qué prueba:** F3 y F4. La única ruta a `main` y su validación final.

1. E06 mezclado.
2. `gh pr create --base main --head test --title "E07: promoción test → main"`
3. Zaith lo aprueba.

**Esperado:** `validar-ramas` OK (`test → main`) · `analisis-modelo` OK · `pruebas` OK con `--etapa main` ·
`validacion-final` OK (el origen es `test`, el reporte del PR es exitoso y corresponde al commit, y el escaneo completo de
`servicios/` con la política sale con código 0, 0 bloqueantes y 5 advertencias) · `control-de-integracion` OK.

**Evidencia:** igual que E06, más los artefactos `reportes` y `reportes-final`.

**Cierre:** mezcla. Anota el commit de `main` resultante. Si se decide registrar la versión estable con una etiqueta
(§5.6 del enunciado), va aquí.
