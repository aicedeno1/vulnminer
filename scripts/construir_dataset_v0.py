#!/usr/bin/env python3
"""A4 · Primera versión del dataset etiquetado: data/processed/dataset_v0.csv

Entrada: data/raw/inventario_a3.csv (archivos con estado «seleccionado») + los clones de data/external/.
Un registro = un fragmento de código (acuerdo E2). Cada fragmento lleva sus comentarios QUITADOS en `codigo`
(la etiqueta viaja escrita en los comentarios de las fuentes y el modelo no debe verla).

Cómo se etiqueta:
  * KICS:    archivo `positive*` = vulnerable, `negative*` = seguro.
  * CodeQL / Bandit: por las marcas de la propia fuente dentro del fragmento (`$ Alert`, `BAD`, `GOOD`, `OK`,
             `# bad`, `# okay`). Un fragmento con ambas marcas se parte por líneas en blanco; los que siguen
             mezclados o traen marcas ambiguas (MISSING / SPURIOUS) se descartan. Un fragmento SIN marca dentro
             de un archivo de CodeQL que sí tiene marcas se toma como no vulnerable (confianza media: es el código
             que la consulta probada NO marca). Archivos sin ninguna marca no se usan.
  * VAmPI:   cada `if vuln:` / `else` se reescribe como DOS versiones de la misma función (vulnerable y segura).
Los seguros no llevan categorías OWASP (son «ninguna»); `tema` indica qué patrón implementan de forma segura.

`particion_v0` es PROVISIONAL (para que Zaith pruebe su código de entrenamiento): agrupa por archivo para que
los fragmentos de un mismo archivo no se repartan. La partición definitiva y la revisión de casi-duplicados son A9.

Uso:  python scripts/construir_dataset_v0.py
"""
import ast
import hashlib
import json
import re
import sys
import warnings
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "scripts"))
from construir_tabla_cwe_owasp import TEMAS  # noqa: E402  (A5: CWE propuesto por tema)
from descargar_fuentes import FUENTES  # noqa: E402
from vulnminer.fragmentos import (MAX_LINEAS, MAX_LINEAS_CONFIG, Fragmento, contar_marcas,  # noqa: E402
                                  fragmentar, partir_por_blancos, quitar_comentarios)

EXT = RAIZ / "data" / "external"
INVENTARIO = RAIZ / "data" / "raw" / "inventario_a3.csv"
SALIDA = RAIZ / "data" / "processed" / "dataset_v0.csv"
DESCARTES = RAIZ / "data" / "processed" / "dataset_v0_descartes.csv"
TIPO_ORIGEN = {"codeql": "caso_de_prueba_de_herramienta", "bandit": "caso_de_prueba_de_herramienta",
               "kics": "caso_de_prueba_de_herramienta", "vampi": "app_vulnerable_didactica"}
MIN_LINEAS = 2           # un fragmento con menos líneas de código no tiene contexto
FUSIONAR_BAJO = 3        # los más cortos que esto se unen al anterior si tiene la misma etiqueta
RE_FUGA = re.compile(r"\$\s*(?:Alert|MISSING|SPURIOUS)|#\s*(?:bad|good|okay)\b|//\s*(?:BAD|GOOD|OK)\b", re.I)
DUDOSOS = RAIZ / "data" / "processed" / "dataset_v0_dudosos.csv"
# Nombres que regalan la etiqueta (bad1, goodPath, vuln_app...). No se tocan en v0: solo se marcan (A12 decide).
RE_NOMBRE_DELATOR = re.compile(r"\b(?:bad|good|vuln|vulnerable)\w*", re.I)
warnings.filterwarnings("ignore", category=SyntaxWarning)  # avisos del código ANALIZADO (escapes inválidos, etc.)


