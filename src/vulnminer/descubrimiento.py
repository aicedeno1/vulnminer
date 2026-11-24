"""Descubrimiento estático y seguro de microservicios y archivos analizables."""
from __future__ import annotations

from pathlib import Path

EXTENSIONES = {".py": "python", ".js": "javascript", ".jsx": "javascript",
               ".mjs": "javascript", ".ts": "typescript", ".tsx": "typescript"}
CONFIGURACIONES = {"dockerfile": "dockerfile", "docker-compose.yml": "docker-compose",
                   "docker-compose.yaml": "docker-compose", "openapi.yml": "openapi",
                   "openapi.yaml": "openapi", "requirements.txt": "dependencias",
                   "package.json": "dependencias"}
# Se descubren y se cuentan, pero NO se mandan al modelo: en el dataset de entrenamiento no hay ningún fragmento de
# estos tipos (`docs/dataset_v0.md`), así que cualquier etiqueta que diera sería ruido. Las dependencias
# (A03, cadena de suministro) están declaradas como no evaluadas.
LENGUAJES_SIN_MODELO = {"openapi", "dependencias"}
IGNORAR = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build"}

# Un archivo de esta lista en una carpeta indica que esa carpeta es la raíz de un servicio.
MARCADORES = {"dockerfile", "package.json", "requirements.txt", "pyproject.toml", "setup.py", "pom.xml",
              "build.gradle", "go.mod"}
# Carpetas que suelen agrupar varios servicios: `services/user-service/...` es el servicio «services/user-service».
CONTENEDORES = {"services", "microservices", "servicios", "apps", "packages"}
RAIZ_SERVICIO = "(raíz)"  # archivos sueltos en la raíz del proyecto (docker-compose.yml, etc.)


def detectar_raiz(ruta: Path) -> Path:
    ruta = ruta.resolve()
    return ruta if ruta.is_dir() else ruta.parent


def descubrir(ruta: Path) -> list[dict]:
    """Archivos analizables del proyecto. Cada uno trae `ruta`, `relativa` (con «/»), `lenguaje` y `microservicio`."""
    raiz = detectar_raiz(ruta)
    archivos: list[dict] = []
    con_marcador: set[tuple[str, ...]] = set()
    for archivo in sorted(raiz.rglob("*")):
        if not archivo.is_file():
            continue
        partes = archivo.relative_to(raiz).parts
        if any(parte in IGNORAR for parte in partes):
            continue
        nombre = archivo.name.lower()
        if nombre in MARCADORES:
            con_marcador.add(partes[:-1])
        lenguaje = EXTENSIONES.get(archivo.suffix.lower()) or CONFIGURACIONES.get(nombre)
        if lenguaje:
            archivos.append({"ruta": archivo, "relativa": "/".join(partes), "lenguaje": lenguaje})
    for item in archivos:
        item["microservicio"] = microservicio_de(item["relativa"], con_marcador, raiz.name)
    return archivos


def microservicio_de(relativa: str, con_marcador=frozenset(), nombre_raiz: str = ".") -> str:
    """Nombre del microservicio al que pertenece un archivo.

    1. La carpeta más profunda que lo contiene y tiene un marcador (Dockerfile, package.json, requirements.txt...).
    2. Si solo la raíz tiene marcador, todo el proyecto es un único servicio (se llama como la carpeta del proyecto).
    3. Si cuelga de una carpeta contenedora (`services/`, `apps/`...): `contenedor/nombre`.
    4. Si no, la carpeta de primer nivel; los archivos sueltos de la raíz son `RAIZ_SERVICIO`.
    """
    carpetas = tuple(relativa.split("/")[:-1])
    en_subcarpetas = {m for m in con_marcador if m}
    for n in range(len(carpetas), 0, -1):
        if carpetas[:n] in en_subcarpetas:
            return "/".join(carpetas[:n])
    if not en_subcarpetas and () in con_marcador:
        return nombre_raiz or "."
    if len(carpetas) >= 2 and carpetas[0].lower() in CONTENEDORES:
        return "/".join(carpetas[:2])
    return carpetas[0] if carpetas else RAIZ_SERVICIO


def listar_microservicios(archivos: list[dict]) -> list[str]:
    """Microservicios distintos. Los archivos sueltos de la raíz solo cuentan como servicio si no hay otro."""
    servicios = sorted({a["microservicio"] for a in archivos})
    if len(servicios) > 1 and RAIZ_SERVICIO in servicios:
        servicios.remove(RAIZ_SERVICIO)
    return servicios
