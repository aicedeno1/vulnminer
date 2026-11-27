"""Fragmentación del código y limpieza de comentarios.

Este módulo lo usan DOS consumidores y debe ser el mismo para los dos:
  * el dataset (scripts/construir_dataset_v0.py), para cortar los archivos de las fuentes en registros;
  * la CLI (tarea S6), que debe cortar el proyecto analizado en fragmentos «del mismo tamaño» que el dataset.

Un fragmento es un bloque de código: una función o método, o un grupo de sentencias seguidas sin línea en
blanco. Los bloques de más de MAX_LINEAS se parten por líneas en blanco. Los archivos de configuración
(Dockerfile, docker-compose) son un solo fragmento.

Los comentarios se quitan del texto del fragmento: en las fuentes, la etiqueta («# $ Alert», «# GOOD»,
«# bad») viaja escrita en los comentarios y un modelo la aprendería en vez de aprender el código.
Solo se lee texto: no se ejecuta ni se importa nada de lo analizado.
"""
from __future__ import annotations

import ast
import io
import re
import textwrap
import tokenize
import warnings
from dataclasses import dataclass

MAX_LINEAS = 60
MAX_LINEAS_CONFIG = 80
LENGUAJES_CONFIG = {"dockerfile", "docker-compose", "openapi"}
LENGUAJES_C = {"javascript", "typescript"}


@dataclass(frozen=True)
class Fragmento:
    inicio: int  # primera línea, base 1
    fin: int  # última línea, base 1, inclusive
    texto: str  # texto ORIGINAL (con comentarios); usar quitar_comentarios() antes de modelar


# --------------------------------------------------------------------------------------- marcas de etiqueta
# Marcas que ponen las herramientas de las que sale el dataset (CodeQL, Bandit). Solo sirven para ETIQUETAR.
RE_ALERTA = re.compile(
    r"(?:#|//|/\*)[^\n]*?\$\s*Alert"
    r"|(?:#|//)\s*(?:NOT OK|BAD)\b"
    r"|(?:#|//)\s*(?:vulnerable|insecure)\b"
    r"|(?:#|//)\s*bad\b",
    re.I,
)
RE_SEGURO = re.compile(r"(?:#|//)\s*(?:GOOD|OK|OKAY|SAFE|SECURE)\b", re.I)  # «unrelated» (Bandit) NO es «seguro»
# Casos que la propia herramienta reconoce como falsos negativos o positivos: la etiqueta es ambigua.
RE_ESPECIAL = re.compile(
    r"(?:#|//)[^\n]*\$\s*(?:MISSING|SPURIOUS)\b"
    r"|(?:#|//)\s*(?:GOOD|OK)\b[^\n]*(?:false positive|spurious|\bFP\b)"
    r"|(?:#|//)\s*(?:BAD|NOT OK)\b[^\n]*(?:false negative|missing|not detected)",
    re.I,
)


def contar_marcas(texto: str) -> dict:
    """Cuenta líneas con marca de alerta, de seguro y ambiguas (cada línea cuenta una sola vez)."""
    alerta = seguro = especial = 0
    for linea in texto.splitlines():
        if RE_ESPECIAL.search(linea):
            especial += 1
        elif RE_ALERTA.search(linea):
            alerta += 1
        elif RE_SEGURO.search(linea):
            seguro += 1
    return {"alerta": alerta, "seguro": seguro, "especial": especial}


# ------------------------------------------------------------------------------- normalización para el modelo
# Partes de identificador que regalan la etiqueta en las fuentes (bad1, goodPath, vuln_app, unsafeQuery…). Se compara
# PARTE a parte (snake_case y camelCase), no por prefijo: «badge» o «goodbye» no se tocan.
PALABRAS_DELATORAS = {"bad", "good", "weak", "vuln", "vulnerable", "vulnerability", "dangerous", "unsafe", "insecure",
                      "exploit", "evil", "malicious", "attacker", "hardcoded"}
# APIs reales que contienen esas palabras y SÍ son señal legítima (no se enmascaran).
_NO_ENMASCARAR = ("badrequest", "weakmap", "weakset", "weakref", "weakkey", "weakvalue", "unsafe_load", "unsafeloader")
_RE_IDENT = re.compile(r"[A-Za-z_$][\w$]*")
_RE_PARTES = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")


