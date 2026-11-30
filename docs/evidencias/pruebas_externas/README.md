# docs/evidencias/pruebas_externas/

Reportes JSON de la CLI sobre proyectos externos que no se usaron al entrenar (ninguno aparece en
`data/processed/dataset_v1.csv`). Los lee la sección 7c del notebook `notebooks/06_assess.ipynb` y se resumen en la
§5.2 del informe. Los proyectos no se versionan en este repo; para repetir la prueba hay que clonarlos en los commits
de la tabla.

| Archivo | Proyecto | Commit | Qué se escaneó |
|---|---|---|---|
| `crapi.json` | [OWASP crAPI](https://github.com/OWASP/crAPI) | `b5fc307` | La raíz del repo (7 microservicios en `services/`) |
| `nodegoat_dvna.json` | [OWASP NodeGoat](https://github.com/OWASP/NodeGoat) y [DVNA](https://github.com/appsecco/dvna) | `c5cb68a` y `9ba473a` | Una carpeta que contiene los dos (son monolitos; así cada uno cuenta como microservicio) |
| `pygoat.json` | [PyGoat](https://github.com/adeyosemanputra/pygoat) | `2aa4cc1` | La raíz del repo (24 microservicios: los laboratorios con Dockerfile) |

Ejecución del 30 de noviembre de 2026, modelo `0.3.0`, umbrales por defecto y scikit-learn 1.9.1 (el modelo se
serializó con la 1.8.0).

```powershell
git clone https://github.com/OWASP/crAPI C:\pruebas\crAPI
git clone https://github.com/OWASP/NodeGoat C:\pruebas\monolitos\NodeGoat
git clone https://github.com/appsecco/dvna C:\pruebas\monolitos\dvna
git clone https://github.com/adeyosemanputra/pygoat C:\pruebas\pygoat
# (git -C <carpeta> checkout <commit> para fijar la versión de la tabla)

python -m vulnminer scan C:\pruebas\crAPI     --format json --output C:\pruebas\reportes\crapi
python -m vulnminer scan C:\pruebas\monolitos --format json --output C:\pruebas\reportes\monolitos
python -m vulnminer scan C:\pruebas\pygoat    --format json --output C:\pruebas\reportes\pygoat
```
