#!/usr/bin/env python3
"""Comprueba que los proyectos del banco de fiabilidad NO estén en el dataset de entrenamiento.

Un proyecto que el modelo vio al entrenar no sirve como prueba fuera de muestra. Pasó con `express`: el dataset v1 trae 40
fragmentos de `expressjs/express` (fuente `libreria`, todos en train) y se había usado como corpus limpio independiente.

Compara cada repositorio del banco (`data/fiabilidad/banco_decision.json`, `verdad_conocida.json` y los que se pasen con
`--repo`) con los repositorios de origen de `data/processed/dataset_v1.csv`. Límite: las fuentes sin repositorio (CrossVul,
Bandit, CodeQL, KICS, casos controlados) no dicen de qué proyecto sale cada fragmento, así que de ellas no se puede asegurar nada.
Sale con código 1 si algún proyecto del banco aparece en el entrenamiento. Uso:

  python scripts/comprobar_independencia.py [--repo https://github.com/dueño/nombre ...]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DATASET = RAIZ / "data" / "processed" / "dataset_v1.csv"
BANCO = RAIZ / "data" / "fiabilidad" / "banco_decision.json"
VERDAD = RAIZ / "data" / "fiabilidad" / "verdad_conocida.json"
_GITHUB = re.compile(r"github\.com[/:]([^/\s]+)/([^/\s#?]+)", re.IGNORECASE)


def normalizar(url: str) -> str | None:
    """`https://github.com/Owner/Nombre.git/` → `owner/nombre`; None si no es un repositorio de GitHub."""
    m = _GITHUB.search(url or "")
    if not m:
        return None
    nombre = m.group(2)
    nombre = nombre[:-4] if nombre.lower().endswith(".git") else nombre
    return f"{m.group(1)}/{nombre}".lower()


def repos_de_entrenamiento(df: pd.DataFrame) -> dict[str, dict]:
    """Por repositorio de GitHub que aparece en `proyecto_origen` o `url_fuente`: fuentes, particiones y fragmentos."""
    salida: dict[str, dict] = {}
    for fila in df.itertuples():
        for campo in (fila.proyecto_origen, fila.url_fuente):
            repo = normalizar(campo)
            if repo:
                x = salida.setdefault(repo, {"fuentes": set(), "particiones": set(), "fragmentos": 0})
                x["fuentes"].add(fila.fuente)
                x["particiones"].add(fila.particion)
                x["fragmentos"] += 1
                break
    return salida


def fuentes_sin_repositorio(df: pd.DataFrame) -> dict[str, int]:
    """Fragmentos por fuente que no traen un repositorio de GitHub: de ellos no se puede comprobar nada."""
    sin = df[[normalizar(p) is None and normalizar(u) is None for p, u in zip(df.proyecto_origen, df.url_fuente)]]
    return sin.groupby("fuente").size().to_dict()


def comprobar(repos: dict[str, str], entrenamiento: dict[str, dict]) -> list[dict]:
    """`repos`: nombre del proyecto → URL. Devuelve una fila por proyecto con `en_entrenamiento` y el detalle."""
    filas = []
    for nombre, url in repos.items():
        repo = normalizar(url)
        visto = entrenamiento.get(repo) if repo else None
        filas.append({"proyecto": nombre, "repositorio": repo or "(sin repositorio de GitHub)", "en_entrenamiento": visto is not None,
                      "detalle": ({"fuentes": sorted(visto["fuentes"]), "particiones": sorted(visto["particiones"]),
                                   "fragmentos": visto["fragmentos"]} if visto else None)})
    return filas


def repos_del_banco() -> dict[str, str]:
    repos: dict[str, str] = {}
    if BANCO.exists():
        banco = json.loads(BANCO.read_text(encoding="utf-8"))
        repos.update({p["nombre"]: p["repositorio"] for p in banco["proyectos"]})
        repos.update({f"reserva:{normalizar(r['repositorio'])}": r["repositorio"] for r in banco.get("reservas", [])})
    if VERDAD.exists():
        verdad = json.loads(VERDAD.read_text(encoding="utf-8"))
        for nombre, c in verdad.get("limpios", {}).get("corpus", {}).items():
            repos.setdefault(nombre, c["repositorio"])
        for nombre, p in verdad.get("proyectos", {}).items():
            if p.get("repositorio"):
                repos.setdefault(nombre, p["repositorio"])
    return repos


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", action="append", default=[], help="otro repositorio a comprobar (URL de GitHub)")
    ap.add_argument("--dataset", type=Path, default=DATASET)
    a = ap.parse_args()
    df = pd.read_csv(a.dataset, keep_default_na=False)
    entrenamiento = repos_de_entrenamiento(df)
    repos = repos_del_banco()
    repos.update({normalizar(r) or r: r for r in a.repo})
    filas = comprobar(repos, entrenamiento)
    for f in filas:
        if f["en_entrenamiento"]:
            d = f["detalle"]
            print(f"EN ENTRENAMIENTO  {f['proyecto']:34s} {f['repositorio']}  ({', '.join(d['fuentes'])}; {', '.join(d['particiones'])}; {d['fragmentos']} fragmentos)")
    limpios = [f for f in filas if not f["en_entrenamiento"]]
    print(f"\n{len(limpios)} de {len(filas)} proyectos no aparecen en el entrenamiento por repositorio.")
    sin = fuentes_sin_repositorio(df)
    print("No se puede comprobar por repositorio (sin origen en el dataset): " + ", ".join(f"{k} {v} fragmentos" for k, v in sin.items()) + ".")
    return 1 if any(f["en_entrenamiento"] for f in filas) else 0


if __name__ == "__main__":
    sys.exit(main())
