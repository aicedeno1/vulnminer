# models/

| Archivo | Qué es |
|---|---|
| `vulnminer_baseline.joblib` | El modelo que usa la CLI, versión **0.3.0**. Se carga con `joblib.load` y no se reentrena al ejecutar la CLI |
| `vulnminer_v2_candidato_A.joblib` | **Candidato**, versión `0.4.0-candidato-A`: la misma receta con la representación v2 (reglas + estructura como columnas, `src/vulnminer/representacion_v2.py`). **No es el modelo por defecto**: la CLI lo usa solo con `--model models/vulnminer_v2_candidato_A.joblib`. Lo medido está en [`../docs/modelo/fiabilidad_a_b.md`](../docs/modelo/fiabilidad_a_b.md) |

### Candidato A: cómo usarlo y qué esperar

```bash
vulnminer scan <proyecto> --model models/vulnminer_v2_candidato_A.joblib --threshold 0.8
```

- **El umbral importa.** Con el valor por defecto (0,5) no mejora al 0.3.0 fuera del demo. Con `--threshold 0.8` detecta 13 de
  47 vulnerabilidades externas (el 0.3.0 con 0,5, 15) con entre 4 y 55 veces menos bloqueantes en código limpio.
- **El recall es bajo** (28 %) y casi no ve control de acceso. **Java no se analiza:** la CLI descubre los `.java` pero no los clasifica
  (`LENGUAJES_SIN_MODELO`). No sirve como garantía de que un proyecto esté limpio.
- **No hay una regla validada para decidir «este proyecto tiene vulnerabilidades».** La mejor probada (1,012 bloqueantes por 1000 líneas)
  acertó 10 de 13 en proyectos reservados y el criterio era 12 de 13: ordena bien (AUC 0,9) pero da falsos positivos en proyectos chicos y
  en bibliotecas que generan SQL. Úsalo para priorizar qué revisar, no como veredicto. Ver
  [`../docs/modelo/ampliacion_banco.md`](../docs/modelo/ampliacion_banco.md).
- Se regenera con `python scripts/construir_candidato_v2.py --config v2_indicadores --salida models/vulnminer_v2_candidato_A.joblib
  --version 0.4.0-candidato-A` (unos 3 minutos; con la misma versión de scikit-learn). No usa `test`.
- Está entrenado con train + val del dataset v1, como el 0.3.0.

## Qué hay dentro

Es un diccionario con estas claves:

| Clave | Contenido |
|---|---|
| `pipeline` | `Pipeline(tfidf=FeatureUnion(palabras 1-2, caracteres 3-5), clasificador=OneVsRestClassifier(LogisticRegression(C=10, balanceada)))` |
| `binarizador` | `MultiLabelBinarizer` con las 9 categorías (orden alfabético) |
| `version`, `categorias`, `registros_entrenamiento`, `columnas_entrada` | Metadatos del contrato con la CLI |
| `umbrales` | Umbral de cada categoría, ajustado en val (opcional) |
| `compuerta`, `umbral_compuerta` | Clasificador binario vulnerable / no vulnerable (opcional) |
| `media_tfidf` | Media de las columnas TF-IDF de entrenamiento, para la explicación SHAP (opcional) |
| `dataset`, `representacion` | De qué CSV y con qué representación se entrenó |

La regla de predicción está en `src/vulnminer/predictor.py`:

1. Si la compuerta da menos de `umbral_compuerta`, el fragmento no recibe categorías.
2. Si no, recibe cada categoría cuya probabilidad alcance su umbral.

Cambiar el formato del artefacto obliga a actualizar `predictor.py` y `tests/test_modelos.py` en el mismo commit.

## Reentrenar el modelo

Requisitos: Python ≥ 3.10 y las dependencias de `requirements.txt`. El artefacto versionado se generó con Python 3.14.7,
scikit-learn 1.8.0, numpy 2.3.3 y pandas 2.3.3. **Un `.joblib` de scikit-learn solo es fiable con la misma versión de
scikit-learn**; con otra, reentrena.

```bash
python -m pip install -r requirements.txt
python -m pip install -e .

# 1. Z3/Z5: elige representación, algoritmo, compuerta y umbrales. Usa solo train (validación cruzada) y val.
#    Escribe docs/modelo/ajuste_modelo.{json,md}. Tarda unos minutos.
python scripts/ajustar_modelo.py

# 2. Z4/Z6: mide en test (una sola vez), reentrena con train + val y guarda models/vulnminer_baseline.joblib.
#    Escribe docs/modelo/evaluacion_modelos.{json,md}.
python scripts/evaluar_modelos.py

# 3. Comprueba el contrato con la CLI y prueba el modelo.
python -m unittest discover -s tests -v
vulnminer scan samples/demo_microservices --format json,html --output ./reportes
```

Los dos scripts leen `data/processed/dataset_v1.csv`, que está versionado: no hacen falta los datos crudos. Para cambiar
el dataset, ver [`../data/README.md`](../data/README.md).

Notas:

- Todo usa la semilla 0. Con las mismas versiones de librerías deberías obtener las cifras de
  `docs/modelo/evaluacion_modelos.md` (F1 macro 0,484 y F1 «no vulnerable» 0,744 en test).
- `evaluar_modelos.py` sobrescribe el artefacto. Si guardas una versión distinta, cambia `VERSION` en el script y la
  versión esperada en `tests/test_cli.py`.
- Antes de sobrescribirlo, `evaluar_modelos.py` mide el artefacto anterior sobre el mismo test y lo anota como
  referencia.
- **No uses `scripts/entrenar_modelo.py`**: es el baseline 0.1.0 del dataset v0 y pisaría este archivo.
- Antes de decidir nada, mira las limitaciones del modelo en `notebooks/05_explicabilidad.ipynb` (tokens memorizados en
  A07, API2, API7, A02 y API8).
