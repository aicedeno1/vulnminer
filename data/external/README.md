# data/external/

Clones parciales de las fuentes públicas del dataset v0: Bandit, VAmPI, KICS y CodeQL. Cada una se descarga en su
commit fijado y solo con las carpetas de prueba que se usan. **No van a git**: esta carpeta está en `.gitignore`, salvo
este README.

```bash
python scripts/descargar_fuentes.py               # las cuatro
python scripts/descargar_fuentes.py --solo vampi  # una sola
```

Hace falta `git`. No se ejecuta nada de lo descargado: solo se lee como texto. Las URL, commits y licencias están en
[`../../docs/datos/fuentes.md`](../../docs/datos/fuentes.md).

Solo se necesita para reconstruir el dataset v0 (`scripts/inventario_a3.py` y `scripts/construir_dataset_v0.py`). Para
reentrenar el modelo no hace falta.
