# E09 · Fallo de pruebas

- **Ejecutó:** Andrés · **Fecha y hora:** 13 de diciembre de 2026, 10:05 (UTC−5)
- **Escenario (Tabla 3):** `feature → dev` con una prueba rota. Frente probado: F4.
- **PR:** [#25](https://github.com/aicedeno1/vulnminer/pull/25), cerrado sin mezclar · **Ejecución de Actions:** [49125399564](https://github.com/aicedeno1/vulnminer/actions/runs/49125399564)
- **Commit analizado:** `4b4a3941d37ccb093baf9fe8ba3b39949b182d52`
- **Pasos:** [`escenarios_andres.md`](../../../equipo/escenarios_andres.md#e09--fallo-de-pruebas)

## Procedimiento
1. Rama `feature/an-e09-prueba-fallida` creada desde `dev` (`df64975`).
2. `git cherry-pick bb845a5`: el commit de Stefany que cambia, en `servicios/tests/test_http.py`, el total esperado de
   `test_integracion_pedido_consulta_catalogo_real` de 225 a 226. Conserva su autoría y el PR solo muestra esa línea.
3. PR hacia `dev`, titulado «E09: prueba rota deliberada (NO MEZCLAR)».

## Resultado esperado
`validar-ramas` OK, `analisis-modelo` OK (el archivo cambiado queda fuera de los servicios), `pruebas` en rojo con
`AssertionError: 225 != 226`, `control-de-integracion` en rojo y merge bloqueado.

## Resultado obtenido

| Check | Resultado | Esperado | Job |
|---|---|---|---|
| `validar-ramas` | success | success | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49125399564/job/151115894313) |
| `analisis-modelo` | success | success | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49125399564/job/151115921754) |
| `pruebas` | **failure** | failure | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49125399564/job/151116073507) |
| `validacion-final` | skipped | skipped | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49125399564/job/151116173113) |
| `control-de-integracion` | **failure** | failure | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49125399564/job/151116172328) |
| `notificar-telegram` | skipped | skipped | [ver](https://github.com/aicedeno1/vulnminer/actions/runs/49125399564/job/151116075148) |

Merge: ☐ habilitado ☒ bloqueado

Fragmento del log del job `pruebas` (etapa `dev` de `scripts/ci/pruebas.py`):

```text
Etapa dev: 10 pruebas Python
FAIL: test_integracion_pedido_consulta_catalogo_real (test_http.HttpServices.test_integracion_pedido_consulta_catalogo_real)
AssertionError: 225 != 226
Ran 10 tests in 1.137s
FAILED (failures=1)
```

**Escenario superado.**

## Qué pasó y por qué
1. El PR cambia una sola aserción de una prueba de integración. `validar-ramas` y `analisis-modelo` pasan, porque el archivo
   queda fuera de los servicios, pero `pruebas` falla con `AssertionError: 225 != 226`.
2. `control-de-integracion` falla porque un job requerido falló y publica «Merge bloqueado». `notificar-telegram` no corre:
   solo se dispara cuando falla el análisis. `validacion-final` se omite fuera de `main`.
3. GitHub deja el botón de mezcla deshabilitado, con `pruebas` y `control-de-integracion` como checks obligatorios en rojo.
   El cuadro de mezcla pide además una aprobación, porque este PR de prueba no se revisó; los dos checks bastan para
   bloquearlo. El PR se cerró sin mezclar.

## Capturas
Cuadro de mezcla del PR #25, con los dos checks obligatorios en rojo y el botón deshabilitado:

![PR #25 con merge bloqueado](captura-pr.png)

Ejecución de Actions, con los jobs en verde, en rojo y omitidos:

![E09 · resultado de la ejecución](captura-checks.png)

Resumen de `control-de-integracion` y anotaciones de error:

![E09 · control de integración y anotaciones](captura-control.png)

> Esta evidencia corresponde a una ejecución real en GitHub Actions. Las pruebas locales no la sustituyen.
