# docs/

Documentación del proyecto, ordenada por tema. Para empezar, lee
[`GUIA_INICIO_Y_PENDIENTES_TECNICOS.md`](GUIA_INICIO_Y_PENDIENTES_TECNICOS.md).

| Carpeta / archivo | Qué contiene | Fase SEMMA |
|---|---|---|
| [`GUIA_INICIO_Y_PENDIENTES_TECNICOS.md`](GUIA_INICIO_Y_PENDIENTES_TECNICOS.md) | Instalar, probar, reconstruir el modelo, usar la CLI y estado de la fase Model (Z1–Z7) | Todas |
| [`datos/`](datos/) | Fuentes y licencias, selección de archivos, decisiones de los datasets v0 y v1, y sus diccionarios de datos | Sample · Explore |
| [`owasp/`](owasp/) | Tabla CWE → OWASP Top 10:2025 / API 2023 (la usa la CLI) y cómo se construyó | Sample · Modify |
| [`modelo/`](modelo/) | Algoritmos comparados y resultados generados del ajuste y la evaluación | Model · Assess |
| [`informe/`](informe/) | Informe técnico del laboratorio | Todas |
| [`evidencias/`](evidencias/) | Capturas de la herramienta funcionando y reportes de las pruebas en proyectos externos | Assess |
| [`arquitectura/`](arquitectura/) | Diagrama de arquitectura de la solución DevSecOps (componentes, flujo de ramas y controles por etapa) | — |
| [`equipo/`](equipo/) | Plan de trabajo del Proyecto Integrador Parcial II (pipeline DevSecOps) y preparación de la defensa individual | — |

Cada carpeta tiene su propio `README.md` con el detalle de sus archivos.

**No edites a mano** los archivos generados por scripts (`owasp/*.csv`, `datos/diccionario_datos*` y
`modelo/ajuste_modelo.*` / `modelo/evaluacion_modelos.*`): cambia el script y vuelve a generarlos.
