# Decisión por proyecto

Generado por `python scripts/decision_proyecto.py` a partir de `scripts/banco_fiabilidad.py --hallazgos`. No entrena ni abre `test`.

Proyectos: **4 vulnerables** (dvna, nodegoat, pygoat, crapi) y **2 limpios** (flask, joblib). Se dejó fuera: demo_microservices.

- **AUC**: probabilidad de que un proyecto vulnerable puntúe más alto que uno limpio (0,5 = azar; 1 = los separa a todos).
- **p exacto**: fracción de repartos de etiquetas con un AUC igual o mejor. **Con 4 + 2 proyectos el mínimo posible es 6,7 %**, y se probaron 32 combinaciones (modelo, umbral y regla): aun una separación perfecta pudo salir por azar.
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
| `vulnminer_baseline@0.5` | `bloqueantes_por_kloc` | 0.88 | 0.133 | 5.159 | 6.029 | no | 3/6 | nodegoat, crapi, joblib |
| `vulnminer_baseline@0.5` | `bloqueantes` | 0.50 | 0.600 | 6 | 57 | no | 3/6 | dvna, nodegoat, joblib |
| `vulnminer_baseline@0.5` | `hallazgos_por_kloc` | 0.75 | 0.267 | 14.557 | 17.134 | no | 3/6 | nodegoat, crapi, joblib |
| `vulnminer_baseline@0.5` | `top5_confianza` | 0.50 | 0.600 | 3.706 | 4.71 | no | 2/6 | dvna, nodegoat, crapi, joblib |
| `vulnminer_baseline@0.6` | `bloqueantes_por_kloc` | 1.00 | 0.067 | 3.392 | 1.586 | sí | 6/6 | — |
| `vulnminer_baseline@0.6` | `bloqueantes` | 0.69 | 0.333 | 4 | 15 | no | 2/6 | dvna, nodegoat, pygoat, joblib |
| `vulnminer_baseline@0.6` | `hallazgos_por_kloc` | 0.75 | 0.267 | 8.621 | 9.519 | no | 3/6 | nodegoat, crapi, joblib |
| `vulnminer_baseline@0.6` | `top5_confianza` | 0.50 | 0.600 | 3.706 | 4.71 | no | 2/6 | dvna, nodegoat, crapi, joblib |
| `vulnminer_baseline@0.7` | `bloqueantes_por_kloc` | 1.00 | 0.067 | 1.267 | 0.106 | sí | 6/6 | — |
| `vulnminer_baseline@0.7` | `bloqueantes` | 1.00 | 0.067 | 2 | 1 | sí | 4/6 | dvna, joblib |
| `vulnminer_baseline@0.7` | `hallazgos_por_kloc` | 1.00 | 0.067 | 5.159 | 3.702 | sí | 6/6 | — |
| `vulnminer_baseline@0.7` | `top5_confianza` | 0.50 | 0.600 | 3.706 | 4.71 | no | 2/6 | dvna, nodegoat, crapi, joblib |
| `vulnminer_baseline@0.8` | `bloqueantes_por_kloc` | 1.00 | 0.067 | 0.724 | 0.106 | sí | 6/6 | — |
| `vulnminer_baseline@0.8` | `bloqueantes` | 1.00 | 0.067 | 2 | 1 | sí | 5/6 | joblib |
| `vulnminer_baseline@0.8` | `hallazgos_por_kloc` | 1.00 | 0.067 | 2.865 | 0.74 | sí | 6/6 | — |
| `vulnminer_baseline@0.8` | `top5_confianza` | 0.62 | 0.400 | 1.623 | 4.71 | no | 2/6 | dvna, nodegoat, crapi, joblib |
| `vulnminer_v2_candidato_A@0.5` | `bloqueantes_por_kloc` | 0.75 | 0.267 | 4.452 | 7.721 | no | 4/6 | crapi, joblib |
| `vulnminer_v2_candidato_A@0.5` | `bloqueantes` | 0.25 | 0.867 | 7 | 73 | no | 1/6 | dvna, nodegoat, pygoat, crapi, joblib |
| `vulnminer_v2_candidato_A@0.5` | `hallazgos_por_kloc` | 0.75 | 0.267 | 12.72 | 16.711 | no | 4/6 | nodegoat, crapi |
| `vulnminer_v2_candidato_A@0.5` | `top5_confianza` | 0.88 | 0.133 | 4.696 | 4.781 | no | 3/6 | dvna, nodegoat, joblib |
| `vulnminer_v2_candidato_A@0.6` | `bloqueantes_por_kloc` | 1.00 | 0.067 | 3.321 | 3.279 | sí | 4/6 | crapi, joblib |
| `vulnminer_v2_candidato_A@0.6` | `bloqueantes` | 0.50 | 0.600 | 5 | 31 | no | 2/6 | dvna, nodegoat, pygoat, joblib |
| `vulnminer_v2_candidato_A@0.6` | `hallazgos_por_kloc` | 0.75 | 0.267 | 7.915 | 10.576 | no | 4/6 | nodegoat, crapi |
| `vulnminer_v2_candidato_A@0.6` | `top5_confianza` | 0.88 | 0.133 | 4.696 | 4.781 | no | 3/6 | dvna, nodegoat, joblib |
| `vulnminer_v2_candidato_A@0.7` | `bloqueantes_por_kloc` | 1.00 | 0.067 | 1.979 | 1.345 | sí | 4/6 | crapi, flask |
| `vulnminer_v2_candidato_A@0.7` | `bloqueantes` | 0.81 | 0.200 | 4 | 9 | no | 3/6 | dvna, nodegoat, flask |
| `vulnminer_v2_candidato_A@0.7` | `hallazgos_por_kloc` | 0.88 | 0.133 | 5.724 | 5.817 | no | 3/6 | nodegoat, crapi, joblib |
| `vulnminer_v2_candidato_A@0.7` | `top5_confianza` | 0.88 | 0.133 | 4.696 | 4.781 | no | 3/6 | dvna, nodegoat, joblib |
| `vulnminer_v2_candidato_A@0.8` | `bloqueantes_por_kloc` | 1.00 | 0.067 | 1.555 | 0.747 | sí | 5/6 | crapi |
| `vulnminer_v2_candidato_A@0.8` | `bloqueantes` | 0.88 | 0.133 | 4 | 5 | no | 3/6 | dvna, nodegoat, flask |
| `vulnminer_v2_candidato_A@0.8` | `hallazgos_por_kloc` | 1.00 | 0.067 | 3.251 | 2.989 | sí | 4/6 | crapi, flask |
| `vulnminer_v2_candidato_A@0.8` | `top5_confianza` | 0.88 | 0.133 | 4.696 | 4.781 | no | 3/6 | dvna, nodegoat, joblib |

