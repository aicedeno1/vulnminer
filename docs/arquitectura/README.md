# Arquitectura de la solución (D1)

Entregable §6.5 del Proyecto Integrador Parcial II: diagrama de arquitectura de la solución implementada. Son dos vistas
del mismo sistema: los componentes y cómo se comunican, y el camino de las ramas con los controles de cada etapa.
Cada nombre del diagrama existe en el repositorio (jobs, scripts, servicios, secretos).

## 1. Componentes y comunicación

![Arquitectura de la solución: desarrolladores, repositorio con ruleset, GitHub Actions, modelo vulnminer, microservicios, Telegram y secretos](arquitectura-solucion.svg)

Los números del diagrama siguen el camino de un Pull Request: ① push y PR, ② eventos hacia Actions, ③ ejecución de la CLI,
④ análisis de `servicios/`, ⑤ pruebas, ⑥ estado de los checks hacia el repositorio y, solo si el análisis falla,
⑦ credenciales, ⑧ envío a Telegram y ⑨ alerta al equipo (ruta roja discontinua).

| Componente | Qué hace | Dónde está |
|---|---|---|
| Desarrolladores y `feature/*` | Cada integrante trabaja en una rama creada desde `dev` y abre un PR | Ramas `feature/an-*`, `feature/st-*`, `feature/za-*` |
| Repositorio y ruleset | Protege `dev`, `test` y `main`: PR obligatorio, 1 aprobación, 5 checks, sin push directo ni bypass | [`.github/rulesets/ramas-protegidas.json`](../../.github/rulesets/ramas-protegidas.json) |
| Dueños de código | Cambiar workflows, scripts de CI, modelo o política exige la aprobación de un dueño | [`.github/CODEOWNERS`](../../.github/CODEOWNERS) |
| GitHub Actions | `pipeline.yml` en cada PR; `post-merge.yml` tras cada merge y la etiqueta de versión en `main` | [`.github/workflows/`](../../.github/workflows/) |
| Scripts de CI | Validar ramas, ejecutar las pruebas de la etapa y notificar a Telegram | [`scripts/ci/`](../../scripts/ci/) |
| Modelo `vulnminer` | CLI que descubre microservicios, fragmenta el código, aplica TF-IDF y regresión logística, reglas estáticas y política, y escribe el reporte | [`src/vulnminer/`](../../src/vulnminer/), [`models/`](../../models/), [`vulnminer-politica.json`](../../vulnminer-politica.json) |
| Microservicios | `auth`, `users` y `catalog` (Express) y `orders` y `files` (Flask), con sus pruebas | [`servicios/`](../../servicios/) |
| Telegram | Mensaje por HTTPS con repositorio, autor, PR, commit, ramas, microservicios, categorías, severidad, estado y enlace | [`scripts/ci/notificar_telegram.py`](../../scripts/ci/notificar_telegram.py) |
| Secretos | `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`, solo visibles en el paso que notifica | Settings → Secrets and variables → Actions |
| Reportes y evidencias | Artefactos `reportes`, `reportes-final` y `reportes-post-merge` (30 días) y copias versionadas | [`docs/evidencias/devsecops/`](../evidencias/devsecops/README.md) |

## 2. Flujo de ramas y controles por etapa

![Flujo feature, dev, test, main con la matriz de controles obligatorios por etapa y las integraciones bloqueadas](flujo-ramas-y-controles.svg)

La matriz reproduce la Tabla 2 del enunciado y dice qué job de Actions cumple cada control. Los controles se acumulan:
`dev` compila, ejecuta unitarias e integración y el análisis del modelo; `test` añade funcionales, API y autenticación;
`main` añade la validación final (origen `test`, reporte exitoso del mismo commit y escaneo completo de `servicios/`).
Cada escenario de la Tabla 3 tiene su evidencia en el [índice](../evidencias/devsecops/README.md).

## 3. Decisiones de diseño

- **Un solo check decide el merge.** `control-de-integracion` falla si falla o se omite cualquier control anterior (salvo
  `validacion-final` fuera de `main`). Los nombres de los jobs son los checks que exige el ruleset, por eso no cambian.
- **Los secretos no tocan código del PR.** `analisis-modelo` y `pruebas` corren sin secretos; `notificar-telegram` usa el
  código de la rama destino y el reporte solo como dato.
- **Un error nunca se confunde con «vulnerabilidades».** La CLI sale con 0, 1 o 2, y el workflow comprueba que el código
  coincida con el `resultado_general` del reporte; si no coincide, se trata como error (2) y el merge se bloquea.
- **La notificación no decide el bloqueo.** Si Telegram falla, el paso se registra y el resultado del análisis no cambia (E12).
- **El ruleset está versionado y sin bypass.** Ni un administrador puede saltarse los checks; para cambiarlo hay que
  aplicar el JSON del repositorio.

## 4. Límites conocidos

- El modelo clasifica fragmentos de código con una confianza estimada: sus hallazgos son «potenciales» y no sustituyen una
  revisión humana ni un análisis CVSS. La ausencia de hallazgos no garantiza ausencia de vulnerabilidades.
- La «compilación» es la comprobación de sintaxis (`compileall` y `node --check`); el pipeline no construye las imágenes de
  Docker.
- Telegram avisa cuando falla el análisis del modelo (código 1 o 2). Un fallo de pruebas o de la validación final bloquea
  el merge, pero se ve en los checks del PR y no genera mensaje.

## Editar los diagramas

Los `.svg` son texto: se abren en cualquier editor o en diagrams.net. Los `.png` son su vista a doble resolución para
diapositivas; si se cambia un SVG, hay que volver a exportar el PNG.
