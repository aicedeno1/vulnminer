# Código de terceros

Los archivos de `data/processed/` contienen **fragmentos de código copiados de cuatro proyectos públicos**, con las modificaciones que se indican abajo. Cada fila del CSV registra `fuente`, `url_fuente`, `commit`, `ruta_original`, `linea_inicio`, `linea_fin` y `licencia`, así que cada fragmento se puede rastrear hasta su archivo original.

| Proyecto | Licencia | Copyright (según su `LICENSE`) | Commit usado | Licencia en ese commit |
|---|---|---|---|---|
| [PyCQA/bandit](https://github.com/PyCQA/bandit) (`examples/`) | Apache-2.0 | titular indicado en el repositorio | `2d5467c45c3189f4d7d07e8022276bc73a478abd` | [LICENSE](https://github.com/PyCQA/bandit/blob/2d5467c45c3189f4d7d07e8022276bc73a478abd/LICENSE) |
| [Checkmarx/kics](https://github.com/Checkmarx/kics) (pruebas de consultas de Dockerfile, docker-compose y OpenAPI) | Apache-2.0 | titular indicado en el repositorio | `150910f842f1c4385dbf76d57e55f2076f287375` | [LICENSE](https://github.com/Checkmarx/kics/blob/150910f842f1c4385dbf76d57e55f2076f287375/LICENSE) |
| [github/codeql](https://github.com/github/codeql) (pruebas de consultas de seguridad de Python y JavaScript) | MIT | Copyright (c) 2006-2025 GitHub, Inc. | `e54be546741e764e42f1fe396b0a4816e28c327f` | [LICENSE](https://github.com/github/codeql/blob/e54be546741e764e42f1fe396b0a4816e28c327f/LICENSE) |
| [erev0s/VAmPI](https://github.com/erev0s/VAmPI) | MIT | Copyright (c) 2020 erev0s | `f16052dce83f05847133ec98f01c5193a41de7d8` | [LICENSE](https://github.com/erev0s/VAmPI/blob/f16052dce83f05847133ec98f01c5193a41de7d8/LICENSE) |

De CodeQL solo se usan los archivos de prueba del repositorio (licencia MIT). El motor y la CLI de CodeQL, que tienen otra licencia, **no se usan**.

## Modificaciones hechas a los fragmentos

- Se cortaron los archivos en fragmentos (funciones, métodos o bloques de hasta 60 líneas); algunos fragmentos muy cortos del mismo archivo se unieron.
- Se **quitaron todos los comentarios y las líneas vacías**, porque en las fuentes la etiqueta viaja escrita en los comentarios.
- En VAmPI, las funciones con `if vuln:` / `else` se reescribieron como dos versiones (vulnerable y segura) quitando la bifurcación.
- Se normalizó el espacio en blanco: sin espacios al final de línea y, en Python, sin la sangría común del bloque. No se cambió ningún otro texto del código.

## Lo que NO se usó

- OWASP BenchmarkPython (GPL-3.0) y las reglas de Semgrep (licencia restringida a uso interno) se descartaron.
- Los archivos descargados completos viven en `data/external/` y **no se suben** al repositorio (ver `.gitignore`); se bajan con `python scripts/descargar_fuentes.py`.

Este repositorio es un trabajo académico (Laboratorio 1, Desarrollo de Software Seguro, ESPE). Si se redistribuye fuera del curso, hay que incluir los textos completos de las licencias Apache-2.0 y MIT de los proyectos anteriores.