## Detalle · `vulnminer_baseline@0.5`

| Proyecto | Tipo | Líneas | `bloqueantes_por_kloc` | `bloqueantes` | `hallazgos_por_kloc` | `top5_confianza` |
|---|---|---:|---:|---:|---:|---:|
| dvna | vulnerable | 698 | 8.596 | 6 | 34.384 | 3.706 |
| nodegoat | vulnerable | 1270 | 7.087 | 9 | 14.961 | 3.856 |
| pygoat | vulnerable | 5523 | 11.95 | 66 | 42.911 | 4.915 |
| crapi | vulnerable | 14151 | 5.159 | 73 | 14.557 | 4.777 |
| flask | limpio | 6691 | 2.84 | 19 | 12.554 | 4.308 |
| joblib | limpio | 9455 | 6.029 | 57 | 17.134 | 4.71 |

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
| flask | limpio | 6691 | 0.747 | 5 | 2.989 | 4.682 |
| joblib | limpio | 9455 | 0.106 | 1 | 1.269 | 4.781 |

Cuántos hallazgos de los proyectos vulnerables son una vulnerabilidad documentada (cota inferior de la precisión: los demás pueden ser vulnerabilidades no documentadas):

| Proyecto | Hallazgos | Verdaderos | Bloqueantes | Bloqueantes verdaderos |
|---|---:|---:|---:|---:|
| dvna | 9 | 3 | 4 | 3 |
| nodegoat | 12 | 1 | 9 | 1 |
| pygoat | 84 | 8 | 28 | 6 |
| crapi | 46 | 1 | 22 | 0 |
