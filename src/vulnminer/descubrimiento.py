"""Descubrimiento estático y seguro de microservicios y archivos analizables.

Solo se analizan los archivos que pertenecen a un microservicio. Un microservicio es una SUBCARPETA del proyecto
(nunca la raíz) que cumple al menos una de estas condiciones:

1. tiene un marcador de servicio (Dockerfile, package.json, requirements.txt, pyproject.toml...);
2. un docker-compose del proyecto la usa como `build` o `context`;
3. cuelga directamente de una carpeta contenedora (`services/<nombre>`, `apps/<nombre>`...);
4. es una carpeta de código compartido (`common/`, `shared/`, `lib/`) en la raíz escaneada: cuenta como un servicio
   más para que, p. ej., la autenticación común no quede sin analizar.

Los Dockerfile y docker-compose sueltos en la raíz describen el despliegue de los servicios y se analizan como
`RAIZ_SERVICIO`. El resto de archivos (scripts, pruebas, el código de una herramienta que no está organizada en
servicios, como el propio repositorio de vulnminer) quedan fuera del análisis y solo se cuentan.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

EXTENSIONES = {".py": "python", ".js": "javascript", ".jsx": "javascript",
               ".mjs": "javascript", ".ts": "typescript", ".tsx": "typescript", ".java": "java"}
CONFIGURACIONES = {"dockerfile": "dockerfile", "docker-compose.yml": "docker-compose",
                   "docker-compose.yaml": "docker-compose", "compose.yml": "docker-compose",
                   "compose.yaml": "docker-compose", "openapi.yml": "openapi",
                   "openapi.yaml": "openapi", "requirements.txt": "dependencias",
                   "package.json": "dependencias", "pom.xml": "dependencias", "build.gradle": "dependencias",
                   "application.yml": "config-spring", "application.yaml": "config-spring",
                   "application.properties": "config-spring"}
# Se descubren y se cuentan, pero NO se mandan al modelo: en el dataset de entrenamiento no hay ningún fragmento de
# estos tipos (`docs/datos/dataset_v1.md`), así que cualquier etiqueta que diera sería ruido. Las dependencias
# (A03, cadena de suministro) están declaradas como no evaluadas; Java no es uno de los dos lenguajes cubiertos.
LENGUAJES_SIN_MODELO = {"openapi", "dependencias", "config-spring", "java"}
IGNORAR = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build"}

# Un archivo de esta lista en una subcarpeta indica que esa carpeta es la raíz de un servicio.
MARCADORES = {"dockerfile", "package.json", "requirements.txt", "pyproject.toml", "setup.py", "pom.xml",
              "build.gradle", "go.mod"}
# Carpetas que suelen agrupar varios servicios: `services/user-service/...` es el servicio «services/user-service».
CONTENEDORES = {"services", "microservices", "servicios", "apps", "packages"}
# Código que usan varios servicios. Si cuelga de la raíz escaneada (`vulnminer scan servicios` con `servicios/common/`)
# no es una subcarpeta con marcador ni la construye un compose, y sin esto quedaría fuera: un cambio en él no se analizaría.
COMPARTIDAS = {"common", "shared", "lib", "libs"}
RAIZ_SERVICIO = "(raíz)"  # Dockerfile y docker-compose sueltos en la raíz del proyecto
LENGUAJES_DE_RAIZ = {"dockerfile", "docker-compose"}  # lo único de la raíz que se analiza
COMPOSE = {"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}
# `build: ./user-service` o, en forma larga, `context: ./user-service` (no se ejecuta ni se importa nada).
_RE_CONTEXTO = re.compile(r"^[ \t]*(?:build|context)[ \t]*:[ \t]*['\"]?([^'\"\s#{}]+)", re.M)


def _es_dockerfile(nombre: str) -> bool:
    """`Dockerfile.node`, `Dockerfile.python`, `api.dockerfile`... (nombre en minúsculas): variantes de un Dockerfile."""
    return nombre.startswith("dockerfile.") or nombre.endswith(".dockerfile")


def detectar_raiz(ruta: Path) -> Path:
    ruta = ruta.resolve()
    return ruta if ruta.is_dir() else ruta.parent


def _contextos_compose(raiz: Path, composes: list[Path]) -> set[tuple[str, ...]]:
    """Carpetas que los docker-compose del proyecto construyen como servicios (relativas a la raíz)."""
    carpetas: set[tuple[str, ...]] = set()
    for compose in composes:
        try:
            texto = compose.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for valor in _RE_CONTEXTO.findall(texto):
            if "://" in valor or valor.startswith("$"):  # contextos remotos o con variables: no se resuelven
                continue
            destino = Path(os.path.normpath(compose.parent / valor))
            try:
                partes = destino.relative_to(raiz).parts
            except ValueError:  # fuera del proyecto
                continue
            if partes and not any(parte in IGNORAR for parte in partes):
                carpetas.add(partes)
    return carpetas


def descubrir(ruta: Path) -> list[dict]:
    """Archivos del proyecto. Cada uno trae `ruta`, `relativa` (con «/»), `lenguaje` y `microservicio`.

    `microservicio` es None en los archivos que no pertenecen a ningún microservicio: se cuentan pero no se
    analizan.
    """
    raiz = detectar_raiz(ruta)
    archivos: list[dict] = []
    servicios: set[tuple[str, ...]] = set()
    composes: list[Path] = []
    for carpeta, subcarpetas, nombres in os.walk(raiz):
        subcarpetas[:] = sorted(d for d in subcarpetas if d not in IGNORAR)  # no se recorre node_modules, .git...
        base = Path(carpeta)
        partes_carpeta = base.relative_to(raiz).parts
        for nombre_archivo in sorted(nombres):
            archivo = base / nombre_archivo
            if not archivo.is_file():
                continue
            nombre = nombre_archivo.lower()
            if nombre in MARCADORES and partes_carpeta:
                servicios.add(partes_carpeta)
            if len(partes_carpeta) >= 2 and partes_carpeta[0].lower() in CONTENEDORES:
                servicios.add(partes_carpeta[:2])
            if partes_carpeta and partes_carpeta[0].lower() in COMPARTIDAS:
                servicios.add(partes_carpeta[:1])
            if nombre in COMPOSE:
                composes.append(archivo)
            lenguaje = (EXTENSIONES.get(archivo.suffix.lower()) or CONFIGURACIONES.get(nombre)
                        or ("dockerfile" if _es_dockerfile(nombre) else None))
            if lenguaje:
                archivos.append({"ruta": archivo, "relativa": "/".join(partes_carpeta + (nombre_archivo,)),
                                 "lenguaje": lenguaje})
    servicios |= _contextos_compose(raiz, composes)
    for item in archivos:
        item["microservicio"] = microservicio_de(item["relativa"], servicios, item["lenguaje"])
    archivos.sort(key=lambda a: a["relativa"])
    return archivos


def microservicio_de(relativa: str, servicios=frozenset(), lenguaje: str | None = None) -> str | None:
    """Microservicio al que pertenece un archivo, o None si no pertenece a ninguno.

    1. La carpeta de servicio más profunda que lo contiene (`servicios`, ver `descubrir`).
    2. Un Dockerfile o docker-compose suelto en la raíz es `RAIZ_SERVICIO` (el despliegue de los servicios).
    3. Cualquier otro archivo queda fuera.
    """
    carpetas = tuple(relativa.split("/")[:-1])
    for n in range(len(carpetas), 0, -1):
        if carpetas[:n] in servicios:
            return "/".join(carpetas[:n])
    if not carpetas and lenguaje in LENGUAJES_DE_RAIZ:
        return RAIZ_SERVICIO
    return None


def listar_microservicios(archivos: list[dict]) -> list[str]:
    """Microservicios distintos. Ni los archivos de la raíz ni los que quedan fuera cuentan como servicio."""
    return sorted({a["microservicio"] for a in archivos if a.get("microservicio")} - {RAIZ_SERVICIO})
