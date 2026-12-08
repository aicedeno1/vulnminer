# Entrega de Stefany · F4 y F5

Trabajo local iniciado el 7-dic-2026 a partir de `d04d7b7` (`main`).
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

Aquí todavía no existía `dev`. Por ello las dos ramas de desarrollo parten del mismo `main`
y se reúnen localmente en `integration/st-preintegracion`. Esta rama no sustituye a `dev` ni
autoriza saltarse el flujo `feature → dev → test → main`. Cuando Andrés cree `dev`, los PR de
cada frente deben dirigirse a ella. Andrés revisa F4; Zaith revisa F5. No se hizo push ni merge
en ramas compartidas, ni se configuraron rulesets, secretos o notificaciones reales.

## Qué revisar

F4: `servicios/README.md` explica endpoints, decisiones y ejecución de `scripts/ci/pruebas.py`.
El ejecutor entrega a F3 exactamente el contrato C3. Las pruebas usan secretos efímeros,
puertos libres y procesos reales; no requieren datos del modelo ni servicios externos.

Para cerrar S1/M6 hace falta el escaneo con la política que construye Andrés. No se debe
modificar el código para engañar al clasificador, omitir hallazgos o bajar umbrales sin análisis.
F1 también debe decidir cómo analizar `servicios/common/` y los Dockerfiles compartidos:
el descubridor actual no los atribuye a los cinco servicios.

## Pendientes del equipo

Estado local de preintegración (8-dic): F4 y F5 reunidos en `integration/st-preintegracion`.
Telegram dispone de 13 pruebas sin red y documentación en `telegram_stefany.md`.
Las ramas E02, E09 y E10 están preparadas localmente; E02 añade `/run` vulnerable,
E09 cambia deliberadamente el total esperado de 225 a 226, E10 retira `/run`.
No son evidencias de ejecución de GitHub: Zaith/Andrés deben usar sus cambios en los PR
de escenario y registrar la respuesta de los checks. No integrar E02 ni E09.

El escaneo preliminar del baseline encontró cuatro hallazgos en los servicios, dos potenciales
en `auth` y dos pendientes en `files`. La regla estática interpreta `token_type: "Bearer"`
como credencial. Ese escaneo usó el entorno existente con advertencia de versión de sklearn;
no se acepta como medición final de M6. S1 queda pendiente de revisión con F1.
La construcción Docker se inició, pero su resultado final no quedó recuperado; debe repetirse
antes de dar por validado el despliegue en contenedores.

- Confirmar el PDF del integrador (no está en este repositorio) y las decisiones del kickoff.
- F1: contrato JSON C1, códigos de salida, política y revisión de falsos positivos de M6.
- F2/F3: ramas compartidas, rulesets, CODEOWNERS, workflows y checks por etapa.
- T02: bot y grupo con Andrés; secretos directamente en GitHub, nunca en chats/commits.
- Prueba de envío real N1 y fallo real E12, con sus enlaces y evidencias de Actions.
- E03, E04, E05 y E11 los ejecuta Stefany cuando F2 esté configurado.
- Los PR y sus aprobaciones, evidencias remotas y simulacros no se sustituyen por pruebas locales.