def _delata(ident: str) -> bool:
    bajo = ident.lower()
    return (not any(n in bajo for n in _NO_ENMASCARAR)
            and any(p.lower() in PALABRAS_DELATORAS for p in _RE_PARTES.findall(ident)))


def tiene_nombre_delator(texto: str) -> bool:
    return any(_delata(m.group()) for m in _RE_IDENT.finditer(texto))


def enmascarar(texto: str) -> str:
    """Quita los identificadores con una parte delatora (`bad_input`, `goodPath`, `isVuln`).

    Se BORRAN en vez de cambiarse por un marcador: medido en el dataset v1, un marcador fijo aparecía sobre todo en
    fragmentos vulnerables y el modelo lo aprendía como señal (la fuga solo cambiaba de nombre).
    """
    return _RE_IDENT.sub(lambda m: "" if _delata(m.group()) else m.group(), texto)


def normalizar_codigo(texto: str) -> str:
    """Entrada del modelo: enmascara nombres delatores, pasa a minúsculas y reduce todo espacio a uno solo.

    Es el `preprocessor` del TF-IDF del artefacto, así que entrenamiento y CLI aplican EXACTAMENTE lo mismo sin
    tocar la CLI. Reducir espacios hace equivalentes los métodos aplanados en una línea (CVEfixes) y los fragmentos
    multilínea que corta la CLI. Debe seguir siendo una función de módulo (joblib la guarda por referencia).
    """
    return re.sub(r"\s+", " ", enmascarar(texto)).strip().lower()


# ------------------------------------------------------------------------------------- comentarios (C-like)
_ANTES_DE_REGEX = set("(,=:[!&|?{};+-*%~^")  # sin «<» ni «>»: «</script>» y «/>» de JSX no son regex
_PALABRAS_ANTES_DE_REGEX = {"return", "typeof", "case", "in", "of", "new", "delete", "void", "throw", "else", "do",
                            "yield", "await"}


def _escanear_c(texto: str):
    """Recorre JS/TS una vez. Devuelve (texto sin comentarios, profundidad de llaves al final de cada línea).

    Respeta cadenas '…', "…" y `…` (con sus «${ … }»), y literales de expresión regular, para no confundir un
    «//» de una URL ni una comilla dentro de /…/ con el inicio de un comentario o de una cadena.
    Es una aproximación, suficiente para cortar y limpiar; no es un analizador completo de JavaScript.
    """
    salida: list[str] = []
    prof: list[int] = []
    profundidad = 0
    plantillas: list[int] = []  # profundidad a la que se abrió cada «${» pendiente de cerrar
    estado = None  # None | "'" | '"' | "`" | "bloque"
    ultimo, palabra = "", ""  # último carácter significativo y palabra que lo precede (para detectar regex)
    i, n = 0, len(texto)
    while i < n:
        c = texto[i]
        sig = texto[i + 1] if i + 1 < n else ""
        if estado is None:
            if c == "/" and sig == "/":
                j = texto.find("\n", i)
                i = n if j == -1 else j
                continue
            if c == "/" and sig == "*":
                estado = "bloque"
                i += 2
                continue
            if c == "/" and sig != ">" and (ultimo == "" or ultimo in _ANTES_DE_REGEX
                                            or palabra in _PALABRAS_ANTES_DE_REGEX):
                j, en_clase = i + 1, False  # ¿literal de regex? hasta la «/» sin escapar, en la misma línea
                while j < n and texto[j] != "\n":
                    d = texto[j]
                    if d == "\\":
                        j += 2
                        continue
                    if d == "[":
                        en_clase = True
                    elif d == "]":
                        en_clase = False
                    elif d == "/" and not en_clase:
                        break
                    j += 1
                if j < n and texto[j] == "/":
                    salida.append(texto[i:j + 1])
                    i, ultimo, palabra = j + 1, "/", ""
                    continue
            if c in "'\"`":
                estado = c
            elif c in "{([":
                profundidad += 1
            elif c in "})]":
                if c == "}" and plantillas and profundidad == plantillas[-1]:
                    plantillas.pop()  # cierra un «${ … }»: se vuelve a la plantilla
                    profundidad -= 1
                    estado = "`"
                    salida.append(c)
                    i += 1
                    continue
                profundidad = max(0, profundidad - 1)
            if c == "\n":
                prof.append(profundidad)
            if c.isalnum() or c in "_$":
                palabra = palabra + c if (palabra and (texto[i - 1].isalnum() or texto[i - 1] in "_$")) else c
            elif not c.isspace():
                palabra = ""
            if not c.isspace():
                ultimo = c
            salida.append(c)
            i += 1
        elif estado == "bloque":
            if c == "*" and sig == "/":
                estado = None
                i += 2
                continue
            if c == "\n":
                salida.append("\n")
                prof.append(profundidad)
            i += 1
        else:  # dentro de una cadena
            if c == "\\":
                salida.append(c)
                if sig:
                    salida.append(sig)
                    if sig == "\n":
                        prof.append(profundidad)
                i += 2
                continue
            if estado == "`" and c == "$" and sig == "{":
                profundidad += 1
                plantillas.append(profundidad)
                salida.append("${")
                estado = None
                ultimo, palabra = "{", ""
                i += 2
                continue
            if c == estado:
                estado, ultimo, palabra = None, c, ""
            elif c == "\n" and estado != "`":
                estado = None  # cadena sin cerrar: no arrastrar el error a las líneas siguientes
            if c == "\n":
                prof.append(profundidad)
            salida.append(c)
            i += 1
    prof.append(profundidad)
    return "".join(salida), prof


