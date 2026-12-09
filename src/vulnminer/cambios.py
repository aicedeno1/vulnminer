"""Modo PR (`--changed-files`): analizar solo los archivos que cambió un pull request.

La lista es la salida de `git diff --name-only <base>...HEAD`: un archivo de texto con una ruta por línea. Esas rutas
son relativas a la raíz del repositorio, que en CI es el directorio actual, y no a la carpeta que se escanea
(`vulnminer scan servicios ...`); por eso cada ruta se busca primero desde el directorio actual y luego desde la ruta
escaneada. Los microservicios se descubren siempre en todo el proyecto: así un archivo modificado se atribuye a su
servicio aunque solo él se analice.

Una ruta de la lista que no corresponde a un archivo descubierto (borrado en el PR, fuera de la ruta escaneada, de un
tipo que no se analiza o con `..` que sale de ella) no se analiza y se cuenta como ignorada. Nunca se lee un archivo
fuera de la ruta escaneada por estar en la lista.
"""
from __future__ import annotations

import os
from pathlib import Path


def leer_lista(ruta: Path) -> list[str]:
    """Rutas de la lista, sin líneas vacías ni repetidas y en el orden en que aparecen.

    Acepta UTF-8 (con o sin BOM) y UTF-16: PowerShell 5 redirige `git diff ... > cambios.txt` en UTF-16.
    """
    datos = Path(ruta).read_bytes()
    try:
        texto = datos.decode("utf-16") if datos[:2] in (b"\xff\xfe", b"\xfe\xff") else datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(f"--changed-files: {ruta} no está en UTF-8 ni en UTF-16") from None
    return list(dict.fromkeys(linea.strip() for linea in texto.splitlines() if linea.strip()))


def _clave(ruta: Path) -> Path:
    """Ruta absoluta normalizada de forma léxica (sin seguir enlaces): `..` no puede salir de la ruta escaneada."""
    return Path(os.path.normpath(ruta))


def seleccionar(archivos: list[dict], entradas: list[str], raiz: Path, cwd: Path | None = None) -> list[dict]:
    """Los archivos descubiertos que aparecen en la lista, en el orden de `archivos`."""
    cwd = (cwd or Path.cwd()).resolve()
    por_ruta = {_clave(a["ruta"]): a for a in archivos}
    elegidos: dict[int, dict] = {}
    for entrada in entradas:
        for base in (cwd, raiz):
            item = por_ruta.get(_clave(base / entrada))
            if item is not None:
                elegidos[id(item)] = item
                break
    return [a for a in archivos if id(a) in elegidos]
