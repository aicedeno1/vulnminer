# docs/modelo/

Algoritmos del modelo y resultados de su ajuste y evaluación (fases Model y Assess).

| Archivo | Qué es | Lo genera |
|---|---|---|
| `model_algoritmos.md` | Algoritmos comparados (regresión logística, LinearSVC, SVM calibrado y Random Forest) y sus hiperparámetros | A mano |
| `ajuste_modelo.md` / `.json` | Z3/Z5: grilla de representaciones y algoritmos (validación cruzada en train), compuerta, umbrales y calibración en val | `scripts/ajustar_modelo.py` |
| `evaluacion_modelos.md` / `.json` | Z4/Z6: comparación en test, métricas del modelo final por categoría y por lenguaje, y referencia con el modelo anterior | `scripts/evaluar_modelos.py` |

Los `.json` son la fuente de las tablas de `notebooks/04b_model_v1.ipynb` y `notebooks/06_assess.ipynb`, y
`evaluar_modelos.py` lee `ajuste_modelo.json` para saber qué configuración entrenar. Por eso, **si reentrenas, corre los
dos scripts en orden** (ver [`../../models/README.md`](../../models/README.md)) y no edites los `.json` a mano. Después,
actualiza las cifras de `../informe/informe.md` (secciones 3.5 y 5.1) y de `../GUIA_INICIO_Y_PENDIENTES_TECNICOS.md`
(sección 7).