# ------------------------------------------------------------------------------------ comentarios (hash)
def _quitar_hash(lineas: list[str]) -> list[str]:
    """Comentarios «#» de Dockerfile/YAML o de respaldo en Python: línea completa o « #» fuera de comillas."""
    resultado = []
    for linea in lineas:
        corte = None
        for m in re.finditer("#", linea):
            antes = linea[: m.start()]
            if (m.start() == 0 or linea[m.start() - 1].isspace()) and antes.count("'") % 2 == 0 \
                    and antes.count('"') % 2 == 0:
                corte = m.start()
                break
        resultado.append(linea if corte is None else linea[:corte])
    return resultado


def _quitar_python(texto: str) -> list[str]:
    texto = textwrap.dedent(texto)
    lineas = texto.split("\n")
    try:
        comentarios = [t.start for t in tokenize.generate_tokens(io.StringIO(texto).readline)
                       if t.type == tokenize.COMMENT]
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return _quitar_hash(lineas)
    for fila, col in comentarios:
        lineas[fila - 1] = lineas[fila - 1][:col]
    return lineas


def lineas_sin_comentarios(texto: str, lenguaje: str) -> list[str]:
    """Cada línea del texto sin comentarios y sin espacios al final. Devuelve TANTAS líneas como el texto original
    (las que solo tenían comentarios quedan vacías), así la CLI puede ubicar cada línea en el archivo."""
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    if lenguaje == "python":
        lineas = _quitar_python(texto)
    elif lenguaje in LENGUAJES_C:
        lineas = _escanear_c(texto)[0].split("\n")
    else:
        lineas = _quitar_hash(texto.split("\n"))
    return [l.rstrip() for l in lineas]


def quitar_comentarios(texto: str, lenguaje: str) -> str:
    """Devuelve el código sin comentarios, sin líneas vacías y sin espacios al final de línea."""
    return "\n".join(l for l in lineas_sin_comentarios(texto, lenguaje) if l.strip())


