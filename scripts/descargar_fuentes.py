#!/usr/bin/env python3
"""A3 · Descarga parcial y reproducible de las fuentes públicas (docs/datos/fuentes.md).

Cada fuente se baja con git (clon parcial + sparse checkout) en el commit fijado, solo con las
carpetas que usamos, en data/external/<nombre>. Esa carpeta no va a git (ver .gitignore).
No se ejecuta nada de lo descargado: son archivos de texto que solo se leen.

Uso:
    python scripts/descargar_fuentes.py                 # las cuatro fuentes
    python scripts/descargar_fuentes.py --solo vampi    # una sola
    python scripts/descargar_fuentes.py --destino OTRA_CARPETA
"""
import argparse
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# nombre -> (url, commit fijado, carpetas a traer; None = repo completo, licencia leída en su LICENSE)
FUENTES = {
    "bandit": ("https://github.com/PyCQA/bandit.git",
               "2d5467c45c3189f4d7d07e8022276bc73a478abd",
               ["examples"], "Apache-2.0"),
    "vampi": ("https://github.com/erev0s/VAmPI.git",
              "f16052dce83f05847133ec98f01c5193a41de7d8",
              None, "MIT"),
    "kics": ("https://github.com/Checkmarx/kics.git",
             "150910f842f1c4385dbf76d57e55f2076f287375",
             ["assets/queries/dockerfile", "assets/queries/dockerCompose", "assets/queries/openAPI"],
             "Apache-2.0"),
    "codeql": ("https://github.com/github/codeql.git",
               "e54be546741e764e42f1fe396b0a4816e28c327f",
               ["python/ql/test/query-tests/Security", "javascript/ql/test/query-tests/Security"],
               "MIT"),
}


def git(carpeta, *args):
    subprocess.run(["git", "-C", str(carpeta), *args], check=True)


def descargar(nombre, destino):
    url, commit, rutas, licencia = FUENTES[nombre]
    carpeta = destino / nombre
    if (carpeta / ".git").exists():
        print(f"[{nombre}] ya existe en {carpeta}, se omite")
        return
    carpeta.mkdir(parents=True, exist_ok=True)
    print(f"[{nombre}] {url} @ {commit[:10]} ({licencia})")
    git(carpeta, "init", "-q")
    git(carpeta, "remote", "add", "origin", url)
    if rutas:
        git(carpeta, "sparse-checkout", "init", "--cone")
        git(carpeta, "sparse-checkout", "set", *rutas)
    git(carpeta, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit)
    git(carpeta, "checkout", "-q", "FETCH_HEAD")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo", nargs="+", choices=sorted(FUENTES), help="fuentes a bajar (por defecto, todas)")
    ap.add_argument("--destino", type=Path, default=RAIZ / "data" / "external")
    args = ap.parse_args()
    for nombre in args.solo or FUENTES:
        descargar(nombre, args.destino)
    return 0


if __name__ == "__main__":
    sys.exit(main())
