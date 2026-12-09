# Resultado en los proyectos reservados

Generado por `python scripts/decision_proyecto.py --regla-fijada`. La regla se tomó **tal cual** de `decision_desarrollo.json` (fijada con un commit antes de escanear): no se ajustó nada con estos proyectos y se escanearon **una sola vez**.

- **Regla:** con `vulnminer_v2_candidato_A@0.8`, un proyecto con `bloqueantes_por_kloc` ≥ **1.012** se declara vulnerable.
- **Aciertos: 10 de 13** (6 vulnerables y 7 limpios) · exactitud 0.769 · intervalo de Wilson 95 %: 0.50 a 0.92.
- **Sensibilidad** (vulnerables que declara vulnerables): 1.0 · **especificidad** (limpios que declara limpios): 0.571 · AUC 0.905.
- **Criterio fijado antes de escanear:** acertar 12 de 13. **No se cumple: la regla no se logra con estos proyectos y así se informa.**
- **Falla en:** knex, realworld-django, json-server.

## Por tipo de proyecto

| Tipo | Aciertos | Falla en |
|---|---:|---|
| aplicacion | 6/8 | realworld-django, json-server |
| biblioteca | 4/5 | knex |

## Por proyecto

| Proyecto | Clase | Tipo | Líneas | Valor | Dice | ¿Acierta? |
|---|---|---|---:|---:|---|:---:|
| vulnerable-node | vulnerable | aplicacion | 1328 | 15.06 | vulnerable | sí |
| tiredful-api | vulnerable | aplicacion | 662 | 6.042 | vulnerable | sí |
| vulnshop | vulnerable | aplicacion | 2198 | 5.46 | vulnerable | sí |
| pixi | vulnerable | aplicacion | 1907 | 4.719 | vulnerable | sí |
| realworld-django | limpio | aplicacion | 772 | 3.886 | vulnerable | **no** |
| lets-be-bad-guys | vulnerable | aplicacion | 336 | 2.976 | vulnerable | sí |
| knex | limpio | biblioteca | 24297 | 1.893 | vulnerable | **no** |
| json-server | limpio | aplicacion | 738 | 1.355 | vulnerable | **no** |
| juice-shop | vulnerable | aplicacion | 21402 | 1.168 | vulnerable | sí |
| httpx | limpio | biblioteca | 6550 | 0.305 | limpio | sí |
| starlette | limpio | biblioteca | 6605 | 0.303 | limpio | sí |
| hapi | limpio | biblioteca | 4472 | 0.224 | limpio | sí |
| koa | limpio | biblioteca | 934 | 0 | limpio | sí |

Cómo leerlo: 13 proyectos dan un intervalo ancho (con 12 de 13, de 0,67 a 0,99). Los «vulnerables» lo son a propósito y los «limpios» son proyectos maduros: es una versión optimista del problema real. Ver `ampliacion_banco.md`.
