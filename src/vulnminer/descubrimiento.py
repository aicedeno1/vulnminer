"""Descubrimiento estático y seguro de microservicios y archivos analizables.

Solo se analizan los archivos que pertenecen a un microservicio. Un microservicio es una SUBCARPETA del proyecto
(nunca la raíz) que cumple al menos una de estas condiciones:

1. tiene un marcador de servicio (Dockerfile, package.json, requirements.txt, pyproject.toml...);
2. un docker-compose del proyecto la usa como `build` o `context`;
3. cuelga directamente de una carpeta contenedora (`services/<nombre>`, `apps/<nombre>`...).

Los Dockerfile y docker-compose sueltos en la raíz describen el despliegue de los servicios y se analizan como
`RAIZ_SERVICIO`. El resto de archivos (scripts, pruebas, el código de una herramienta que no está organizada en
servicios, como el propio repositorio de vulnminer) quedan fuera del análisis y solo se cuentan. Con
`incluir_todo=True` (opción `--analyze-all` de la CLI) el código que queda fuera se agrupa en `SIN_SERVICIO` y se
analiza: sirve para monolitos y para aplicaciones sin marcador de servicio (p. ej. PyGoat).

Dentro de un microservicio hay archivos de código que no son del servicio y que dan ruido (librerías minificadas, código de
terceros, JavaScript de recursos del navegador en `static/`, `public/` o `assets/`, pruebas, migraciones, código generado).
`descubrir` los marca con `excluido` (el motivo) y la CLI no los analiza salvo con `--no-exclude`, pero los cuenta y los informa.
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
RAIZ_SERVICIO = "(raíz)"  # Dockerfile y docker-compose sueltos en la raíz del proyecto
SIN_SERVICIO = "(sin servicio)"  # código fuera de los microservicios; solo con incluir_todo=True
LENGUAJES_DE_RAIZ = {"dockerfile", "docker-compose"}  # lo único de la raíz que se analiza
LENGUAJES_DE_CODIGO = {"python", "javascript", "typescript", "java"}

# Exclusiones (solo archivos de código): ruido que no es del servicio. Se miden en `scripts/banco_fiabilidad.py`.
CARPETAS_VENDOR = {"vendor", "vendors", "third_party", "third-party", "thirdparty", "bower_components", "site-packages"}
CARPETAS_PRUEBAS = {"test", "tests", "__tests__", "spec", "specs", "e2e", "cypress", "__mocks__", "fixtures", "testdata"}
CARPETAS_MIGRACIONES = {"migrations", "alembic"}
_RE_PRUEBA = re.compile(r"^(?:test_.*\.py|.*_test\.py|conftest\.py|.*\.(?:test|spec)\.[cm]?[jt]sx?)$", re.I)
_RE_MINIFICADO = re.compile(r"[.-]min\.[cm]?js$|\.(?:bundle|chunk)\.[cm]?js$", re.I)
_RE_GENERADO = re.compile(r"_pb2(?:_grpc)?\.py$|\.generated\.[jt]sx?$|\.d\.ts$", re.I)
# JavaScript y TypeScript dentro de estas carpetas son recursos del navegador (jquery, bootstrap, three.js…), no código del
# servicio. Solo JS/TS: un Python en `static/` no se toca. Se midió en `docs/modelo/ampliacion_banco.md`: en 7 de 11 aplicaciones
# vulnerables de prueba, entre el 42 % y el 94 % de las líneas eran librerías de terceros sin minificar ni en `vendor/`.
CARPETAS_ESTATICAS = {"static", "staticfiles", "public", "assets"}
# Librerías de terceros por nombre de archivo, en cualquier carpeta (`jquery-3.3.1.js`, `jquery.sparkline.js`,
# `materialize.js`…). Solo nombres que no suelen ser código propio: `bootstrap.js`, `three.js` o `angular.js` pueden ser el arranque
# de la aplicación, y se excluyen únicamente dentro de `CARPETAS_ESTATICAS`.
_RE_LIBRERIA = re.compile(r"^(?:jquery|materialize|owl\.carousel|raphael|modernizr|select2|datatables|fullcalendar|tinymce|ckeditor|"
                          r"lodash|underscore)(?:[.-][\w.-]*)?\.[cm]?js$", re.I)
MOTIVOS_EXCLUSION = ("minificado", "vendor", "pruebas", "migraciones", "generado", "estaticos", "libreria")
COMPOSE = {"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}
# `build: ./user-service` o, en forma larga, `context: ./user-service` (no se ejecuta ni se importa nada).
_RE_CONTEXTO = re.compile(r"^[ \t]*(?:build|context)[ \t]*:[ \t]*['\"]?([^'\"\s#{}]+)", re.M)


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


def _parece_minificado(ruta: Path) -> bool:
    """Una línea de más de 1000 caracteres, o líneas de 200 de promedio, en los primeros 20 000 caracteres."""
    try:
        with ruta.open("r", encoding="utf-8", errors="replace") as f:
            cabecera = f.read(20000)
    except OSError:
        return False
    lineas = cabecera.splitlines()
    if not lineas:
        return False
    return max(len(l) for l in lineas) > 1000 or (len(cabecera) > 2000 and len(cabecera) / len(lineas) > 200)


def motivo_exclusion(partes_carpeta: tuple[str, ...], nombre: str, lenguaje: str | None, ruta: Path | None = None) -> str | None:
    """Por qué un archivo de código no se analiza aunque esté en un microservicio (None si se analiza).

    Solo aplica a código (`LENGUAJES_DE_CODIGO`): los Dockerfile, compose y demás configuraciones nunca se excluyen.
    `ruta` es opcional: sin ella no se mira el contenido para detectar código minificado.
    """
    if lenguaje not in LENGUAJES_DE_CODIGO:
        return None
    carpetas = {p.lower() for p in partes_carpeta}
    if _RE_MINIFICADO.search(nombre):
        return "minificado"
    if carpetas & CARPETAS_VENDOR:
        return "vendor"
    if carpetas & CARPETAS_PRUEBAS or _RE_PRUEBA.match(nombre):
        return "pruebas"
    if carpetas & CARPETAS_MIGRACIONES:
        return "migraciones"
    if _RE_GENERADO.search(nombre):
        return "generado"
    if ruta is not None and lenguaje in {"javascript", "typescript"} and _parece_minificado(ruta):
        return "minificado"
    if lenguaje in {"javascript", "typescript"}:
        if _RE_LIBRERIA.match(nombre):
            return "libreria"
        if carpetas & CARPETAS_ESTATICAS:
            return "estaticos"
    return None


def descubrir(ruta: Path, incluir_todo: bool = False) -> list[dict]:
    """Archivos del proyecto. Cada uno trae `ruta`, `relativa` (con «/»), `lenguaje`, `microservicio` y `excluido`.

    `microservicio` es None en los archivos que no pertenecen a ningún microservicio: se cuentan pero no se
    analizan (salvo con `incluir_todo`, que agrupa el código suelto en `SIN_SERVICIO`). `excluido` es el motivo por el
    que un archivo de código no se analiza (`MOTIVOS_EXCLUSION`) o None.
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
            if nombre in COMPOSE:
                composes.append(archivo)
            lenguaje = EXTENSIONES.get(archivo.suffix.lower()) or CONFIGURACIONES.get(nombre)
            if lenguaje:
                archivos.append({"ruta": archivo, "relativa": "/".join(partes_carpeta + (nombre_archivo,)),
                                 "lenguaje": lenguaje,
                                 "excluido": motivo_exclusion(partes_carpeta, nombre_archivo, lenguaje, archivo)})
    servicios |= _contextos_compose(raiz, composes)
    for item in archivos:
        item["microservicio"] = microservicio_de(item["relativa"], servicios, item["lenguaje"], incluir_todo)
    archivos.sort(key=lambda a: a["relativa"])
    return archivos


