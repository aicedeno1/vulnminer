#!/usr/bin/env python3
"""Dataset v1 (fases Sample/Modify): v0 de confianza alta + CVEfixes + CrossVul + código común de librerías.

Escribe `data/processed/dataset_v1.csv` (mismas columnas que v0, con `particion` en vez de `particion_v0` y `cve_id`
nuevo) y `data/processed/dataset_v1_resumen.json` (cuánto se descartó y por qué). Todo es reproducible con SEMILLA.
Las decisiones y las cifras están en `docs/datos/dataset_v1.md`.

Uso:  python scripts/construir_dataset_v1.py --datos <carpeta data con python/ y javascript/>

Las fuentes crudas NO se versionan (ver docs/datos/dataset_v1.md, sección «De dónde salen»). Las librerías de código común
se leen de lo que haya instalado (paquetes de Python y `npm root -g`); su versión queda anotada en `commit`.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import importlib.util
import io
import json
import re
import subprocess
import sys
import tokenize
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedGroupKFold

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from vulnminer.fragmentos import (fragmentar, normalizar_codigo, quitar_comentarios,  # noqa: E402
                                  tiene_nombre_delator)

V0 = RAIZ / "data" / "processed" / "dataset_v0.csv"
SALIDA = RAIZ / "data" / "processed" / "dataset_v1.csv"
RESUMEN = RAIZ / "data" / "processed" / "dataset_v1_resumen.json"
CONTROLADOS = RAIZ / "data" / "controlados"
TABLA = RAIZ / "docs" / "owasp" / "tabla_cwe_owasp.csv"
warnings.filterwarnings("ignore", category=SyntaxWarning)  # avisos del código ANALIZADO
# StratifiedGroupKFold avisa si un estrato tiene menos filas que pliegues; el coste de `particionar` ya lo controla.
warnings.filterwarnings("ignore", message="The least populated class")

SEMILLA = 0
# Alcance acordado en el CHECKPOINT 1: API3 pasa a «no evaluada» y entra API4 (reemplazo previsto en el Excel).
EVALUADAS = ["A01:2025", "A02:2025", "A04:2025", "A05:2025", "A07:2025",
             "API2:2023", "API4:2023", "API7:2023", "API8:2023"]
# Demasiado genéricos para decir qué patrón hay (o prohibidos por MITRE para mapear).
CWE_GENERICOS = {"CWE-20", "CWE-264", "CWE-254", "CWE-16", "CWE-320", "CWE-19", "CWE-17", "CWE-18"}
# API2 = A07 salvo validación de certificados TLS (criterio del equipo, igual que en v0: la página de API2 solo cita
# CWE-204 y CWE-307, que no aparecen en los datos nuevos).
CWE_A07_SIN_API2 = {"CWE-295", "CWE-296", "CWE-297", "CWE-298", "CWE-299"}
TOPE_CATEGORIA = 450      # filas vulnerables por categoría (incluido v0)
TOPE_CWE = 180            # filas vulnerables por CWE nuevo (≈ 40 % del tope de categoría)
TOPE_REPO = 25            # filas vulnerables nuevas por repositorio
PROPORCION_NO_VUL = 0.40  # objetivo por familia de lenguaje (python, javascript)
MAX_CAMBIOS_CROSSVUL = 3  # más cambios (fragmentos de CrossVul o métodos de un CVE) = refactorización: no se sabe cuál es el vulnerable
COMUNES_POR_ARCHIVO = 3
MAX_METODOS_CVE = 3        # probado 3, 5 y 10 (docs/datos/dataset_v1.md): con más, entra el ruido de commits grandes
POR_PAQUETE = 40          # fragmentos por librería: un grupo grande desequilibra los pliegues de la partición
MIN_LINEAS = 2
MAX_CHARS = 6000
SIMILITUD_CASI_DUPLICADO = 0.90
TOKENS = r"(?u)\b\w[\w.$:/-]*\b"  # el mismo patrón que el TF-IDF del modelo

TEMA_CWE = {
    "CWE-22": "path_traversal", "CWE-23": "path_traversal", "CWE-59": "path_traversal", "CWE-918": "ssrf",
    "CWE-601": "redireccion_abierta", "CWE-352": "csrf", "CWE-200": "exposicion_de_datos",
    "CWE-284": "control_de_acceso", "CWE-285": "control_de_acceso", "CWE-862": "control_de_acceso",
    "CWE-863": "control_de_acceso", "CWE-639": "control_de_acceso", "CWE-89": "inyeccion_sql",
    "CWE-78": "inyeccion_comandos", "CWE-77": "inyeccion_comandos", "CWE-88": "inyeccion_comandos",
    "CWE-94": "inyeccion_codigo", "CWE-95": "inyeccion_codigo", "CWE-79": "xss", "CWE-74": "inyeccion",
    "CWE-116": "inyeccion", "CWE-327": "cripto_debil", "CWE-326": "cripto_debil", "CWE-328": "cripto_debil",
    "CWE-330": "aleatoriedad_insegura", "CWE-338": "aleatoriedad_insegura", "CWE-347": "firma_sin_verificar",
    "CWE-287": "autenticacion", "CWE-613": "sesion", "CWE-384": "sesion", "CWE-798": "credenciales_en_codigo",
    "CWE-295": "certificado_sin_validar", "CWE-400": "consumo_de_recursos", "CWE-770": "consumo_de_recursos",
    "CWE-444": "request_smuggling", "CWE-209": "error_con_informacion", "CWE-611": "xxe",
}
LIBRERIAS_PY = {"flask": "https://github.com/pallets/flask", "werkzeug": "https://github.com/pallets/werkzeug",
                "fastapi": "https://github.com/fastapi/fastapi", "starlette": "https://github.com/encode/starlette",
                "requests": "https://github.com/psf/requests", "jinja2": "https://github.com/pallets/jinja"}
LIBRERIAS_JS = {"express": "https://github.com/expressjs/express", "body-parser": "https://github.com/expressjs/body-parser",
                "cors": "https://github.com/expressjs/cors", "morgan": "https://github.com/expressjs/morgan",
                "jsonwebtoken": "https://github.com/auth0/node-jsonwebtoken", "axios": "https://github.com/axios/axios",
                "router": "https://github.com/pillarjs/router", "send": "https://github.com/pillarjs/send",
                "serve-static": "https://github.com/expressjs/serve-static",
                "finalhandler": "https://github.com/pillarjs/finalhandler",
                "compression": "https://github.com/expressjs/compression", "pg": "https://github.com/brianc/node-postgres",
                "ws": "https://github.com/websockets/ws", "qs": "https://github.com/ljharb/qs",
                "undici": "https://github.com/nodejs/undici"}
LICENCIAS = {"flask": "BSD-3-Clause", "werkzeug": "BSD-3-Clause", "jinja2": "BSD-3-Clause", "qs": "BSD-3-Clause",
             "starlette": "BSD-3-Clause", "requests": "Apache-2.0"}  # el resto (fastapi y las de JS) son MIT
COLUMNAS = ["id", "fuente", "url_fuente", "commit", "licencia", "tipo_origen", "ruta_original", "linea_inicio",
            "linea_fin", "proyecto_origen", "grupo_particion", "particion", "lenguaje", "vulnerable", "tema", "cwe",
            "cwe_origen", "owasp_2025", "api_2023", "confianza_etiqueta", "metodo_etiqueta", "par_id", "cve_id",
            "n_lineas", "hash_codigo", "nombre_delata_etiqueta", "codigo"]

descartes: Counter = Counter()


# ---------------------------------------------------------------------------------------------- utilidades
def plano(texto) -> str:
    return re.sub(r"\s+", " ", str(texto)).strip()


def huella(codigo: str) -> str:
    """Igual que `hash_codigo` de v0: SHA-1 (16 hex) del código con los espacios reducidos a uno."""
    return hashlib.sha1(plano(codigo).encode()).hexdigest()[:16]


def familia(lenguaje: str) -> str:
    return "javascript" if lenguaje in ("javascript", "typescript") else lenguaje


def mapa_cwe() -> dict[str, list[str]]:
    t = pd.read_csv(TABLA, keep_default_na=False)
    return t[t.cwe != ""].groupby("cwe").categoria.apply(lambda s: sorted(set(s))).to_dict()


def categorias(cwe: str, mapa) -> list[str]:
    """Categorías evaluadas de un CWE según la tabla de A5, más API2 por la regla del equipo."""
    if cwe in CWE_GENERICOS:
        return []
    cats = [c for c in mapa.get(cwe, []) if c in EVALUADAS]
    if "A07:2025" in cats and cwe not in CWE_A07_SIN_API2 and "API2:2023" not in cats:
        cats.append("API2:2023")
    return sorted(cats)


def fila(**campos) -> dict:
    codigo = campos["codigo"]
    campos.setdefault("par_id", "")
    campos.setdefault("cve_id", "")
    campos.setdefault("linea_inicio", "")
    campos.setdefault("linea_fin", "")
    cats = campos.pop("cats", [])
    campos["owasp_2025"] = ";".join(c for c in cats if not c.startswith("API"))
    campos["api_2023"] = ";".join(c for c in cats if c.startswith("API"))
    campos["n_lineas"] = len([l for l in codigo.splitlines() if l.strip()])
    campos["hash_codigo"] = huella(codigo)
    campos["nombre_delata_etiqueta"] = int(tiene_nombre_delator(codigo))
    return campos


def tiene_comentario_python(codigo: str) -> bool:
    """En un método aplanado, un `#` real se come el resto de la línea: no se puede limpiar sin adivinar."""
    try:
        return any(t.type == tokenize.COMMENT for t in tokenize.generate_tokens(io.StringIO(codigo).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return True  # no se puede comprobar: se trata como sucio


def limpiar_js_aplanado(codigo: str) -> str | None:
    """Quita `/* */`. Si además hay un `//` real (que en una línea se comería el resto del método), devuelve None."""
    sin = quitar_comentarios(codigo, "javascript")
    solo_bloques = re.sub(r"/\*.*?\*/", " ", codigo, flags=re.S)
    return plano(sin) if plano(sin) == plano(solo_bloques) else None


# ------------------------------------------------------------------------------------------------- fuentes
def leer_v0() -> pd.DataFrame:
    v0 = pd.read_csv(V0, keep_default_na=False)
    api3 = v0.api_2023.str.contains("API3")
    descartes["v0_api3_fuera_de_alcance"] += int(api3.sum())
    v0 = v0[~api3].drop(columns=["particion_v0"]).copy()
    v0["cve_id"] = ""
    v0["nombre_delata_etiqueta"] = v0.codigo.map(lambda c: int(tiene_nombre_delator(c)))
    return v0


def leer_cvefixes(ruta: Path, lenguaje: str, mapa) -> tuple[list[dict], list[dict]]:
    """Métodos «tocados por el commit de corrección». `patch` NO está alineado con su fila (ver docs/datos/dataset_v1.md):
    el par corregido se busca dentro del mismo repositorio por similitud."""
    d = pd.read_csv(ruta, usecols=["vul_code", "patch", "method_name", "file_name", "repo_url", "cve_id", "cwe_id"])
    n = len(d)
    filtros = [
        ("minificado", d.file_name.str.contains(r"\.min\.", case=False, na=False)),
        ("test", d.method_name.str.contains("test", case=False, na=False)
         | d.file_name.str.contains("test|spec", case=False, na=False)),
        ("cwe_nvd_sin_informacion", d.cwe_id.isna() | d.cwe_id.str.startswith("NVD-CWE", na=False)),
        ("longitud_fuera_de_rango", ~d.vul_code.str.len().between(40, MAX_CHARS)),
    ]
    quitar = pd.Series(False, index=d.index)
    for motivo, mascara in filtros:
        descartes[f"cvefixes_{lenguaje}_{motivo}"] += int((mascara & ~quitar).sum())
        quitar |= mascara
    d = d[~quitar].copy()
    # Como en CrossVul: si la corrección toca más de MAX_METODOS_CVE métodos (sin contar tests), es una refactorización y
    # no se sabe cuál es el vulnerable. Ej.: CVE-2022-0939 de calibre-web toca 112 métodos, todos con CWE-918.
    metodos = d.groupby(["repo_url", "cve_id"]).method_name.transform("nunique")
    grande = metodos > MAX_METODOS_CVE
    descartes[f"cvefixes_{lenguaje}_commit_con_demasiados_metodos"] += int(grande.sum())
    d = d[~grande]
    if lenguaje == "python":
        sucio = d.vul_code.map(tiene_comentario_python)
        descartes["cvefixes_python_comentario_no_limpiable"] += int(sucio.sum())
        d = d[~sucio]
        d["codigo"] = d.vul_code.map(plano)
    else:
        d["codigo"] = d.vul_code.map(limpiar_js_aplanado)
        descartes["cvefixes_javascript_comentario_no_limpiable"] += int(d.codigo.isna().sum())
        d = d.dropna(subset=["codigo"])
    # Un «vulnerable» idéntico a algún patch es un método que la corrección no cambió.
    parches = set(pd.read_csv(ruta, usecols=["patch"]).patch.map(plano))
    igual = d.codigo.isin(parches)
    descartes[f"cvefixes_{lenguaje}_igual_a_un_patch"] += int(igual.sum())
    d = d[~igual].drop_duplicates("codigo")
    d["cats"] = d.cwe_id.map(lambda c: categorias(c, mapa))
    sin = d.cats.map(len) == 0
    descartes[f"cvefixes_{lenguaje}_sin_categoria_evaluada"] += int(sin.sum())
    d = d[~sin]
    corregidos = realinear(d, lenguaje)
    vul = [fila(fuente="cvefixes", url_fuente=r.repo_url, commit="", licencia="CC-BY-4.0",
                tipo_origen="metodo_de_commit_de_correccion", ruta_original=r.file_name,
                proyecto_origen=r.repo_url, grupo_particion=r.repo_url, lenguaje=lenguaje, vulnerable=1,
                tema=TEMA_CWE.get(r.cwe_id, "otro"), cwe=r.cwe_id, cwe_origen="fuente", cats=r.cats,
                confianza_etiqueta="media", metodo_etiqueta="metodo_tocado_por_la_correccion",
                par_id=corregidos.get(i, ("", ""))[1], cve_id=r.cve_id, codigo=r.codigo)
           for i, r in d.iterrows()]
    nov = [fila(fuente="cvefixes", url_fuente=d.at[i, "repo_url"], commit="", licencia="CC-BY-4.0",
                tipo_origen="metodo_de_commit_de_correccion", ruta_original=d.at[i, "file_name"],
                proyecto_origen=d.at[i, "repo_url"], grupo_particion=d.at[i, "repo_url"], lenguaje=lenguaje,
                vulnerable=0, tema="corregido", cwe=d.at[i, "cwe_id"], cwe_origen="fuente",
                confianza_etiqueta="corregida", metodo_etiqueta="version_corregida_realineada", par_id=par,
                cve_id=d.at[i, "cve_id"], codigo=cod)
           for i, (cod, par) in corregidos.items()]
    print(f"  CVEfixes {lenguaje}: {n} filas -> {len(vul)} vulnerables, {len(nov)} corregidas realineadas")
    return vul, nov


def realinear(d: pd.DataFrame, lenguaje: str) -> dict:
    """Busca, dentro del mismo repo, el `patch` que es la versión corregida de cada método (coseno ≥ 0,6 y
    difflib ≥ 0,7, distinto del original y sin comentarios). Devuelve {índice: (código corregido, par_id)}."""
    import difflib
    from sklearn.metrics.pairwise import cosine_similarity
    salida = {}
    for repo, g in d.groupby("repo_url"):
        pats = [p for p in dict.fromkeys(g.patch.map(plano)) if p]
        if not pats:
            continue
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit(list(g.codigo) + pats)
        sim = cosine_similarity(vec.transform(g.codigo), vec.transform(pats))
        for (i, r), fila_sim in zip(g.iterrows(), sim):
            for j in np.argsort(-fila_sim)[:3]:
                p = pats[j]
                if fila_sim[j] < 0.6 or p == r.codigo:
                    continue
                if lenguaje == "python" and tiene_comentario_python(p):
                    continue
                if lenguaje == "javascript":
                    p = limpiar_js_aplanado(p)
                    if p is None:
                        continue
                if difflib.SequenceMatcher(None, r.codigo, p, autojunk=False).ratio() >= 0.7:
                    salida[i] = (p, f"cvefixes:{huella(r.codigo)}")
                    break
    return salida


def leer_crossvul(ruta: Path, mapa) -> tuple[list[dict], list[dict], list[dict]]:
    """Archivos Python completos (vulnerable y corregido). Se fragmentan con el mismo módulo que la CLI y se comparan:
    cambiados = vulnerable/corregido; sin cambios = código común de un proyecto real."""
    e = pd.read_csv(ruta)
    cv = e[(e.source == "crossvul") & (e.language.str.lower() == "python")].drop_duplicates("vulnerable_code")
    vul, corr, comun = [], [], []
    for r in cv.itertuples():
        cats = categorias(r.cwe_id, mapa)
        if not cats:
            descartes["crossvul_sin_categoria_evaluada"] += 1
            continue
        try:
            fv = {plano(t): t for t in (quitar_comentarios(f.texto, "python") for f in fragmentar(r.vulnerable_code, "python"))}
            ff = {plano(t): t for t in (quitar_comentarios(f.texto, "python") for f in fragmentar(str(r.fixed_code), "python"))}
        except Exception:  # noqa: BLE001  (código de terceros que no se puede cortar)
            descartes["crossvul_no_fragmentable"] += 1
            continue
        cambiados = [t for k, t in fv.items() if k not in ff]
        nuevos = [t for k, t in ff.items() if k not in fv]
        if not 1 <= len(cambiados) <= MAX_CAMBIOS_CROSSVUL:
            descartes["crossvul_cambios_fuera_de_1_a_3"] += 1
            continue
        archivo = huella(r.vulnerable_code)[:10]
        base = dict(fuente="crossvul", url_fuente="https://huggingface.co/datasets/hitoshura25/crossvul", commit="",
                    licencia="CC-BY-4.0", tipo_origen="archivo_de_commit_de_correccion",
                    ruta_original=f"crossvul:{archivo}", proyecto_origen=f"crossvul:{archivo}",
                    grupo_particion=f"crossvul:{archivo}", lenguaje="python", cwe=r.cwe_id, cwe_origen="fuente",
                    par_id=f"crossvul:{archivo}")
        for t in cambiados:
            vul.append(fila(**base, vulnerable=1, tema=TEMA_CWE.get(r.cwe_id, "otro"), cats=cats,
                            confianza_etiqueta="media", metodo_etiqueta="fragmento_cambiado_por_la_correccion",
                            codigo=t))
        for t in nuevos:
            corr.append(fila(**base, vulnerable=0, tema="corregido", confianza_etiqueta="corregida",
                             metodo_etiqueta="fragmento_corregido", codigo=t))
        for k, t in fv.items():
            if k in ff and len(t.splitlines()) >= 3:
                comun.append(fila(**{**base, "par_id": "", "cwe": "", "cwe_origen": ""}, vulnerable=0,
                                  tema="codigo_comun", confianza_etiqueta="comun",
                                  metodo_etiqueta="fragmento_sin_cambios_en_archivo_corregido", codigo=t))
    print(f"  CrossVul: {len(cv)} archivos -> {len(vul)} vulnerables, {len(corr)} corregidos, {len(comun)} comunes")
    return vul, corr, comun


def leer_controlados(mapa) -> tuple[list[dict], list[dict]]:
    """Casos controlados (escritos por el equipo, en pares): `data/controlados/*.py`, variable CASOS. Entran todos."""
    vul, corr = [], []
    for archivo in sorted(CONTROLADOS.glob("*.py")):
        espacio: dict = {}
        exec(compile(archivo.read_text(encoding="utf-8"), str(archivo), "exec"), espacio)  # dato propio del repo
        for k, caso in enumerate(espacio["CASOS"], 1):
            par = f"controlado:{archivo.stem}:{k:02d}"
            base = dict(fuente="controlado", url_fuente="", commit="", licencia="propia", tipo_origen="caso_controlado",
                        ruta_original=f"data/controlados/{archivo.name}#{k}", proyecto_origen=par, grupo_particion=par,
                        lenguaje=caso["lenguaje"], cwe=caso["cwe"], cwe_origen="propuesto_equipo", par_id=par,
                        confianza_etiqueta="controlado")
            vul.append(fila(**base, vulnerable=1, tema=TEMA_CWE.get(caso["cwe"], "otro"),
                            cats=categorias(caso["cwe"], mapa), metodo_etiqueta="caso_controlado_vulnerable",
                            codigo=quitar_comentarios(caso["vulnerable"].strip("\n"), caso["lenguaje"])))
            corr.append(fila(**base, vulnerable=0, tema="corregido", metodo_etiqueta="caso_controlado_corregido",
                             codigo=quitar_comentarios(caso["corregido"].strip("\n"), caso["lenguaje"])))
    print(f"  Controlados: {len(vul)} pares")
    return vul, corr


def leer_librerias(node_modules: Path | None) -> list[dict]:
    """Código común (no vulnerable, confianza `comun`): librerías de microservicios instaladas en esta máquina."""
    salida = []

    def agregar(nombre, url, version, raiz, archivos, lenguaje):
        for archivo in archivos:
            rel = archivo.relative_to(raiz).as_posix()
            if re.search(r"(^|/)(tests?|testing|examples?|dist|docs?)/|\.min\.|test_|_test\.|\.d\.ts$", rel):
                continue
            try:
                texto = archivo.read_text(encoding="utf-8")
                fragmentos = fragmentar(texto, lenguaje)
            except (UnicodeDecodeError, ValueError, SyntaxError, RecursionError):
                continue
            for f in fragmentos:
                codigo = quitar_comentarios(f.texto, lenguaje)
                if len(codigo.splitlines()) < 3 or len(codigo) > MAX_CHARS:
                    continue
                salida.append(fila(fuente="libreria", url_fuente=url, commit=f"{nombre}@{version}",
                                   licencia=LICENCIAS.get(nombre, "MIT"),
                                   tipo_origen="codigo_de_libreria", ruta_original=f"{nombre}/{rel}",
                                   linea_inicio=f.inicio, linea_fin=f.fin, proyecto_origen=url, grupo_particion=url,
                                   lenguaje=lenguaje, vulnerable=0, tema="codigo_comun", cwe="", cwe_origen="",
                                   confianza_etiqueta="comun", metodo_etiqueta="codigo_de_libreria_sin_revisar",
                                   codigo=codigo))

    for nombre, url in LIBRERIAS_PY.items():
        espec = importlib.util.find_spec(nombre)
        if espec is None or not espec.submodule_search_locations:
            print(f"  aviso: {nombre} no está instalado; se omite")
            continue
        raiz = Path(list(espec.submodule_search_locations)[0])
        agregar(nombre, url, importlib.metadata.version(nombre), raiz, sorted(raiz.rglob("*.py")), "python")
    if node_modules and node_modules.exists():
        for nombre, url in LIBRERIAS_JS.items():
            candidatos = sorted(node_modules.glob(f"**/node_modules/{nombre}/package.json"))
            if not candidatos:
                print(f"  aviso: {nombre} no está en {node_modules}; se omite")
                continue
            raiz = candidatos[0].parent
            version = json.loads(candidatos[0].read_text(encoding="utf-8")).get("version", "?")
            archivos = sorted((raiz / "lib").rglob("*.js")) if (raiz / "lib").exists() else []
            archivos += sorted(raiz.glob("*.js"))
            agregar(nombre, url, version, raiz, archivos, "javascript")
    print(f"  Librerías: {len(salida)} fragmentos comunes")
    return salida


# ------------------------------------------------------------------------------------------------ muestreo
def muestrear_vulnerables(v0: pd.DataFrame, nuevos: list[dict], rng) -> list[dict]:
    """v0 entra entero; los nuevos se barajan y entran mientras no superen los topes de categoría, CWE y repo."""
    cuenta_cat = Counter(c for s in v0[v0.vulnerable == 1].owasp_2025.str.cat(v0[v0.vulnerable == 1].api_2023, ";")
                         for c in s.split(";") if c)
    cuenta_cwe, cuenta_repo, elegidos = Counter(), Counter(), []
    for k in rng.permutation(len(nuevos)):
        r = nuevos[k]
        cats = [c for c in (r["owasp_2025"] + ";" + r["api_2023"]).split(";") if c]
        if any(cuenta_cat[c] >= TOPE_CATEGORIA for c in cats):
            descartes["tope_categoria"] += 1
        elif cuenta_cwe[r["cwe"]] >= TOPE_CWE:
            descartes["tope_cwe"] += 1
        elif cuenta_repo[r["proyecto_origen"]] >= TOPE_REPO:
            descartes["tope_repo"] += 1
        else:
            elegidos.append(r)
            cuenta_cat.update(cats)
            cuenta_cwe[r["cwe"]] += 1
            cuenta_repo[r["proyecto_origen"]] += 1
    return elegidos


def muestrear_no_vulnerables(base: pd.DataFrame, corregidos: list[dict], comunes: list[dict], rng) -> list[dict]:
    """Corregidos de los pares elegidos (todos) y, hasta el 40 % por familia de lenguaje, código común.
    El común se reparte por partes iguales entre CrossVul y librerías, con ≤ 3 por archivo de CrossVul y ≤ 40 por
    paquete, para que ningún estilo de código domine la clase «no vulnerable»."""
    pares = set(base.par_id[base.par_id != ""])
    elegidos = [r for r in corregidos if r["par_id"] in pares]
    descartes["corregido_de_un_par_no_elegido"] += len(corregidos) - len(elegidos)
    todos = pd.concat([base, pd.DataFrame(elegidos)], ignore_index=True)
    for fam in ("python", "javascript"):
        sub = todos[todos.lenguaje.map(familia) == fam]
        objetivo = int(round(PROPORCION_NO_VUL / (1 - PROPORCION_NO_VUL) * sub.vulnerable.sum()))
        falta = max(0, objetivo - int((sub.vulnerable == 0).sum()))
        pool = [r for r in comunes if familia(r["lenguaje"]) == fam]
        crossvul = [r for r in pool if r["fuente"] == "crossvul"]
        libs = [r for r in pool if r["fuente"] == "libreria"]
        cuota_cv = min(len(crossvul), falta // 2 if libs else falta)
        tomados = tomar(crossvul, cuota_cv, lambda r: r["grupo_particion"], COMUNES_POR_ARCHIVO, rng)
        cuota_lib = falta - len(tomados)
        tomados += tomar(libs, cuota_lib, lambda r: r["ruta_original"].split("/")[0], POR_PAQUETE, rng)
        print(f"  {fam}: objetivo {objetivo} no vulnerables, faltaban {falta}, se toman {len(tomados)} comunes")
        elegidos += tomados
    return elegidos


def tomar(pool, n, clave, maximo, rng):
    cuenta, salida = Counter(), []
    for k in rng.permutation(len(pool)):
        if len(salida) >= n:
            break
        r = pool[k]
        if cuenta[clave(r)] < maximo:
            salida.append(r)
            cuenta[clave(r)] += 1
    return salida


def deduplicar(df: pd.DataFrame) -> pd.DataFrame:
    conflicto = df.groupby("hash_codigo").vulnerable.nunique()
    malos = set(conflicto[conflicto > 1].index)
    descartes["mismo_codigo_con_etiquetas_distintas"] += int(df.hash_codigo.isin(malos).sum())
    df = df[~df.hash_codigo.isin(malos)]
    repetido = df.duplicated("hash_codigo", keep="first")  # v0 va primero: gana su versión
    descartes["duplicado_exacto"] += int(repetido.sum())
    return df[~repetido].reset_index(drop=True)


# ----------------------------------------------------------------------------------------------- partición
def unir_casi_duplicados(df: pd.DataFrame) -> pd.Series:
    """Une en un mismo grupo los que tengan un casi-duplicado (coseno TF-IDF ≥ 0,90): así nunca caen en particiones
    distintas. Usa el mismo texto normalizado y patrón de tokens que el modelo."""
    padre = {g: g for g in df.grupo_particion.unique()}

    def raiz(g):
        while padre[g] != g:
            padre[g] = padre[padre[g]]
            g = padre[g]
        return g

    X = TfidfVectorizer(preprocessor=normalizar_codigo, token_pattern=TOKENS, sublinear_tf=True).fit_transform(df.codigo)
    grupos = df.grupo_particion.to_numpy()
    uniones = 0
    for ini in range(0, X.shape[0], 1000):
        sim = (X[ini:ini + 1000] @ X.T).tocoo()
        for i, j, v in zip(sim.row + ini, sim.col, sim.data):
            if v >= SIMILITUD_CASI_DUPLICADO and grupos[i] != grupos[j] and raiz(grupos[i]) != raiz(grupos[j]):
                padre[raiz(grupos[i])] = raiz(grupos[j])
                uniones += 1
    print(f"  casi-duplicados: {uniones} uniones de grupos")
    return df.grupo_particion.map(raiz)


def estrato(r) -> str:
    cats = [c for c in (r.owasp_2025 + ";" + r.api_2023).split(";") if c]
    # La categoría más escasa manda (si no, API4/API8 quedarían a merced de A01/A05).
    return min(cats, key=lambda c: TOTALES.get(c, 0)) if cats else f"no_vulnerable:{familia(r.lenguaje)}"


TOTALES: dict[str, int] = {}


PARTES = ("train", "val", "test")
META = np.array([0.70, 0.15, 0.15])


def _coste(S: np.ndarray, total: np.ndarray) -> float:
    """S: sumas por partición (3 × columnas de `_matriz`). Penaliza alejarse de 70/15/15 en filas, en proporción de
    clases por familia de lenguaje y en cada categoría, y que val o test tengan < 5 positivos de una categoría."""
    coste = 0.0
    for p in (1, 2):
        coste += abs(S[p, 0] / total[0] - META[p]) * 3
        for v, n in ((1, 2), (3, 4)):  # (vulnerables, no vulnerables) de python y de javascript
            coste += abs(S[p, v] / max(1, S[p, v] + S[p, n]) - total[v] / (total[v] + total[n])) * 3
        for c in range(5, S.shape[1]):
            coste += abs(S[p, c] / total[c] - META[p]) + (1.0 if S[p, c] < 5 else 0.0)
    return coste


def _matriz(df: pd.DataFrame) -> np.ndarray:
    """Por fila: [1, vul py, no vul py, vul js, no vul js, una columna por categoría evaluada]."""
    fam = df.lenguaje.map(familia)
    cats = df.owasp_2025.str.cat(df.api_2023, ";").str.split(";")
    cols = [np.ones(len(df))]
    for f in ("python", "javascript"):
        cols += [((fam == f) & (df.vulnerable == 1)).to_numpy(), ((fam == f) & (df.vulnerable == 0)).to_numpy()]
    cols += [cats.map(lambda l: c in l).to_numpy() for c in EVALUADAS]
    return np.column_stack(cols).astype(float)


def particionar(df: pd.DataFrame, componente: pd.Series) -> tuple[pd.Series, int]:
    """70/15/15 por grupos. Punto de partida: la mejor de 50 semillas de StratifiedGroupKFold(20) (14 pliegues a
    train, 3 a val, 3 a test). Después, búsqueda local con semilla fija: mueve un grupo entero a otra partición y se
    queda con el cambio si baja `_coste`. Los grupos de 25–40 filas hacen que el reparto al azar quede grueso;
    moverlos uno a uno lo afina sin partir nunca un grupo."""
    y = df.apply(estrato, axis=1)
    grupos, inv = np.unique(componente.to_numpy(), return_inverse=True)
    G = np.zeros((len(grupos), _matriz(df).shape[1]))
    np.add.at(G, inv, _matriz(df))
    total = G.sum(axis=0)
    mejor = None
    for semilla in range(50):
        asign = np.empty(len(grupos), dtype=int)
        for k, (_, idx) in enumerate(StratifiedGroupKFold(20, shuffle=True, random_state=semilla)
                                     .split(df, y, groups=componente)):
            asign[inv[idx]] = 0 if k < 14 else (1 if k < 17 else 2)
        S = np.stack([G[asign == p].sum(axis=0) for p in range(3)])
        if mejor is None or _coste(S, total) < mejor[0]:
            mejor = (_coste(S, total), asign, semilla)
    coste, asign, semilla = mejor
    S = np.stack([G[asign == p].sum(axis=0) for p in range(3)])
    rng = np.random.default_rng(SEMILLA)
    for _ in range(30000):
        g, destino = int(rng.integers(len(grupos))), int(rng.integers(3))
        origen = asign[g]
        if destino == origen:
            continue
        S[origen] -= G[g]
        S[destino] += G[g]
        nuevo = _coste(S, total)
        if nuevo < coste:
            coste, asign[g] = nuevo, destino
        else:
            S[origen] += G[g]
            S[destino] -= G[g]
    return pd.Series(np.array(PARTES)[asign[inv]], index=df.index), semilla


# ---------------------------------------------------------------------------------------------------- main
def npm_global() -> Path | None:
    try:
        return Path(subprocess.run("npm root -g", shell=True, capture_output=True, text=True, timeout=60).stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--datos", type=Path, default=RAIZ / "data", help="carpeta con python/ y javascript/")
    ap.add_argument("--node-modules", type=Path, default=None, help="node_modules global (por defecto `npm root -g`)")
    args = ap.parse_args()
    rng = np.random.default_rng(SEMILLA)
    mapa = mapa_cwe()

    print("Leyendo fuentes…")
    v0 = leer_v0()
    py_v, py_c = leer_cvefixes(args.datos / "python" / "data_Python.csv", "python", mapa)
    js_v, js_c = leer_cvefixes(args.datos / "javascript" / "data_JavaScript.csv", "javascript", mapa)
    cv_v, cv_c, cv_comun = leer_crossvul(args.datos / "python" / "final_expanded_python_dataset_5124.csv", mapa)
    libs = leer_librerias(args.node_modules or npm_global())

    print("Muestreando…")
    ctl_v, ctl_c = leer_controlados(mapa)
    vul = muestrear_vulnerables(v0, py_v + js_v + cv_v, rng) + ctl_v  # los controlados entran todos, como v0
    base = pd.concat([v0, pd.DataFrame(vul)], ignore_index=True)
    no_vul = muestrear_no_vulnerables(base, py_c + js_c + cv_c + ctl_c, cv_comun + libs, rng)
    df = deduplicar(pd.concat([base, pd.DataFrame(no_vul)], ignore_index=True))
    # Pares cuyo otro miembro se cayó en la deduplicación: el par_id ya no une nada, pero la fila sigue siendo válida.

    print("Particionando…")
    TOTALES.update(Counter(c for s in df.owasp_2025.str.cat(df.api_2023, ";") for c in s.split(";") if c))
    componente = unir_casi_duplicados(df)
    df["particion"], semilla = particionar(df, componente)
    df["grupo_particion"] = componente  # el grupo final ya incluye los casi-duplicados unidos
    df = df.sort_values(["particion", "fuente", "grupo_particion", "hash_codigo"], kind="stable").reset_index(drop=True)
    df["id"] = [f"v1-{i:05d}" for i in range(len(df))]
    df[COLUMNAS].to_csv(SALIDA, index=False, encoding="utf-8")

    cats = df.owasp_2025.str.cat(df.api_2023, ";").str.split(";")
    resumen = {
        "semilla_muestreo": SEMILLA, "semilla_particion": semilla, "filas": len(df),
        "vulnerables": int(df.vulnerable.sum()), "no_vulnerables": int((df.vulnerable == 0).sum()),
        "descartes": dict(sorted(descartes.items())),
        "por_fuente": df.groupby(["fuente", "vulnerable"]).size().unstack(fill_value=0).to_dict("index"),
        "por_lenguaje": df.groupby(["lenguaje", "vulnerable"]).size().unstack(fill_value=0).to_dict("index"),
        "por_confianza": df.confianza_etiqueta.value_counts().to_dict(),
        "por_categoria": {c: {p: int(((df.particion == p) & cats.map(lambda l: c in l)).sum())
                              for p in ("train", "val", "test")} for c in EVALUADAS},
        "por_particion": df.groupby(["particion", "vulnerable"]).size().unstack(fill_value=0).to_dict("index"),
    }
    RESUMEN.write_text(json.dumps(resumen, ensure_ascii=False, indent=2, default=int), encoding="utf-8")
    print(f"\nEscrito {SALIDA.relative_to(RAIZ)}: {len(df)} filas "
          f"({resumen['vulnerables']} vulnerables / {resumen['no_vulnerables']} no vulnerables), semilla de partición {semilla}")


if __name__ == "__main__":
    main()