# ----------------------------------------------------------------------------------------- fragmentación
def _unidades_python(lineas: list[str]) -> list[tuple[int, int]]:
    """Sentencias de primer nivel (cada función o método por separado). Índices base 0, inclusive."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)  # avisos del código ANALIZADO, no del nuestro
        arbol = ast.parse("\n".join(lineas))
    unidades: list[tuple[int, int]] = []

    def agregar(nodo):
        ini = min([nodo.lineno] + [d.lineno for d in getattr(nodo, "decorator_list", [])])
        while ini - 2 >= 0 and lineas[ini - 2].strip().startswith("#"):  # comentarios pegados arriba
            ini -= 1
        unidades.append((ini - 1, nodo.end_lineno - 1))

    for nodo in arbol.body:
        if isinstance(nodo, ast.ClassDef):
            metodos = [m for m in nodo.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
            for m in metodos or [nodo]:
                agregar(m)
        else:
            agregar(nodo)
    return unidades


def _unidades_c(lineas: list[str]) -> list[tuple[int, int]]:
    """Sentencias de primer nivel de JS/TS: una unidad termina en la línea con código donde las llaves cierran."""
    limpio, prof = _escanear_c("\n".join(lineas))
    limpias = limpio.split("\n")
    unidades, ini = [], None
    for k, (orig, sin) in enumerate(zip(lineas, limpias)):
        if ini is None:
            if not orig.strip():
                continue
            ini = k
        if prof[k] == 0 and sin.strip():
            unidades.append((ini, k))
            ini = None
    if ini is not None:
        unidades.append((ini, len(lineas) - 1))
    return unidades


def _parrafos(lineas: list[str], a: int, b: int) -> list[tuple[int, int]]:
    """Trozos separados por líneas en blanco dentro de lineas[a..b] (base 0)."""
    trozos, ini = [], None
    for k in range(a, b + 1):
        if lineas[k].strip():
            ini = k if ini is None else ini
        elif ini is not None:
            trozos.append((ini, k - 1))
            ini = None
    if ini is not None:
        trozos.append((ini, b))
    return trozos


def partir_por_blancos(texto: str) -> list[Fragmento]:
    """Parte un texto en párrafos (separados por líneas en blanco). Se usa para refinar bloques con etiqueta mixta."""
    lineas = texto.split("\n")
    return [Fragmento(a + 1, b + 1, "\n".join(lineas[a:b + 1])) for a, b in _parrafos(lineas, 0, len(lineas) - 1)]


def _partir_largo(lineas: list[str], a: int, b: int, maximo: int) -> list[tuple[int, int]]:
    """Parte un bloque largo en trozos de hasta `maximo` líneas, cortando donde haya líneas en blanco."""
    trozos, actual = [], None
    for pa, pb in _parrafos(lineas, a, b):
        while pb - pa + 1 > maximo:  # un solo párrafo demasiado largo: corte duro
            if actual:
                trozos.append(actual)
                actual = None
            trozos.append((pa, pa + maximo - 1))
            pa += maximo
        if actual and pb - actual[0] + 1 <= maximo:
            actual = (actual[0], pb)
        else:
            if actual:
                trozos.append(actual)
            actual = (pa, pb)
    if actual:
        trozos.append(actual)
    return trozos


def fragmentar(texto: str, lenguaje: str, max_lineas: int = MAX_LINEAS) -> list[Fragmento]:
    """Corta un archivo en fragmentos. Los archivos de configuración se devuelven enteros."""
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    lineas = texto.split("\n")
    if lenguaje in LENGUAJES_CONFIG:
        return [Fragmento(1, len(lineas), texto)] if texto.strip() else []
    try:
        if lenguaje == "python":
            unidades = _unidades_python(lineas)
        elif lenguaje in LENGUAJES_C:
            unidades = _unidades_c(lineas)
        else:
            raise ValueError(f"lenguaje no soportado: {lenguaje}")
    except SyntaxError:  # no se pudo analizar (p. ej. Python 2): se cae a párrafos
        unidades = _parrafos(lineas, 0, len(lineas) - 1)
    bloques: list[tuple[int, int]] = []
    for a, b in unidades:
        entre = lineas[bloques[-1][1] + 1:a] if bloques else None
        if bloques and not any(not l.strip() for l in entre):
            bloques[-1] = (bloques[-1][0], b)  # sin línea en blanco entre las dos: mismo bloque
        else:
            bloques.append((a, b))
    fragmentos: list[Fragmento] = []
    for a, b in bloques:
        for pa, pb in ([(a, b)] if b - a + 1 <= max_lineas else _partir_largo(lineas, a, b, max_lineas)):
            fragmentos.append(Fragmento(pa + 1, pb + 1, "\n".join(lineas[pa:pb + 1])))
    return fragmentos
