# Decisión por proyecto

Generado por `python scripts/decision_proyecto.py` a partir de `scripts/banco_fiabilidad.py --hallazgos`. No entrena ni abre `test`.

Proyectos: **9 vulnerables** (dvna, nodegoat, pygoat, crapi, brokencrystals, dvws-node, dvga, dvpwa, django-nv) y **8 limpios** (flask, joblib, helmet, werkzeug, microservices-demo, realworld-express, realworld-flask, full-stack-fastapi-template). Se dejó fuera: demo_microservices.

- **AUC**: probabilidad de que un proyecto vulnerable puntúe más alto que uno limpio (0,5 = azar; 1 = los separa a todos).
- **p exacto**: fracción de repartos de etiquetas con un AUC igual o mejor. **Con 9 + 8 proyectos el mínimo posible es 0,0041 %**, y se probaron 32 combinaciones (modelo, umbral y regla): aun una separación perfecta pudo salir por azar.
- **Dejar uno fuera**: el corte se elige con los otros proyectos y se aplica al que quedó fuera.

## Reglas

| Regla | Qué mide |
|---|---|
| `bloqueantes_por_kloc` | Bloqueantes por 1000 líneas (severidad alta y estado «potencial») |
| `bloqueantes` | Cantidad de bloqueantes |
| `hallazgos_por_kloc` | Hallazgos por 1000 líneas |
| `top5_confianza` | Suma de la confianza de los 5 hallazgos más confiables (de 0 a 5) |

## Resultado por modelo, umbral de la CLI y regla

