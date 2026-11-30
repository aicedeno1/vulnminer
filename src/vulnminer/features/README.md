# src/vulnminer/features/

Vacía. Estaba reservada para la extracción de características. Al final, la representación (TF-IDF de palabras y de
n-gramas de caracteres sobre el texto normalizado) se define en `../modelos.py`, y la normalización en
`../fragmentos.py`. Esa representación viaja dentro del pipeline del `.joblib`, así que la CLI no necesita nada de aquí.
