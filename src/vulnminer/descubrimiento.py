"""Descubrimiento estático y seguro de microservicios y archivos analizables."""
from __future__ import annotations

from pathlib import Path

EXTENSIONES = {".py": "python", ".js": "javascript", ".jsx": "javascript",
               ".mjs": "javascript", ".ts": "typescript", ".tsx": "typescript"}
CONFIGURACIONES = {"dockerfile": "dockerfile", "docker-compose.yml": "docker-compose",
                   "docker-compose.yaml": "docker-compose", "openapi.yml": "openapi",
                   "openapi.yaml": "openapi", "requirements.txt": "openapi",
                   "package.json": "openapi"}
IGNORAR = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build"}


def detectar_raiz(ruta: Path) -> Path:
    ruta = ruta.resolve()
    return ruta if ruta.is_dir() else ruta.parent


def descubrir(ruta: Path) -> list[dict]:
    raiz = detectar_raiz(ruta)
    archivos = []
    for archivo in sorted(raiz.rglob("*")):
        if not archivo.is_file() or any(parte in IGNORAR for parte in archivo.relative_to(raiz).parts):
            continue
        nombre = archivo.name.lower()
        lenguaje = EXTENSIONES.get(archivo.suffix.lower()) or CONFIGURACIONES.get(nombre)
        if lenguaje:
            archivos.append({"ruta": archivo, "relativa": str(archivo.relative_to(raiz)), "lenguaje": lenguaje})
    return archivos


def microservicio_de(relativa: str) -> str:
    partes = Path(relativa).parts
    return partes[0] if len(partes) > 1 else "."
