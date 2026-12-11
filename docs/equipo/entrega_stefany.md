# Entrega de Stefany · F4 y F5

Implementación iniciada el 7-dic-2026 a partir de `d04d7b7` (`main`), publicada en GitHub.
El cambio experimental `--all` se descartó por indicación de Stefany.
No se rehace el modelo: `plan_nuevo_modelo.md` lo asigna a Andrés.

## Estándar de Git

- Ramas de trabajo: `feature/st-<frente>-<tema>`, minúsculas y guiones, sin tildes.
- Rama de comprobación conjunta: `integration/st-preintegracion`.
- Escenarios: `feature/st-e02-inyeccion-comandos`, `feature/st-e09-prueba-fallida`,
  `feature/st-e10-correccion`. Las ramas negativas nunca se mezclan en ramas estables.
- Commits: `<tipo>(<alcance>): <descripción en español>`, por ejemplo
  `feat(f4): incorporar microservicios con autenticación y permisos` o
  `test(f4): verificar etapas y comunicación entre servicios`.
- `feat`, `fix`, `test`, `docs`, `chore`; alcances `f4`, `f5`, `integracion`, `escenarios`.
- Se mantiene la identidad Git configurada de Stefany; no se inventan coautores ni aprobaciones.

Las dos ramas de desarrollo partieron del mismo `main` y se reunieron en
`integration/st-preintegracion`. Las seis ramas de Stefany están publicadas; los PR
[#15 de F4](https://github.com/aicedeno1/vulnminer/pull/15) y
[#16 de F5](https://github.com/aicedeno1/vulnminer/pull/16) apuntan a `dev`.
Andrés revisa F4; Zaith revisa F5. Preintegración no sustituye el flujo protegido
`feature → dev → test → main`; las ramas negativas E02/E09 no se mezclan.

## Actualización del 11-dic

Andrés aprobó F4 y confirmó sus pruebas locales y M6: 0 bloqueantes y 5 advertencias
consideradas falsos positivos, con su CLI y política. Es el resultado comunicado en su
revisión del PR #15; no se atribuye a una ejecución propia ni a Actions.
El PR #14 ya entró a `dev`; M1/M3/M6 y el pipeline siguen su revisión independiente.

T02 completado por Andrés según su confirmación: bot `@vulnminer_ci_bot`, grupo
«Vulnminer CI», secretos `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` guardados en GitHub
y mensaje de prueba recibido. Stefany debe pasarle su usuario de Telegram para que la añada.
El mensaje manual no sustituye N1 desde Actions ni E12. No incluir el token en chats ni PR.

Docker se validó con cinco contenedores y HTTP real; evidencia en
`docs/evidencias/devsecops/F4-validacion-local.md`. Se completan los healthchecks de users,
orders y files. La diferencia entre cuota global de Flask y cuota por IP de Express se
documenta en `servicios/README.md` como limitación del laboratorio, sin cambiar la política
ya probada por Andrés.

Los nuevos commits requieren renovar la aprobación porque el ruleset descarta las
aprobaciones antiguas. No se mezcla F4 hasta que GitHub permita hacerlo.

## Qué revisar

F4: `servicios/README.md` explica endpoints, decisiones y ejecución de `scripts/ci/pruebas.py`.
El ejecutor entrega a F3 exactamente el contrato C3. Las pruebas usan secretos efímeros,
puertos libres y procesos reales; no requieren datos del modelo ni servicios externos.

Andrés ya comunicó el resultado de M6 en la revisión; su incorporación a `dev` y las
evidencias del pipeline siguen pendientes. Mantener el modelo 0.3.0 y los hallazgos visibles.

## Pendientes del equipo

Estado de preintegración (11-dic): F4, F5 y F2 de `dev` reunidos en `integration/st-preintegracion`.
Pasan 110 pruebas del repositorio y 19 de servicios. Telegram dispone de 16 pruebas sin red
y documentación en `telegram_stefany.md` (incluye las correcciones revisadas por Zaith).
Las ramas E02, E09 y E10 están publicadas sin mezclarse; E02 añade `/run` vulnerable,
E09 cambia deliberadamente el total esperado de 225 a 226, E10 retira `/run`.
No son evidencias de ejecución de GitHub: Zaith/Andrés deben usar sus cambios en los PR
de escenario y registrar la respuesta de los checks. No integrar E02 ni E09.

El escaneo preliminar del baseline encontró cuatro hallazgos en los servicios, dos potenciales
en `auth` y dos pendientes en `files`. La regla estática interpreta `token_type: "Bearer"`
como credencial. Ese escaneo usó el entorno existente con advertencia de versión de sklearn;
no se acepta como medición final de M6. Andrés comunicó después M6 con 0 bloqueantes y 5 advertencias; ver su revisión.
Docker se validó el 11-dic con cinco contenedores reales y puertos efímeros de localhost:
salud, registro/login, pedidos contra catálogo, permisos 401/403 y restricción de archivos.
Evidencia: `docs/evidencias/devsecops/F4-validacion-local.md`. Los contenedores y la red temporal
se retiraron al terminar; las imágenes quedaron en caché local.

## PR y coordinación inmediata

- [PR #15 · F4](https://github.com/aicedeno1/vulnminer/pull/15), revisor Andrés.
- [PR #16 · F5](https://github.com/aicedeno1/vulnminer/pull/16), revisor Zaith.
- El PR #14 de F1 ya está integrado en `dev`. Se respeta el orden de integración
  comunicado por Andrés: CLI → F4/F5 → pipeline → checks obligatorios → escenarios.
- No hay `pipeline.yml` en `dev`; el validador de ramas es un script, aún no un check de Actions.
- El PR #10 sigue en borrador; el integrador conserva el baseline 0.3.0.
- El conector confirma permiso de escritura, no de administración. Andrés configura secretos
  y rulesets. No se ha verificado el inventario de secretos desde esta cuenta.

### Uso de las ramas de escenario

Las tres nacieron de la preintegración del 8-dic; no incorporan el pipeline futuro. Antes de
demostrarlas, sincronizar la base de pruebas con `dev` cuando entren CLI, servicios y workflows.
No abrir ahora PR negativos sin checks: su ejecución no demostraría el bloqueo exigido.
Para E10, el commit `2a6ec5f` es la corrección de `942ec0d`: aplicar esa corrección como nuevo
commit **en la misma rama y PR de E02** para demostrar la repetición automática del pipeline.
Abrir un PR independiente de E10 no sustituye ese escenario. E09 contiene `bb845a5`, la
aserción deliberadamente incorrecta. Las ramas negativas se cierran sin mezclar.

### T02 y lo que requiere intervención humana

T02 ya fue completado por Andrés; falta que Stefany le comparta su usuario de Telegram
para entrar al grupo. Los secretos están guardados en Actions según su confirmación.
No compartir el token en mensajes, PR, evidencias ni esta documentación. Después, Zaith
conecta el job confiable de F5; se prueba N1 con envío real y Andrés ejecuta E12.
Los tests sin red no sustituyen esa evidencia.

## Pendientes para el cierre

- Confirmar el PDF del integrador (no está en este repositorio) y las decisiones del kickoff.
- F1: integrar M1/M3/M6; C1 y códigos de salida ya entraron mediante el PR #14.
- F2/F3: integrar workflows y activar checks obligatorios; ramas y protección inicial ya existen.
- Telegram: enviar a Andrés el usuario de Stefany para entrar al grupo; T02 ya está hecho.
- Prueba de envío real N1 y fallo real E12, con sus enlaces y evidencias de Actions.
- E03, E04, E05 y E11 los ejecuta Stefany cuando F2 esté configurado.
- Los PR y sus aprobaciones, evidencias remotas y simulacros no se sustituyen por pruebas locales.
