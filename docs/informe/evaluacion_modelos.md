# Evaluación comparativa de modelos

Ejecución reproducible de `scripts/evaluar_modelos.py`.

- Registros: 619
- Particiones: {'train': 430, 'test': 97, 'val': 92}
- Grupos: 235
- Selección: `linear_svm` por mayor F1 macro en validación.

| Modelo | Partición | Precision micro | Recall micro | F1 micro | F1 macro |
|---|---:|---:|---:|---:|---:|
| logistic_regression | val | 0.7660 | 0.7500 | 0.7579 | 0.5833 |
| logistic_regression | test | 0.8558 | 0.9368 | 0.8945 | 0.5860 |
| linear_svm | val | 0.7667 | 0.7188 | 0.7419 | 0.6090 |
| linear_svm | test | 0.8544 | 0.9263 | 0.8889 | 0.5759 |

Las métricas de prueba se muestran solo después de seleccionar por validación.
El artefacto final se reentrena con train + validación; test no participa en el ajuste.

Categorías sin ejemplos en train: API3:2023. Reciben puntuación 0 (`vulnminer.predictor.puntuar`) y su desempeño no puede estimarse con esta partición; si tienen muy pocos ejemplos en todo el dataset, ninguna partición lo arregla y hacen falta más datos. Una versión anterior de este informe asignaba esas categorías a todos los fragmentos con `linear_svm`, y su precisión salía artificialmente baja.