def microservicio_de(relativa: str, servicios=frozenset(), lenguaje: str | None = None,
                     incluir_todo: bool = False) -> str | None:
    """Microservicio al que pertenece un archivo, o None si no pertenece a ninguno.

    1. La carpeta de servicio más profunda que lo contiene (`servicios`, ver `descubrir`).
    2. Un Dockerfile o docker-compose suelto en la raíz es `RAIZ_SERVICIO` (el despliegue de los servicios).
    3. Con `incluir_todo`, el código fuente suelto es `SIN_SERVICIO`.
    4. Cualquier otro archivo queda fuera.
    """
    carpetas = tuple(relativa.split("/")[:-1])
    for n in range(len(carpetas), 0, -1):
        if carpetas[:n] in servicios:
            return "/".join(carpetas[:n])
    if not carpetas and lenguaje in LENGUAJES_DE_RAIZ:
        return RAIZ_SERVICIO
    if incluir_todo and lenguaje in LENGUAJES_DE_CODIGO:
        return SIN_SERVICIO
    return None


def listar_microservicios(archivos: list[dict]) -> list[str]:
    """Microservicios distintos. Ni los archivos de la raíz ni los que quedan fuera cuentan como servicio.

    `SIN_SERVICIO` (solo existe con `incluir_todo`) sí cuenta: así un monolito se puede analizar sin una carpeta
    contenedora.
    """
    return sorted({a["microservicio"] for a in archivos if a.get("microservicio")} - {RAIZ_SERVICIO})