def leer(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


PROPUESTO_A5 = {tema: ";".join(f"CWE-{c}" for c in propuesto) for tema, _, propuesto, _ in TEMAS if propuesto}


def cwe_y_origen(row):
    """CWE de la fuente si lo trae; si no, el propuesto en A5 para el tema (docs/owasp/tabla_temas_cwe_owasp.csv)."""
    cwe = cwe_de(row)
    if row.fuente == "codeql" and row.tema == "debug_activo" and cwe == "CWE-215":
        cwe = "CWE-215;CWE-489"  # la ayuda de CodeQL de py/flask-debug cita los dos (verificado en A5)
    if cwe:
        return cwe, "fuente"
    return PROPUESTO_A5.get(row.tema, ""), ("propuesto_a5" if PROPUESTO_A5.get(row.tema) else "")


def cwe_de(row) -> str:
    if row.fuente == "codeql":
        m = re.search(r"CWE-0*(\d+)", row.ruta)
        return f"CWE-{m.group(1)}" if m else ""
    if row.fuente == "kics":
        meta = (EXT / "kics" / row.ruta).parent.parent / "metadata.json"
        try:
            valor = json.loads(meta.read_text(encoding="utf-8")).get("cwe", "")
        except (OSError, ValueError):
            valor = ""
        return f"CWE-{valor}" if str(valor).strip().isdigit() else ""
    return ""  # Bandit y VAmPI no traen CWE: lo completa la tabla de A5


def registro(row, inicio, fin, original, vulnerable, confianza, metodo, par_id=""):
    codigo = quitar_comentarios(original, row.lenguaje)
    norm = re.sub(r"\s+", " ", codigo).strip()
    url = FUENTES[row.fuente][0]
    cwe, cwe_origen = cwe_y_origen(row)
    return dict(
        fuente=row.fuente, url_fuente=url[:-4] if url.endswith(".git") else url, commit=row.commit,
        licencia=row.licencia, tipo_origen=TIPO_ORIGEN[row.fuente], ruta_original=row.ruta,
        linea_inicio=int(inicio), linea_fin=int(fin), proyecto_origen=row.fuente,
        grupo_particion=f"{row.fuente}:{row.ruta}", lenguaje=row.lenguaje, vulnerable=int(vulnerable), tema=row.tema,
        cwe=cwe, cwe_origen=cwe_origen,
        owasp_2025=row.owasp2025 if vulnerable else "", api_2023=row.api2023 if vulnerable else "",
        confianza_etiqueta=confianza, metodo_etiqueta=metodo, par_id=par_id,
        n_lineas=len(codigo.splitlines()), hash_codigo=hashlib.sha1(norm.encode()).hexdigest()[:16],
        nombre_delata_etiqueta=int(bool(RE_NOMBRE_DELATOR.search(codigo))), codigo=codigo)


# ------------------------------------------------------------------------------ CodeQL y Bandit (por marcas)
def etiquetar(fr: Fragmento, row, archivo_con_marcas: bool, refinando=False):
    """Devuelve [(Fragmento, vulnerable, confianza, método)] y [(Fragmento, motivo_de_descarte)]."""
    m = contar_marcas(fr.texto)
    if m["especial"]:
        return [], [(fr, "ambiguo_marca_especial")]
    if m["alerta"] and m["seguro"]:
        if refinando:
            return [], [(fr, "mixto_no_separable")]
        ok, no = [], []
        for sub in partir_por_blancos(fr.texto):
            s = Fragmento(fr.inicio + sub.inicio - 1, fr.inicio + sub.fin - 1, sub.texto)
            a, b = etiquetar(s, row, archivo_con_marcas, refinando=True)
            ok += a
            no += b
        return ok, no
    if m["alerta"]:
        return [(fr, True, "alta", "marca_en_comentario")], []
    if m["seguro"]:
        return [(fr, False, "alta", "marca_en_comentario")], []
    if row.fuente == "codeql":
        if archivo_con_marcas:
            return [(fr, False, "media", "sin_alerta_en_archivo_con_marcas")], []
        return [], [(fr, "archivo_sin_marcas")]
    if row.fuente == "bandit" and row.etiqueta_origen == "seguro":
        return [(fr, False, "media", "archivo_seguro")], []
    return [], [(fr, "sin_marca")]


def fusionar(registros):
    """Une los fragmentos muy cortos al anterior del mismo archivo, si tiene la misma etiqueta y método."""
    salida = []
    for r in registros:
        if (salida and r["n_lineas"] < FUSIONAR_BAJO and salida[-1]["vulnerable"] == r["vulnerable"]
                and salida[-1]["metodo_etiqueta"].split("|")[0] == r["metodo_etiqueta"]
                and salida[-1]["n_lineas"] + r["n_lineas"] <= MAX_LINEAS):
            p = salida[-1]
            p["codigo"] += "\n" + r["codigo"]
            p["linea_fin"] = r["linea_fin"]
            p["n_lineas"] += r["n_lineas"]
            p["metodo_etiqueta"] = p["metodo_etiqueta"].split("|")[0] + "|fusionado"
            p["hash_codigo"] = hashlib.sha1(re.sub(r"\s+", " ", p["codigo"]).strip().encode()).hexdigest()[:16]
        else:
            salida.append(r)
    return salida


def procesar_marcas(row, regs, descartes):
    texto = leer(EXT / row.fuente / row.ruta)
    m_total = contar_marcas(texto)
    con_marcas = (m_total["alerta"] + m_total["seguro"]) > 0
    propios = []
    for fr in fragmentar(texto, row.lenguaje):
        ok, no = etiquetar(fr, row, con_marcas)
        for f, vul, conf, met in ok:
            propios.append(registro(row, f.inicio, f.fin, f.texto, vul, conf, met))
        for f, motivo in no:
            descartes.append(dict(fuente=row.fuente, ruta_original=row.ruta, linea_inicio=f.inicio, motivo=motivo))
    regs.extend(fusionar(propios))


# ----------------------------------------------------------------------------------------------- KICS
def procesar_kics(row, regs, descartes):
    texto = leer(EXT / "kics" / row.ruta)
    n = len(texto.splitlines())
    if n > MAX_LINEAS_CONFIG:
        descartes.append(dict(fuente="kics", ruta_original=row.ruta, linea_inicio=1, motivo="archivo_largo"))
        return
    regs.append(registro(row, 1, n, texto, row.etiqueta_origen == "vulnerable", "alta", "positive/negative"))


# ---------------------------------------------------------------------------------------------- VAmPI
def _usos_vuln(nodo):
    return [n for n in ast.walk(nodo) if isinstance(n, ast.Name) and n.id == "vuln"]


def vampi_par(row, regs, descartes):
    """Reescribe una función con `if vuln:` / `else` como su versión vulnerable y su versión segura."""
    texto = leer(EXT / "vampi" / row.ruta)
    lineas, objetivo = texto.split("\n"), int(row.linea)
    funciones = [n for n in ast.walk(ast.parse(texto)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and n.lineno <= objetivo <= n.end_lineno]
    funcion = max(funciones, key=lambda n: n.lineno, default=None)
    nodo_if = next((n for n in ast.walk(funcion) if isinstance(n, ast.If) and n.lineno == objetivo), None) \
        if funcion else None
    if not nodo_if or len(_usos_vuln(funcion)) != 1:
        descartes.append(dict(fuente="vampi", ruta_original=row.ruta, linea_inicio=objetivo, motivo="vampi_no_soportado"))
        return
    ini = min([funcion.lineno] + [d.lineno for d in funcion.decorator_list])
    antes, despues = lineas[ini - 1:nodo_if.lineno - 1], lineas[nodo_if.end_lineno:funcion.end_lineno]

    def rama(nodos):
        if not nodos:
            return []
        quitar = nodos[0].col_offset - nodo_if.col_offset
        return [l[quitar:] if not l[:quitar].strip() else l for l in lineas[nodos[0].lineno - 1:nodos[-1].end_lineno]]

    test = nodo_if.test
    if isinstance(test, ast.Name):                      # if vuln:
        vulnerable, seguro = antes + rama(nodo_if.body) + despues, antes + rama(nodo_if.orelse) + despues
    elif isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And) and isinstance(test.values[0], ast.Name):
        cabecera = lineas[nodo_if.lineno - 1]           # if vuln and <condición>:
        nueva = re.sub(r"\bvuln\s+and\s+", "", cabecera, count=1)
        if nueva == cabecera:
            descartes.append(dict(fuente="vampi", ruta_original=row.ruta, linea_inicio=objetivo, motivo="vampi_no_soportado"))
            return
        vulnerable = antes + [nueva] + lineas[nodo_if.lineno:nodo_if.end_lineno] + despues
        seguro = antes + rama(nodo_if.orelse) + despues
    else:
        descartes.append(dict(fuente="vampi", ruta_original=row.ruta, linea_inicio=objetivo, motivo="vampi_no_soportado"))
        return
    par = f"vampi:{row.ruta}#L{objetivo}"
    regs.append(registro(row, ini, funcion.end_lineno, "\n".join(vulnerable), True, "alta", "rama_if_vuln", par))
    regs.append(registro(row, ini, funcion.end_lineno, "\n".join(seguro), False, "media", "rama_else", par))


def vampi_punto(row, regs, descartes):
    """Punto suelto (debug=True, SECRET_KEY fijo): se toma el bloque que contiene la línea, sin versión segura."""
    texto = leer(EXT / "vampi" / row.ruta)
    objetivo = int(row.linea)
    for fr in fragmentar(texto, "python"):
        if fr.inicio <= objetivo <= fr.fin:
            regs.append(registro(row, fr.inicio, fr.fin, fr.texto, True, "alta", "lectura_manual"))
            return
    descartes.append(dict(fuente="vampi", ruta_original=row.ruta, linea_inicio=objetivo, motivo="vampi_no_soportado"))


# ------------------------------------------------------------------------------- limpieza y partición
def deduplicar(df, descartes):
    """Quita duplicados exactos del código limpio. Si el mismo código tiene etiquetas distintas, se quitan todos."""
    conflicto = df.groupby("hash_codigo").vulnerable.nunique()
    conflictivos = set(conflicto[conflicto > 1].index)
    for _, r in df[df.hash_codigo.isin(conflictivos)].iterrows():
        descartes.append(dict(fuente=r.fuente, ruta_original=r.ruta_original, linea_inicio=r.linea_inicio,
                              motivo="mismo_codigo_con_etiquetas_distintas"))
    df = df[~df.hash_codigo.isin(conflictivos)]
    repetido = df.duplicated("hash_codigo", keep="first")
    for _, r in df[repetido].iterrows():
        descartes.append(dict(fuente=r.fuente, ruta_original=r.ruta_original, linea_inicio=r.linea_inicio,
                              motivo="duplicado_exacto"))
    return df[~repetido].copy()


def particionar(df):
    """70/15/15 agrupando por archivo; entre 300 semillas elige la que mejor reparte tamaño, clases y categorías."""
    cats = df.owasp_2025.str.cat(df.api_2023, sep=";").str.strip(";").str.split(";")
    todas = {c for lst in cats for c in lst if c}
    total_cat = {c: sum(c in lst for lst in cats) for c in todas}
    tasa = df.vulnerable.mean()
    mejor = None
    for semilla in range(300):
        a, resto = next(GroupShuffleSplit(1, test_size=0.30, random_state=semilla).split(df, groups=df.grupo_particion))
        r = df.iloc[resto]
        v, t = next(GroupShuffleSplit(1, test_size=0.5, random_state=semilla).split(r, groups=r.grupo_particion))
        partes = {"train": df.iloc[a], "val": r.iloc[v], "test": r.iloc[t]}
        n = len(df)
        coste = abs(len(partes["train"]) / n - 0.70) + abs(len(partes["val"]) / n - 0.15) + abs(len(partes["test"]) / n - 0.15)
        en_train = [c for i in partes["train"].index for c in cats.loc[i] if c]
        grandes = [c for c in todas if total_cat[c] >= 3]
        coste += 0.5 * sum(abs(en_train.count(c) / total_cat[c] - 0.70) for c in grandes) / len(grandes)  # reparto por categoría
        for nombre, p in partes.items():
            coste += abs(p.vulnerable.mean() - tasa) if len(p) else 1
            if nombre != "train":
                vistas = {c for i in p.index for c in cats.loc[i] if c}
                coste += 0.1 * len(todas - vistas)
        if mejor is None or coste < mejor[0]:
            mejor = (coste, partes)
    df = df.copy()
    df["particion_v0"] = ""
    for nombre, p in mejor[1].items():
        df.loc[p.index, "particion_v0"] = nombre
    return df


def resumen(df, descartes):
    print(f"\nEscrito {SALIDA.relative_to(RAIZ)}: {len(df)} fragmentos "
          f"({int(df.vulnerable.sum())} vulnerables, {int((1 - df.vulnerable).sum())} no vulnerables)")
    print("meta del PDF: ≥500 registros y ≥100 no vulnerables →",
          "CUMPLE" if len(df) >= 500 and (df.vulnerable == 0).sum() >= 100 else "NO cumple todavía")
    print("\n== por fuente y etiqueta ==")
    print(df.groupby(["fuente", "vulnerable"]).size().unstack(fill_value=0).to_string())
    print("\n== por lenguaje y etiqueta (typescript aparte) ==")
    print(df.groupby(["lenguaje", "vulnerable"]).size().unstack(fill_value=0).to_string())
    print("\n== por confianza de la etiqueta ==")
    print(df.groupby(["confianza_etiqueta", "vulnerable"]).size().unstack(fill_value=0).to_string())
    v = df[df.vulnerable == 1].copy()
    v["cat"] = v.owasp_2025.str.cat(v.api_2023, sep=";").str.strip(";").str.split(";")
    ex = v.explode("cat")
    ex = ex[ex.cat.notna() & (ex.cat != "")]
    ex["len"] = ex.lenguaje.replace({"typescript": "javascript"})
    print("\n== fragmentos VULNERABLES por categoría y lenguaje (uno puede contar en dos categorías) ==")
    print(ex.groupby(["cat", "len"]).size().unstack(fill_value=0).to_string())
    print("\n== NO vulnerables por tema y lenguaje ==")
    print(df[df.vulnerable == 0].groupby(["tema", "lenguaje"]).size().unstack(fill_value=0).to_string())
    print("\n== partición provisional ==")
    print(df.groupby(["particion_v0", "vulnerable"]).size().unstack(fill_value=0).to_string())
    print("\n== descartes por motivo ==")
    print(pd.DataFrame(descartes).groupby("motivo").size().sort_values(ascending=False).to_string())
    print(f"\nlongitud (líneas de código): mediana {int(df.n_lineas.median())}, p90 {int(df.n_lineas.quantile(.9))}, "
          f"máx {int(df.n_lineas.max())}")
    fuga = df.codigo.str.contains(RE_FUGA)
    print(f"fragmentos con restos de marcas de etiqueta en `codigo`: {int(fuga.sum())}")
    d = df.groupby("vulnerable").nombre_delata_etiqueta.agg(["sum", "count"])
    print("fragmentos con nombres tipo bad/good/vuln en el código (nombre_delata_etiqueta=1):")
    print(d.rename(columns={"sum": "con_nombre", "count": "total"}).to_string())


def main():
    for nombre in FUENTES:
        if not (EXT / nombre).is_dir():
            print(f"Falta data/external/{nombre}. Ejecuta: python scripts/descargar_fuentes.py", file=sys.stderr)
            return 1
    inv = pd.read_csv(INVENTARIO, keep_default_na=False)
    inv = inv[inv.estado == "seleccionado"].sort_values(["fuente", "ruta", "linea"])
    regs, descartes = [], []
    for row in inv.itertuples():
        if row.fuente == "kics":
            procesar_kics(row, regs, descartes)
        elif row.fuente == "vampi":
            (vampi_par if row.etiqueta_origen == "par" else vampi_punto)(row, regs, descartes)
        else:
            procesar_marcas(row, regs, descartes)
    df = pd.DataFrame(regs)
    corto = df.n_lineas < MIN_LINEAS
    for _, r in df[corto].iterrows():
        descartes.append(dict(fuente=r.fuente, ruta_original=r.ruta_original, linea_inicio=r.linea_inicio, motivo="muy_corto"))
    df = df[~corto]
    # Lo dudoso (confianza media) NO se mezcla con lo fiable: va a otro archivo. Si un fragmento dudoso es igual
    # a uno fiable, se descarta el dudoso.
    en_alta = set(df[df.confianza_etiqueta == "alta"].hash_codigo)
    igual_a_alta = (df.confianza_etiqueta != "alta") & df.hash_codigo.isin(en_alta)
    for _, r in df[igual_a_alta].iterrows():
        descartes.append(dict(fuente=r.fuente, ruta_original=r.ruta_original, linea_inicio=r.linea_inicio,
                              motivo="igual_a_un_fragmento_de_confianza_alta"))
    df = deduplicar(df[~igual_a_alta], descartes)
    dudosos = df[df.confianza_etiqueta != "alta"].copy().reset_index(drop=True)
    df = particionar(df[df.confianza_etiqueta == "alta"].reset_index(drop=True))
    df.insert(0, "id", [f"{f}-{i:05d}" for i, f in enumerate(df.fuente, 1)])
    dudosos.insert(0, "id", [f"dudoso-{f}-{i:05d}" for i, f in enumerate(dudosos.fuente, 1)])
    dudosos["particion_v0"] = dudosos.grupo_particion.map(dict(zip(df.grupo_particion, df.particion_v0))).fillna("")
    columnas = ["id", "fuente", "url_fuente", "commit", "licencia", "tipo_origen", "ruta_original", "linea_inicio",
                "linea_fin", "proyecto_origen", "grupo_particion", "particion_v0", "lenguaje", "vulnerable", "tema",
                "cwe", "cwe_origen", "owasp_2025", "api_2023", "confianza_etiqueta", "metodo_etiqueta", "par_id", "n_lineas",
                "hash_codigo", "nombre_delata_etiqueta", "codigo"]
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    df[columnas].to_csv(SALIDA, index=False, encoding="utf-8", lineterminator="\n")
    dudosos[columnas].to_csv(DUDOSOS, index=False, encoding="utf-8", lineterminator="\n")
    pd.DataFrame(descartes).to_csv(DESCARTES, index=False, encoding="utf-8", lineterminator="\n")
    resumen(df, descartes)
    print(f"\n== APARTE: {len(dudosos)} fragmentos de confianza media en {DUDOSOS.relative_to(RAIZ)} "
          f"(no vulnerables sin marca dentro de archivos de CodeQL y las versiones seguras de VAmPI; revisar a mano) ==")
    print(dudosos.groupby(["fuente", "vulnerable"]).size().unstack(fill_value=0).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
