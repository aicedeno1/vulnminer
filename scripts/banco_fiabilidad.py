#!/usr/bin/env python3
"""A3 · Banco de fiabilidad del escáner: mide lo que importa en código real, no solo F1 por fragmento.

El F1 de `docs/modelo/evaluacion_modelos.md` se mide sobre fragmentos preseleccionados (41 % no vulnerables). En un
proyecto real casi todo el código es limpio, así que lo que decide si el escáner sirve es:

  * **Recall sobre vulnerabilidades conocidas** (`data/fiabilidad/verdad_conocida.json`): de las que la documentación
    del proyecto dice que existen, ¿cuántas señala la CLI, y con una categoría aceptable?
  * **Ruido**: hallazgos por 1000 líneas analizadas, qué parte queda «pendiente de revisión» y cuántos serían
    **bloqueantes** con la política del integrador (severidad alta y estado «potencial»).
  * **Código limpio** (`--limpio`): bibliotecas bien mantenidas donde casi todo hallazgo es un falso positivo.

Usa la CLI (`vulnminer.__main__.escanear`) tal cual: lo que se mide es lo que verá quien la use. No entrena nada y no
escribe en `models/`. Uso:

  python scripts/banco_fiabilidad.py --modelo models/vulnminer_baseline.joblib --modelo ruta/candidato.joblib \\
      [--proyecto NOMBRE=RUTA ...] [--limpio RUTA ...] [--salida docs/modelo/fiabilidad]

Banco de decisión por proyecto (`data/fiabilidad/banco_decision.json`): `--registro --banco-dir C:/ext/banco --grupo desarrollo` escanea los
proyectos de ese grupo con `--analyze-all`, comprobando que cada clon esté en su commit fijado; los vulnerables entran solo con la
etiqueta (sin vulnerabilidades localizadas). `--grupo reservado` exige además `--abrir-reservado`: se escanea una sola vez, con la regla
ya elegida y confirmada.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import warnings
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from vulnminer.__main__ import escanear, parser  # noqa: E402

warnings.filterwarnings("ignore")
VERDAD = RAIZ / "data" / "fiabilidad" / "verdad_conocida.json"
REGISTRO = RAIZ / "data" / "fiabilidad" / "banco_decision.json"
MODELO_POR_DEFECTO = RAIZ / "models" / "vulnminer_baseline.joblib"


def escanear_ruta(ruta: Path, modelo: Path, analizar_todo: bool, sin_exclusiones: bool, umbral: float = 0.5) -> dict:
    argumentos = ["scan", str(ruta), "--model", str(modelo), "--explain", "shap", "--threshold", str(umbral)]
    if analizar_todo:
        argumentos.append("--analyze-all")
    if sin_exclusiones:
        argumentos.append("--no-exclude")
    return escanear(parser().parse_args(argumentos))


def categorias(h: dict) -> set[str]:
    return set(h["categorias_owasp_2025"]) | set(h["categorias_api_2023"])


def bloqueante(h: dict) -> bool:
    """Política D2 del integrador (`docs/equipo/plan_de_trabajo.md`): severidad alta y estado «potencial»."""
    return h["severidad"] == "alta" and h["estado_verificacion"].startswith("potencial")


def solapa(h: dict, archivo: str, lineas: list[int]) -> bool:
    return h["archivo"] == archivo and h["linea_inicio"] <= lineas[1] and lineas[0] <= h["linea_fin"]


def etiquetar_hallazgos(hallazgos: list[dict], proyecto: dict | None) -> dict[str, str]:
    """Para cada hallazgo: `verdadero` (cubre una vulnerabilidad conocida con categoría aceptable), `otra_categoria`
    (la cubre con otra) o `sin_verdad` (no coincide con ninguna: falso positivo o vulnerabilidad no documentada).
    En un corpus limpio (`proyecto` None) todos son `limpio`. En un proyecto vulnerable con solo la etiqueta (`solo_etiqueta`, del
    registro del banco de decisión: no se localizaron las vulnerabilidades por líneas) todos son `no_localizado`."""
    if proyecto is None:
        return {h["id"]: "limpio" for h in hallazgos}
    if proyecto.get("solo_etiqueta"):
        return {h["id"]: "no_localizado" for h in hallazgos}
    prefijo = proyecto.get("prefijo", "")
    etiquetas = {h["id"]: "sin_verdad" for h in hallazgos}
    for v in proyecto["vulnerabilidades"]:
        for h in hallazgos:
            if solapa(h, prefijo + v["archivo"], v["lineas"]):
                if categorias(h) & set(v["categorias"]):
                    etiquetas[h["id"]] = "verdadero"
                elif etiquetas[h["id"]] == "sin_verdad":
                    etiquetas[h["id"]] = "otra_categoria"
    return etiquetas


def compactar_hallazgos(reporte: dict, proyecto: dict | None) -> list[dict]:
    """Lo mínimo de cada hallazgo para estudiar reglas de decisión por proyecto sin volver a escanear (sin código ni rutas
    absolutas): microservicio, archivo, líneas, categorías, confianza del modelo, severidad, si es bloqueante, si una
    regla estática coincide con el modelo y la etiqueta de `etiquetar_hallazgos`."""
    etiquetas = etiquetar_hallazgos(reporte["hallazgos"], proyecto)
    return [{"ms": h["microservicio"], "archivo": h["archivo"], "inicio": h["linea_inicio"], "fin": h["linea_fin"],
             "categorias": sorted(categorias(h)), "confianza": h["confianza_modelo"], "severidad": h["severidad"],
             "bloqueante": bloqueante(h), "regla": any(i.get("coincide_con_modelo") for i in h.get("indicadores_estaticos", [])),
             "etiqueta": etiquetas[h["id"]]} for h in reporte["hallazgos"]]


def commit_de(ruta: Path) -> str | None:
    """Commit en el que está un clon (None si no es un repositorio de git o no se puede leer)."""
    try:
        r = subprocess.run(["git", "-C", str(ruta), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def proyectos_del_registro(registro: Path, carpeta: Path, grupo: str) -> tuple[dict[str, tuple[Path, dict]], list[Path]]:
    """Proyectos de un grupo del registro del banco de decisión: (vulnerables solo con etiqueta, limpios).

    Cada uno se busca en `carpeta/<nombre>` y se comprueba que el clon esté en el commit fijado del registro; si no, se omite con un
    aviso (no se escanea otra versión). Los vulnerables no traen vulnerabilidades localizadas: solo la etiqueta."""
    datos = json.loads(registro.read_text(encoding="utf-8"))
    vulnerables: dict[str, tuple[Path, dict]] = {}
    limpios: list[Path] = []
    for p in datos["proyectos"]:
        if p["grupo"] != grupo:
            continue
        ruta = carpeta / p["nombre"]
        actual = commit_de(ruta)
        if actual != p["commit"]:
            print(f"(se omite {p['nombre']}: {'no está en ' + str(ruta) if actual is None else 'está en ' + actual[:10] + ' y el registro fija ' + p['commit'][:10]})",
                  file=sys.stderr)
            continue
        if p["clase"] == "vulnerable":
            vulnerables[p["nombre"]] = (ruta, {"solo_etiqueta": True, "analizar_todo": True})
        else:
            limpios.append(ruta)
    return vulnerables, limpios


def medir_ruido(reporte: dict) -> dict:
    h = reporte["hallazgos"]
    kloc = max(reporte.get("lineas_analizadas", 0), 1) / 1000
    pendientes = sum(1 for x in h if x["estado_verificacion"].startswith("pendiente"))
    return {"archivos_analizados": reporte["archivos_analizados"], "archivos_excluidos": reporte.get("archivos_excluidos", 0),
            "fragmentos": reporte["fragmentos_analizados"], "lineas": reporte.get("lineas_analizadas", 0),
            "hallazgos": len(h), "hallazgos_por_kloc": round(len(h) / kloc, 2),
            "pendientes": pendientes, "pendientes_pct": round(100 * pendientes / len(h), 1) if h else 0.0,
            "con_regla_que_coincide": sum(1 for x in h if any(i.get("coincide_con_modelo") for i in x.get("indicadores_estaticos", []))),
            "bloqueantes": sum(1 for x in h if bloqueante(x)),
            "bloqueantes_por_kloc": round(sum(1 for x in h if bloqueante(x)) / kloc, 2)}


def medir_verdad(reporte: dict, proyecto: dict) -> dict:
    prefijo = proyecto.get("prefijo", "")
    hallazgos = reporte["hallazgos"]
    filas, usados = [], set()
    for v in proyecto["vulnerabilidades"]:
        archivo = prefijo + v["archivo"]
        cercanos = [h for h in hallazgos if solapa(h, archivo, v["lineas"])]
        usados.update(h["id"] for h in cercanos)
        buenos = [h for h in cercanos if categorias(h) & set(v["categorias"])]
        if buenos:
            estado, h = "detectada", max(buenos, key=lambda x: x["confianza_modelo"])
        elif cercanos:
            estado, h = "categoria_equivocada", max(cercanos, key=lambda x: x["confianza_modelo"])
        else:
            estado, h = "no_detectada", None
        filas.append({"id": v["id"], "archivo": v["archivo"], "lineas": v["lineas"], "esperadas": v["categorias"], "estado": estado,
                      "encontradas": sorted(categorias(h)) if h else [], "confianza": h["confianza_modelo"] if h else None,
                      "estado_verificacion": h["estado_verificacion"] if h else None})
    n = len(filas)
    cuenta = lambda e: sum(1 for f in filas if f["estado"] == e)
    return {"vulnerabilidades": n, "detectadas": cuenta("detectada"), "categoria_equivocada": cuenta("categoria_equivocada"),
            "no_detectadas": cuenta("no_detectada"), "recall": round(cuenta("detectada") / n, 3) if n else None,
            "hallazgos_sin_verdad": sum(1 for h in hallazgos if h["id"] not in usados), "detalle": filas}


def correr(modelos: list[Path], proyectos: dict[str, tuple[Path, dict]], limpios: list[Path], sin_exclusiones: bool,
           umbrales: list[float] | None = None, con_hallazgos: bool = False, analizar_todo: bool = False) -> dict:
    """`umbrales` (--threshold de la CLI, se SUMA a los umbrales por categoría del modelo): con varios, cada modelo se mide
    en cada uno. Comparar modelos con umbrales distintos es injusto; con el barrido se ve cuál detecta más con el mismo ruido.
    `con_hallazgos` guarda además la lista compacta de hallazgos de cada proyecto (`compactar_hallazgos`) en `lista`.
    `analizar_todo` fuerza `--analyze-all` en todos los proyectos (el banco de decisión usa un solo modo para todos)."""
    umbrales = umbrales or [0.5]
    salida: dict = {"modelos": {}}
    for modelo, umbral in [(m, u) for m in modelos for u in umbrales]:
        etiqueta = f"{modelo.stem}" + (f"@{umbral:g}" if len(umbrales) > 1 else "")
        r: dict = {"modelo": modelo.name, "umbral_cli": umbral, "proyectos": {}, "limpio": {}}
        for nombre, (ruta, proyecto) in proyectos.items():
            inicio = time.time()
            reporte = escanear_ruta(ruta, modelo, analizar_todo=proyecto.get("analizar_todo", False) or analizar_todo,
                                    sin_exclusiones=sin_exclusiones, umbral=umbral)
            con_verdad = not proyecto.get("solo_etiqueta")
            r["proyectos"][nombre] = {"version_modelo": reporte["modelo"], "con_verdad": con_verdad, **medir_ruido(reporte),
                                      **(medir_verdad(reporte, proyecto) if con_verdad else {}), "segundos": round(time.time() - inicio)}
            if con_hallazgos:
                r["proyectos"][nombre]["lista"] = compactar_hallazgos(reporte, proyecto)
            p = r["proyectos"][nombre]
            detectadas = (f"{p['detectadas']}/{p['vulnerabilidades']} detectadas · {p['categoria_equivocada']} con otra categoría · "
                          if con_verdad else "solo etiqueta (sin vulnerabilidades localizadas) · ")
            print(f"[{etiqueta}] {nombre}: {detectadas}{p['hallazgos']} hallazgos ({p['hallazgos_por_kloc']}/kloc, "
                  f"{p['pendientes_pct']} % pendientes, {p['bloqueantes']} bloqueantes) · {p['segundos']} s", flush=True)
        for ruta in limpios:
            inicio = time.time()
            reporte = escanear_ruta(ruta, modelo, analizar_todo=True, sin_exclusiones=sin_exclusiones, umbral=umbral)
            r["limpio"][ruta.name] = {"version_modelo": reporte["modelo"], **medir_ruido(reporte), "segundos": round(time.time() - inicio)}
            if con_hallazgos:
                r["limpio"][ruta.name]["lista"] = compactar_hallazgos(reporte, None)
            p = r["limpio"][ruta.name]
            print(f"[{etiqueta}] limpio {ruta.name}: {p['hallazgos']} hallazgos en {p['lineas']} líneas ({p['hallazgos_por_kloc']}/kloc, "
                  f"{p['bloqueantes_por_kloc']} bloqueantes/kloc) · {p['segundos']} s", flush=True)
        salida["modelos"][etiqueta] = r
    return salida


def markdown(r: dict) -> str:
    l = ["# Banco de fiabilidad del escáner", "",
         "Generado por `python scripts/banco_fiabilidad.py`. Usa la CLI tal cual; no entrena ni modifica `models/`.", "",
         "- **Detectada**: un hallazgo cubre la vulnerabilidad conocida con una categoría aceptable (`data/fiabilidad/verdad_conocida.json`).",
         "- **Bloqueante**: severidad alta y estado «potencial» (política D2 del integrador).",
         "- **Hallazgos sin verdad**: no coinciden con ninguna vulnerabilidad documentada; pueden ser falsos positivos o vulnerabilidades no documentadas.", ""]
    nombres = list(r["modelos"])
    todos = sorted({p for m in r["modelos"].values() for p in m["proyectos"]})
    proyectos = [p for p in todos if all(m["proyectos"][p].get("con_verdad", True) for m in r["modelos"].values() if p in m["proyectos"])]
    solo_etiqueta = [p for p in todos if p not in proyectos]
    if solo_etiqueta:
        l += ["## Vulnerables solo con etiqueta (sin vulnerabilidades localizadas por líneas)", "",
              "| Proyecto | Modelo | Líneas | Hallazgos | Por 1000 líneas | Pendientes | Bloqueantes | Bloqueantes por 1000 líneas |", "|---|---|---:|---:|---:|---:|---:|---:|"]
        for p in solo_etiqueta:
            for n in nombres:
                x = r["modelos"][n]["proyectos"].get(p)
                if x:
                    l.append(f"| {p} | `{n}` | {x['lineas']} | {x['hallazgos']} | {x['hallazgos_por_kloc']} | {x['pendientes_pct']} % | "
                             f"{x['bloqueantes']} | {x['bloqueantes_por_kloc']} |")
        l.append("")
    if proyectos:
        l += ["## Vulnerabilidades conocidas", "", "| Proyecto | Modelo | Detectadas | Otra categoría | No detectadas | Recall | Hallazgos | Por 1000 líneas | Pendientes | Bloqueantes | Sin verdad |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for p in proyectos:
            for n in nombres:
                x = r["modelos"][n]["proyectos"].get(p)
                if x:
                    l.append(f"| {p} | `{n}` | {x['detectadas']}/{x['vulnerabilidades']} | {x['categoria_equivocada']} | {x['no_detectadas']} | "
                             f"{x['recall']:.2f} | {x['hallazgos']} | {x['hallazgos_por_kloc']} | {x['pendientes_pct']} % | {x['bloqueantes']} | {x['hallazgos_sin_verdad']} |")
        for p in proyectos:
            l += ["", f"### Detalle · {p}", "", "| Id | Archivo | Líneas | Esperadas | " + " | ".join(f"`{n}`" for n in nombres) + " |",
                  "|---|---|---|---|" + "---|" * len(nombres)]
            base = r["modelos"][nombres[0]]["proyectos"][p]["detalle"]
            for i, f in enumerate(base):
                celdas = []
                for n in nombres:
                    d = r["modelos"][n]["proyectos"][p]["detalle"][i]
                    celdas.append({"detectada": "✔ " + ",".join(d["encontradas"]), "categoria_equivocada": "≠ " + ",".join(d["encontradas"]),
                                   "no_detectada": "✘"}[d["estado"]])
                l.append(f"| {f['id']} | {f['archivo']} | {f['lineas'][0]}-{f['lineas'][1]} | {', '.join(f['esperadas'])} | " + " | ".join(celdas) + " |")
    limpios = sorted({p for m in r["modelos"].values() for p in m["limpio"]})
    if limpios:
        l += ["", "## Código limpio (casi todo hallazgo es un falso positivo)", "",
              "| Corpus | Modelo | Líneas | Hallazgos | Por 1000 líneas | Pendientes | Bloqueantes | Bloqueantes por 1000 líneas |", "|---|---|---:|---:|---:|---:|---:|---:|"]
        for p in limpios:
            for n in nombres:
                x = r["modelos"][n]["limpio"].get(p)
                if x:
                    l.append(f"| {p} | `{n}` | {x['lineas']} | {x['hallazgos']} | {x['hallazgos_por_kloc']} | {x['pendientes_pct']} % | "
                             f"{x['bloqueantes']} | {x['bloqueantes_por_kloc']} |")
    return "\n".join(l) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modelo", action="append", type=Path, help="artefacto .joblib (se puede repetir)")
    ap.add_argument("--verdad", type=Path, default=VERDAD)
    ap.add_argument("--proyecto", action="append", default=[], metavar="NOMBRE=RUTA",
                    help="ruta del proyecto del archivo de verdad (si no está donde dice `ruta`, relativa a la raíz del repo)")
    ap.add_argument("--solo", action="append", default=[], help="medir solo estos proyectos del archivo de verdad")
    ap.add_argument("--limpio", action="append", default=[], type=Path, help="corpus de código limpio (se puede repetir)")
    ap.add_argument("--sin-exclusiones", action="store_true", help="no excluir minificados, pruebas, vendor… (compara el efecto de A1)")
    ap.add_argument("--threshold", action="append", type=float, default=[],
                    help="--threshold de la CLI (0,5 = los umbrales del modelo); repetirlo para un barrido")
    ap.add_argument("--analizar-todo", action="store_true", help="--analyze-all en todos los proyectos, no solo en los que lo piden (analizar_todo)")
    ap.add_argument("--hallazgos", action="store_true",
                    help="guardar también la lista compacta de hallazgos de cada proyecto (insumo de scripts/decision_proyecto.py)")
    ap.add_argument("--registro", type=Path, nargs="?", const=REGISTRO,
                    help="registro del banco de decisión (por defecto data/fiabilidad/banco_decision.json): escanea sus proyectos "
                         "con --analyze-all, los vulnerables solo con etiqueta. Necesita --banco-dir y --grupo")
    ap.add_argument("--banco-dir", type=Path, help="carpeta donde están clonados los proyectos del registro (una subcarpeta por nombre)")
    ap.add_argument("--grupo", choices=("desarrollo", "reservado"), help="qué grupo del registro escanear")
    ap.add_argument("--abrir-reservado", action="store_true",
                    help="confirma que la regla y el corte ya se eligieron y se confirmaron con un commit: `reservado` se escanea una sola vez")
    ap.add_argument("--salida", type=Path, help="base de los archivos .json y .md de salida")
    a = ap.parse_args()
    verdad = json.loads(a.verdad.read_text(encoding="utf-8"))
    rutas = dict(x.split("=", 1) for x in a.proyecto)
    proyectos: dict = {}
    limpios = [p.resolve() for p in a.limpio]
    desde_registro = a.registro is not None
    if desde_registro:
        if not a.banco_dir or not a.grupo:
            ap.error("--registro necesita --banco-dir y --grupo")
        if a.grupo == "reservado" and not a.abrir_reservado:
            ap.error("`reservado` se escanea una sola vez, con la regla y el corte ya elegidos y confirmados con un commit "
                     "(docs/modelo/ampliacion_banco.md). Si ya es el momento, repite con --abrir-reservado")
        p_reg, l_reg = proyectos_del_registro(a.registro, a.banco_dir, a.grupo)
        proyectos.update(p_reg)
        limpios += l_reg
    if not desde_registro or a.proyecto or a.solo:  # con --registro, el archivo de verdad solo entra si se pide
        for nombre, p in verdad["proyectos"].items():
            if a.solo and nombre not in a.solo:
                continue
            ruta = Path(rutas.get(nombre, RAIZ / p["ruta"]))
            if not ruta.exists():
                print(f"(se omite {nombre}: no existe {ruta})", file=sys.stderr)
                continue
            proyectos[nombre] = (ruta, p)
    resultado = correr(a.modelo or [MODELO_POR_DEFECTO], proyectos, limpios, a.sin_exclusiones,
                       a.threshold or None, a.hallazgos, a.analizar_todo or desde_registro)
    if a.salida:
        a.salida.parent.mkdir(parents=True, exist_ok=True)
        a.salida.with_suffix(".json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
        a.salida.with_suffix(".md").write_text(markdown(resultado), encoding="utf-8")
        print(f"Escrito {a.salida.with_suffix('.json')} y {a.salida.with_suffix('.md')}")


if __name__ == "__main__":
    main()
