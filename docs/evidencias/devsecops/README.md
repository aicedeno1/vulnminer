# Evidencias DevSecOps · índice (D4)

Todas las ejecuciones son reales, en GitHub Actions del repositorio `aicedeno1/vulnminer`. Cada carpeta `E##/` tiene su
README con el PR, la ejecución, el commit analizado, la tabla de checks y «qué pasó y por qué», más el `reporte.json` del
artefacto y las capturas. Formato: [`plantilla_evidencia.md`](plantilla_evidencia.md). Pasos para repetir cada escenario:
[`escenarios_zaith.md`](../../equipo/escenarios_zaith.md) y [`escenarios_andres.md`](../../equipo/escenarios_andres.md).

## Escenarios de la Tabla 3

| ID | Escenario | Ejecutó | PR | Resultado | Evidencia |
|---|---|---|---|---|---|
| E01 | `feature → dev` sin bloqueantes | Zaith | [#35](https://github.com/aicedeno1/vulnminer/pull/35) | 5 checks OK, código 0, merge habilitado | [E01](E01/README.md) |
| E02 | `feature → dev` con bloqueantes | Zaith | [#34](https://github.com/aicedeno1/vulnminer/pull/34) | código 1 (A05:2025 alta), Telegram, merge bloqueado | [E02](E02/README.md) |
| E03 | `feature → test` | Stefany | [#28](https://github.com/aicedeno1/vulnminer/pull/28) | `validar-ramas` rojo, bloqueado | [E03](E03/README.md) |
| E04 | `feature → main` | Stefany | [#29](https://github.com/aicedeno1/vulnminer/pull/29) | `validar-ramas` rojo, bloqueado | [E04](E04/README.md) |
| E05 | `dev → main` | Stefany | [#30](https://github.com/aicedeno1/vulnminer/pull/30) | `validar-ramas` rojo, bloqueado | [E05](E05/README.md) |
| E06 | `dev → test` con controles exitosos | Andrés | [#39](https://github.com/aicedeno1/vulnminer/pull/39) | 5 checks OK, código 0, `pruebas` etapa `test`, merge habilitado | [E06](E06/README.md) |
| E07 | `test → main` con controles exitosos | Andrés | [#40](https://github.com/aicedeno1/vulnminer/pull/40) | `validacion-final` OK, merge habilitado, etiqueta `v1.0.0` | [E07](E07/README.md) |
| E08 | Fallo del modelo (código 2) | Zaith | [#27](https://github.com/aicedeno1/vulnminer/pull/27) | código 2, «BLOQUEO PREVENTIVO», merge bloqueado | [E08](E08/README.md) |
| E09 | Fallo de pruebas | Andrés | [#25](https://github.com/aicedeno1/vulnminer/pull/25) | `pruebas` rojo, merge bloqueado | [E09](E09/README.md) |
| E10 | Corrección y nuevo commit | Zaith | [#34](https://github.com/aicedeno1/vulnminer/pull/34) | nueva ejecución automática, todo verde | [E10](E10/README.md) |
| E11 | Push directo a rama protegida | Stefany | sin PR | `GH013` en `dev`, `test` y `main` | [E11](E11/README.md) |
| E12 | Fallo de Telegram | Andrés | [#33](https://github.com/aicedeno1/vulnminer/pull/33) | código 1 (A05:2025 alta), token falso: Telegram 401 sin cambiar el resultado, merge bloqueado | [E12](E12/README.md) |

Los PR de E02–E05, E08, E09 y E12 se cerraron sin mezclar (son pruebas de bloqueo). E10 corre sobre el mismo PR de E02, y
también se cerró: su cambio neto frente a `dev` es vacío. Solo E01, E06 y E07 se mezclan.

Versiones estables (job `version-estable` de `post-merge`, solo en `main`): `v1.0.0` sobre `3cd92ab`, el commit de E07, y `v1.0.1`, la
entrada a `main` de este ciclo de documentación con las evidencias de E06 y E07. Las etiquetas no se mueven.

Validación local previa de F4: [`F4-validacion-local.md`](F4-validacion-local.md).

## Entregables (§6 del enunciado)

| § | Entregable | Dónde |
|---|---|---|
| 1 | Enlace al repositorio | https://github.com/aicedeno1/vulnminer |
| 2 | Código y archivos del modelo | [`src/vulnminer/`](../../../src/vulnminer/), [`models/`](../../../models/) |
| 3 | YAML de los workflows | [`.github/workflows/`](../../../.github/workflows/) (`pipeline.yml`, `post-merge.yml`) |
| 4 | Configuración de la protección de ramas | [`.github/rulesets/ramas-protegidas.json`](../../../.github/rulesets/ramas-protegidas.json), [`.github/CODEOWNERS`](../../../.github/CODEOWNERS); rechazo en vivo en E03–E05 y E11 |
| 5 | Diagrama de arquitectura | [`docs/arquitectura/`](../../arquitectura/README.md): componentes y comunicación, y flujo de ramas con los controles de cada etapa |
| 6 | README con instalación, configuración y ejecución | [`README.md`](../../../README.md#pipeline-devsecops-proyecto-integrador-parcial-ii) |
| 7 | Reportes del modelo | `E##/reporte.json` de cada carpeta y artefactos `reportes` de cada ejecución |
| 8 | Evidencias de Telegram | [E02](E02/README.md), [E08](E08/README.md) y [E12](E12/README.md) |
| 9 | Evidencias de los escenarios | esta tabla |
