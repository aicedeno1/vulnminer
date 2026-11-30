"""Catálogo OWASP cargado desde la tabla versionada del proyecto."""
from __future__ import annotations

import csv
from pathlib import Path


def cargar_catalogo(ruta: Path | None = None) -> dict[str, dict]:
    ruta = ruta or Path(__file__).resolve().parents[2] / "docs" / "owasp" / "tabla_cwe_owasp.csv"
    categorias: dict[str, dict] = {}
    with ruta.open(encoding="utf-8", newline="") as archivo:
        for fila in csv.DictReader(archivo):
            codigo = fila["categoria"]
            item = categorias.setdefault(codigo, {
                "id": codigo,
                "nombre_en": fila["categoria_nombre_en"],
                "nombre_es": fila["categoria_nombre_es"],
                "estandar": fila["estandar"],
                "estado": fila["estado_equipo"],
                "cwe": [],
            })
            if fila["cwe"] and fila["cwe"] not in item["cwe"]:
                item["cwe"].append(fila["cwe"])
    return categorias


def seleccionar_estandares(catalogo: dict[str, dict], estandares: set[str]) -> list[dict]:
    """Devuelve categorías en orden estable, filtradas por los nombres de la CLI."""
    return [item for item in catalogo.values() if (
        ("owasp2025" in estandares and item["estandar"] == "OWASP Top 10:2025") or
        ("api2023" in estandares and item["estandar"] == "OWASP API Security Top 10:2023")
    )]