| Modelo @ `--threshold` | Regla | AUC | p exacto | Menor vulnerable | Mayor limpio | ¿Los separa? | Dejar uno fuera | Falla en |
|---|---|---:|---:|---:|---:|:---:|---:|---|
| `vulnminer_baseline@0.5` | `bloqueantes_por_kloc` | 0.69 | 0.100 | 4.667 | 14.025 | no | 11/17 | crapi, dvws-node, django-nv, joblib, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.5` | `bloqueantes` | 0.49 | 0.547 | 5 | 128 | no | 4/17 | dvna, nodegoat, dvws-node, dvga, dvpwa, django-nv, flask, joblib, werkzeug, microservices-demo, realworld-express, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.5` | `hallazgos_por_kloc` | 0.64 | 0.185 | 14.557 | 40.673 | no | 11/17 | nodegoat, crapi, brokencrystals, dvws-node, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.5` | `top5_confianza` | 0.57 | 0.337 | 3.706 | 4.808 | no | 6/17 | dvna, nodegoat, crapi, dvws-node, dvga, dvpwa, django-nv, flask, joblib, werkzeug, full-stack-fastapi-template |
| `vulnminer_baseline@0.6` | `bloqueantes_por_kloc` | 0.67 | 0.138 | 2.445 | 12.639 | no | 7/17 | nodegoat, crapi, dvws-node, django-nv, joblib, werkzeug, microservices-demo, realworld-express, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.6` | `bloqueantes` | 0.56 | 0.361 | 2 | 116 | no | 6/17 | dvna, nodegoat, dvpwa, django-nv, flask, joblib, werkzeug, microservices-demo, realworld-express, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.6` | `hallazgos_por_kloc` | 0.60 | 0.271 | 8.168 | 25.245 | no | 7/17 | nodegoat, crapi, brokencrystals, dvws-node, joblib, werkzeug, microservices-demo, realworld-express, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.6` | `top5_confianza` | 0.57 | 0.337 | 3.706 | 4.808 | no | 6/17 | dvna, nodegoat, crapi, dvws-node, dvga, dvpwa, django-nv, flask, joblib, werkzeug, full-stack-fastapi-template |
| `vulnminer_baseline@0.7` | `bloqueantes_por_kloc` | 0.69 | 0.096 | 1.222 | 10.46 | no | 8/17 | pygoat, crapi, dvws-node, django-nv, werkzeug, microservices-demo, realworld-express, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.7` | `bloqueantes` | 0.71 | 0.075 | 1 | 96 | no | 13/17 | dvna, django-nv, werkzeug, full-stack-fastapi-template |
| `vulnminer_baseline@0.7` | `hallazgos_por_kloc` | 0.62 | 0.212 | 5.159 | 19.83 | no | 12/17 | werkzeug, microservices-demo, realworld-express, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.7` | `top5_confianza` | 0.56 | 0.371 | 3.378 | 4.808 | no | 9/17 | dvna, nodegoat, crapi, dvws-node, dvga, dvpwa, django-nv, full-stack-fastapi-template |
| `vulnminer_baseline@0.8` | `bloqueantes_por_kloc` | 0.74 | 0.055 | 0.724 | 7.845 | no | 10/17 | pygoat, crapi, dvws-node, django-nv, realworld-express, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.8` | `bloqueantes` | 0.68 | 0.108 | 1 | 72 | no | 10/17 | dvna, dvga, dvpwa, django-nv, werkzeug, realworld-express, full-stack-fastapi-template |
| `vulnminer_baseline@0.8` | `hallazgos_por_kloc` | 0.67 | 0.138 | 2.865 | 16.017 | no | 12/17 | werkzeug, microservices-demo, realworld-express, realworld-flask, full-stack-fastapi-template |
| `vulnminer_baseline@0.8` | `top5_confianza` | 0.54 | 0.407 | 1.623 | 4.808 | no | 9/17 | dvna, nodegoat, crapi, dvws-node, dvga, dvpwa, django-nv, full-stack-fastapi-template |
| `vulnminer_v2_candidato_A@0.5` | `bloqueantes_por_kloc` | 0.83 | 0.010 | 4.452 | 7.775 | no | 13/17 | crapi, brokencrystals, dvws-node, django-nv |
| `vulnminer_v2_candidato_A@0.5` | `bloqueantes` | 0.54 | 0.416 | 6 | 108 | no | 11/17 | flask, joblib, werkzeug, microservices-demo, realworld-flask, full-stack-fastapi-template |
| `vulnminer_v2_candidato_A@0.5` | `hallazgos_por_kloc` | 0.64 | 0.185 | 12.72 | 49.088 | no | 11/17 | dvna, nodegoat, crapi, brokencrystals, dvws-node, realworld-flask |
| `vulnminer_v2_candidato_A@0.5` | `top5_confianza` | 0.83 | 0.010 | 4.332 | 4.963 | no | 14/17 | dvna, dvpwa, werkzeug |
| `vulnminer_v2_candidato_A@0.6` | `bloqueantes_por_kloc` | 0.90 | 0.002 | 3.321 | 6.803 | no | 14/17 | crapi, brokencrystals, microservices-demo |
| `vulnminer_v2_candidato_A@0.6` | `bloqueantes` | 0.60 | 0.247 | 5 | 63 | no | 12/17 | flask, joblib, werkzeug, microservices-demo, full-stack-fastapi-template |
| `vulnminer_v2_candidato_A@0.6` | `hallazgos_por_kloc` | 0.72 | 0.069 | 7.915 | 35.063 | no | 10/17 | nodegoat, crapi, brokencrystals, dvws-node, realworld-express, realworld-flask, full-stack-fastapi-template |
| `vulnminer_v2_candidato_A@0.6` | `top5_confianza` | 0.83 | 0.010 | 4.332 | 4.963 | no | 14/17 | dvna, dvpwa, werkzeug |
| `vulnminer_v2_candidato_A@0.7` | `bloqueantes_por_kloc` | 0.92 | 0.001 | 1.979 | 6.803 | no | 15/17 | crapi, microservices-demo |
| `vulnminer_v2_candidato_A@0.7` | `bloqueantes` | 0.76 | 0.038 | 3 | 27 | no | 8/17 | dvna, nodegoat, dvpwa, django-nv, flask, joblib, werkzeug, microservices-demo, full-stack-fastapi-template |
| `vulnminer_v2_candidato_A@0.7` | `hallazgos_por_kloc` | 0.85 | 0.008 | 5.724 | 18.233 | no | 13/17 | crapi, brokencrystals, realworld-express, realworld-flask |
| `vulnminer_v2_candidato_A@0.7` | `top5_confianza` | 0.83 | 0.010 | 4.332 | 4.963 | no | 14/17 | dvna, dvpwa, werkzeug |
| `vulnminer_v2_candidato_A@0.8` | `bloqueantes_por_kloc` | 0.90 | 0.002 | 1.277 | 5.831 | no | 16/17 | microservices-demo |
| `vulnminer_v2_candidato_A@0.8` | `bloqueantes` | 0.83 | 0.011 | 2 | 13 | no | 9/17 | dvna, nodegoat, dvpwa, django-nv, flask, werkzeug, microservices-demo, full-stack-fastapi-template |
| `vulnminer_v2_candidato_A@0.8` | `hallazgos_por_kloc` | 0.89 | 0.003 | 3.251 | 9.818 | no | 12/17 | crapi, brokencrystals, microservices-demo, realworld-express, realworld-flask |
| `vulnminer_v2_candidato_A@0.8` | `top5_confianza` | 0.83 | 0.010 | 4.131 | 4.963 | no | 14/17 | dvna, dvpwa, werkzeug |

## Elección de la combinación (criterio mecánico de `elegir_combinacion`)

- **Combinación:** `vulnminer_v2_candidato_A@0.8` con la regla `bloqueantes_por_kloc` (de 32 probadas con 17 proyectos).
- **Corte:** `1.012` (un proyecto con un valor mayor o igual se declara vulnerable).
- **Exactitud balanceada al dejar uno fuera:** 0.938 · AUC 0.90 · empatadas en ese primer criterio: 1.
- **Puerta de 0.75:** **la pasa**: se puede abrir `reservado` cuando el equipo confirme la regla con un commit.
- Esta cifra es de **desarrollo**, con la mejor de las combinaciones: es optimista y **no es el resultado**; el resultado es el de `reservado`.

## Detalle · `vulnminer_baseline@0.5`

| Proyecto | Tipo | Líneas | `bloqueantes_por_kloc` | `bloqueantes` | `hallazgos_por_kloc` | `top5_confianza` |
|---|---|---:|---:|---:|---:|---:|
| dvna | vulnerable | 698 | 8.596 | 6 | 34.384 | 3.706 |
| nodegoat | vulnerable | 1270 | 7.087 | 9 | 14.961 | 3.856 |
| pygoat | vulnerable | 5523 | 11.95 | 66 | 42.911 | 4.915 |
| crapi | vulnerable | 14151 | 5.159 | 73 | 14.557 | 4.777 |
| brokencrystals | vulnerable | 12527 | 7.184 | 90 | 16.524 | 4.847 |
| dvws-node | vulnerable | 3428 | 4.667 | 16 | 14.586 | 4.526 |
| dvga | vulnerable | 1067 | 18.744 | 20 | 44.986 | 3.867 |
| dvpwa | vulnerable | 537 | 14.898 | 8 | 33.52 | 4.044 |
| django-nv | vulnerable | 818 | 6.112 | 5 | 37.897 | 4.247 |
| flask | limpio | 6691 | 2.84 | 19 | 12.554 | 4.308 |
| joblib | limpio | 9455 | 6.029 | 57 | 17.134 | 4.71 |
| helmet | limpio | 1061 | 0.943 | 1 | 4.713 | 2.335 |
| werkzeug | limpio | 18603 | 5.537 | 103 | 15.428 | 4.734 |
| microservices-demo | limpio | 1029 | 5.831 | 6 | 22.352 | 3.942 |
| realworld-express | limpio | 1352 | 5.917 | 8 | 17.012 | 3.931 |
| realworld-flask | limpio | 713 | 14.025 | 10 | 40.673 | 3.776 |
| full-stack-fastapi-template | limpio | 9178 | 13.946 | 128 | 28.655 | 4.808 |

Cuántos hallazgos de los proyectos vulnerables son una vulnerabilidad documentada (cota inferior de la precisión: los demás pueden ser vulnerabilidades no documentadas):

| Proyecto | Hallazgos | Verdaderos | Bloqueantes | Bloqueantes verdaderos |
|---|---:|---:|---:|---:|
| dvna | 24 | 5 | 6 | 2 |
| nodegoat | 19 | 0 | 9 | 0 |
| pygoat | 237 | 10 | 66 | 8 |
| crapi | 206 | 0 | 73 | 0 |

## Detalle · `vulnminer_v2_candidato_A@0.8`

| Proyecto | Tipo | Líneas | `bloqueantes_por_kloc` | `bloqueantes` | `hallazgos_por_kloc` | `top5_confianza` |
|---|---|---:|---:|---:|---:|---:|
| dvna | vulnerable | 698 | 5.731 | 4 | 12.894 | 4.696 |
| nodegoat | vulnerable | 1270 | 7.087 | 9 | 9.449 | 4.864 |
| pygoat | vulnerable | 5523 | 5.07 | 28 | 15.209 | 4.992 |
| crapi | vulnerable | 14151 | 1.555 | 22 | 3.251 | 4.993 |
| brokencrystals | vulnerable | 12527 | 1.277 | 16 | 4.869 | 4.986 |
| dvws-node | vulnerable | 3428 | 3.792 | 13 | 9.627 | 4.98 |
| dvga | vulnerable | 1067 | 13.121 | 14 | 14.995 | 4.962 |
| dvpwa | vulnerable | 537 | 3.724 | 2 | 9.311 | 4.131 |
| django-nv | vulnerable | 818 | 2.445 | 2 | 11.002 | 4.843 |
| flask | limpio | 6691 | 0.747 | 5 | 2.989 | 4.682 |
| joblib | limpio | 9455 | 0.106 | 1 | 1.269 | 4.781 |
| helmet | limpio | 1061 | 0 | 0 | 0 | 0 |
| werkzeug | limpio | 18603 | 0.699 | 13 | 2.204 | 4.963 |
| microservices-demo | limpio | 1029 | 5.831 | 6 | 6.803 | 4.805 |
| realworld-express | limpio | 1352 | 0 | 0 | 4.438 | 3.792 |
| realworld-flask | limpio | 713 | 0 | 0 | 9.818 | 3.506 |
| full-stack-fastapi-template | limpio | 9178 | 0.327 | 3 | 3.16 | 4.733 |

Cuántos hallazgos de los proyectos vulnerables son una vulnerabilidad documentada (cota inferior de la precisión: los demás pueden ser vulnerabilidades no documentadas):

| Proyecto | Hallazgos | Verdaderos | Bloqueantes | Bloqueantes verdaderos |
|---|---:|---:|---:|---:|
| dvna | 9 | 3 | 4 | 3 |
| nodegoat | 12 | 1 | 9 | 1 |
| pygoat | 84 | 8 | 28 | 6 |
| crapi | 46 | 1 | 22 | 0 |
