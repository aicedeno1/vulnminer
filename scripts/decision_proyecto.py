#!/usr/bin/env python3
"""A4 · Decisión por proyecto: ¿el escáner distingue un proyecto con vulnerabilidades de uno limpio?

`scripts/banco_fiabilidad.py --hallazgos` guarda los hallazgos de cada proyecto. Aquí se resume cada proyecto en un
número (una *regla de decisión*) y se mide qué tan bien ese número separa los vulnerables de los limpios. No entrena nada,
no abre `test` y no toca `models/`.

Qué se mide, y por qué esas tres cosas:

  * **AUC**: probabilidad de que un proyecto vulnerable puntúe más alto que uno limpio (0,5 = azar, 1 = los separa a todos).
    No depende de ningún corte, así que no premia haber elegido bien un umbral mirando los mismos proyectos.
  * **p exacto**: con tan pocos proyectos, separar bien puede ser suerte. Se reparten las etiquetas «vulnerable / limpio» de
    todas las formas posibles y se cuenta en cuántas el AUC sería igual o mejor. Con 4 vulnerables y 3 limpios el mínimo
    posible es 1/35 (2,9 %): ni una separación perfecta prueba mucho.
  * **Dejar un proyecto fuera**: el corte se elige con los demás proyectos y se aplica al que se dejó fuera. Es lo más cerca
    de «un proyecto nuevo» que permite un banco chico.

Reglas probadas (fijas, no se ajustan): bloqueantes por 1000 líneas, cantidad de bloqueantes, hallazgos por 1000 líneas y la
suma de confianza de los 5 hallazgos más confiables. Uso:

  python scripts/decision_proyecto.py --banco ruta/banco.json [--banco otra.json ...] [--sin demo_microservices] [--salida docs/modelo/decision_proyecto]

Con varios `--banco` se unen las corridas (mismos modelos y umbrales, ningún proyecto repetido). Con 6 o más proyectos de las dos clases
elige además UNA combinación con el criterio mecánico de `elegir_combinacion` (docs/modelo/ampliacion_banco.md).
"""
from __future__ import annotations

import argparse
import json
import random
from itertools import combinations
from math import comb
from pathlib import Path

REGLAS = {
    "bloqueantes_por_kloc": "Bloqueantes por 1000 líneas (severidad alta y estado «potencial»)",
    "bloqueantes": "Cantidad de bloqueantes",
    "hallazgos_por_kloc": "Hallazgos por 1000 líneas",
    "top5_confianza": "Suma de la confianza de los 5 hallazgos más confiables (de 0 a 5)",
}
# Criterio de elección en desarrollo (docs/modelo/ampliacion_banco.md): orden de desempate entre reglas y puerta mínima.
ORDEN_DE_REGLAS = ["bloqueantes_por_kloc", "hallazgos_por_kloc", "bloqueantes", "top5_confianza"]
PUERTA_DE_DESARROLLO = 0.75


def puntajes(proyecto: dict) -> dict[str, float]:
    """Resume un proyecto en un número por regla. `proyecto` es una entrada de `proyectos` o `limpio` del banco, con `lista`."""
    lista = proyecto["lista"]
    kloc = max(proyecto["lineas"], 1) / 1000
    bloqueantes = sum(1 for h in lista if h["bloqueante"])
    mejores = sorted((h["confianza"] for h in lista), reverse=True)[:5]
    return {"bloqueantes_por_kloc": bloqueantes / kloc, "bloqueantes": float(bloqueantes),
            "hallazgos_por_kloc": len(lista) / kloc, "top5_confianza": float(sum(mejores))}


def auc(positivos: list[float], negativos: list[float]) -> float:
    """Probabilidad de que un positivo puntúe más que un negativo (los empates cuentan la mitad)."""
    pares = [(p > n) + 0.5 * (p == n) for p in positivos for n in negativos]
    return sum(pares) / len(pares)


def _auc_de(valores: list[float], es_positivo: list[bool]) -> float:
    return auc([v for v, e in zip(valores, es_positivo) if e], [v for v, e in zip(valores, es_positivo) if not e])


def p_permutacion(valores: list[float], es_positivo: list[bool], maximo_exacto: int = 200_000, muestras: int = 20_000,
                  semilla: int = 0) -> float:
    """Fracción de repartos de etiquetas (con la misma cantidad de positivos) cuyo AUC iguala o supera al observado.
    Exacto si hay pocos repartos; si no, una muestra con semilla fija."""
    n, k = len(valores), sum(es_positivo)
    observado = _auc_de(valores, es_positivo)
    if comb(n, k) <= maximo_exacto:
        repartos = (set(c) for c in combinations(range(n), k))
        total = comb(n, k)
    else:
        azar = random.Random(semilla)
        repartos = (set(azar.sample(range(n), k)) for _ in range(muestras))
        total = muestras
    mejores = sum(1 for r in repartos if _auc_de(valores, [i in r for i in range(n)]) >= observado - 1e-12)
    return mejores / total


def corte_optimo(valores: list[float], es_positivo: list[bool]) -> float:
    """Corte (`valor >= corte` es «vulnerable») que maximiza la exactitud balanceada; entre empates, el del medio."""
    distintos = sorted(set(valores))
    candidatos = [distintos[0] - 1.0] + [(a + b) / 2 for a, b in zip(distintos, distintos[1:])] + [distintos[-1] + 1.0]
    positivos = [v for v, e in zip(valores, es_positivo) if e]
    negativos = [v for v, e in zip(valores, es_positivo) if not e]

    def balanceada(corte: float) -> float:
        return (sum(v >= corte for v in positivos) / len(positivos) + sum(v < corte for v in negativos) / len(negativos)) / 2

    mejor = max(balanceada(c) for c in candidatos)
    optimos = [c for c in candidatos if balanceada(c) >= mejor - 1e-12]
    return optimos[len(optimos) // 2]


def dejar_uno_fuera(nombres: list[str], valores: list[float], es_positivo: list[bool]) -> list[dict]:
    """Para cada proyecto: corte elegido con los demás y qué dice para él. Necesita al menos un positivo y un negativo en el resto."""
    filas = []
    for i, nombre in enumerate(nombres):
        resto = [j for j in range(len(nombres)) if j != i]
        if not any(es_positivo[j] for j in resto) or all(es_positivo[j] for j in resto):
            continue
        corte = corte_optimo([valores[j] for j in resto], [es_positivo[j] for j in resto])
        dice_vulnerable = valores[i] >= corte
        filas.append({"proyecto": nombre, "valor": round(valores[i], 3), "corte": round(corte, 3),
                      "dice_vulnerable": dice_vulnerable, "es_vulnerable": es_positivo[i], "acierta": dice_vulnerable == es_positivo[i]})
    return filas


def evaluar_regla(nombres: list[str], valores: list[float], es_positivo: list[bool]) -> dict:
    positivos = [v for v, e in zip(valores, es_positivo) if e]
    negativos = [v for v, e in zip(valores, es_positivo) if not e]
    fuera = dejar_uno_fuera(nombres, valores, es_positivo)
    return {"auc": round(_auc_de(valores, es_positivo), 3), "p_exacto": round(p_permutacion(valores, es_positivo), 4),
            "menor_vulnerable": round(min(positivos), 3), "mayor_limpio": round(max(negativos), 3),
            "los_separa": min(positivos) > max(negativos),
            "dejar_uno_fuera": {"aciertos": sum(f["acierta"] for f in fuera), "de": len(fuera),
                                "balanceada": round(exactitud_balanceada(fuera), 4),
                                "fallan": [f["proyecto"] for f in fuera if not f["acierta"]], "detalle": fuera}}


def exactitud_balanceada(filas: list[dict]) -> float:
    """Media de la sensibilidad (vulnerables que acierta) y la especificidad (limpios que acierta) de `dejar_uno_fuera`."""
    v = [f["acierta"] for f in filas if f["es_vulnerable"]]
    l = [f["acierta"] for f in filas if not f["es_vulnerable"]]
    tasas = [sum(x) / len(x) for x in (v, l) if x]  # con muy pocos proyectos puede faltar una clase: se promedia lo que hay
    return sum(tasas) / len(tasas) if tasas else 0.0


def elegir_combinacion(resultado: dict, puerta: float = PUERTA_DE_DESARROLLO) -> dict:
    """Elige UNA combinación (modelo, umbral, regla) de forma mecánica, con el criterio escrito en `docs/modelo/ampliacion_banco.md`:

    1. mayor exactitud balanceada al dejar un proyecto fuera; 2. mayor AUC; 3. orden de `ORDEN_DE_REGLAS`; 4. el modelo que se pasó
    primero al banco (el de la CLI) antes que el candidato; 5. el umbral más bajo. El corte es `corte_optimo` con todos los
    proyectos. `pasa_la_puerta` es False si la exactitud balanceada no llega a `puerta`: entonces no se abre `reservado`."""
    modelos = list(dict.fromkeys(e.rsplit("@", 1)[0] for e in resultado["modelos"]))
    candidatos = []
    for etiqueta, m in resultado["modelos"].items():
        modelo, umbral = etiqueta.rsplit("@", 1)
        for regla, x in m["reglas"].items():
            clave = (-x["dejar_uno_fuera"]["balanceada"], -x["auc"], ORDEN_DE_REGLAS.index(regla), modelos.index(modelo), float(umbral))
            candidatos.append((clave, etiqueta, regla, x))
    clave, etiqueta, regla, x = min(candidatos, key=lambda c: c[0])
    proyectos = resultado["modelos"][etiqueta]["proyectos"]
    nombres = list(proyectos)
    valores = [proyectos[n]["puntajes"][regla] for n in nombres]
    positivos = [proyectos[n]["vulnerable"] for n in nombres]
    return {"combinacion": etiqueta, "regla": regla, "corte": round(corte_optimo(valores, positivos), 3),
            "balanceada_al_dejar_uno_fuera": x["dejar_uno_fuera"]["balanceada"], "auc": x["auc"], "puerta": puerta,
            "pasa_la_puerta": x["dejar_uno_fuera"]["balanceada"] >= puerta, "proyectos": len(nombres),
            "empatadas_en_el_primer_criterio": sum(1 for c in candidatos if c[0][0] == clave[0])}


def hechos(proyecto: dict) -> dict:
    """Cuántos hallazgos de un proyecto vulnerable son vulnerabilidades documentadas (cota inferior de la precisión)."""
    lista = proyecto["lista"]
    return {"hallazgos": len(lista), "verdaderos": sum(h["etiqueta"] == "verdadero" for h in lista),
            "bloqueantes": sum(h["bloqueante"] for h in lista),
            "bloqueantes_verdaderos": sum(h["bloqueante"] and h["etiqueta"] == "verdadero" for h in lista)}


def wilson(aciertos: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de Wilson (95 % por defecto) de una proporción: más fiable que el normal con pocos proyectos."""
    if n == 0:
        return (0.0, 1.0)
    p = aciertos / n
    centro = p + z * z / (2 * n)
    margen = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    denominador = 1 + z * z / n
    return (max(0.0, (centro - margen) / denominador), min(1.0, (centro + margen) / denominador))


def aplicar_regla_fijada(banco: dict, eleccion: dict, tipos: dict[str, str] | None = None, minimo_aciertos: int = 12) -> dict:
    """Aplica a proyectos NUEVOS la regla ya fijada (`eleccion` de `analizar`: combinación, regla y corte). No elige ni ajusta nada.

    Busca en `banco` la corrida del modelo y el umbral de la combinación (por el nombre del `.joblib` y `umbral_cli`, no por la
    etiqueta), puntúa cada proyecto con la regla y lo declara vulnerable si el valor llega al corte. `tipos` (nombre → «aplicacion» o
    «biblioteca») permite informar también por tipo. `cumple_el_criterio` es el criterio escrito antes de escanear (por defecto 12
    de 13): con menos aciertos el resultado es «no se logra»."""
    modelo, umbral = eleccion["combinacion"].rsplit("@", 1)
    entrada = next((m for m in banco["modelos"].values()
                    if Path(m["modelo"]).stem == modelo and abs(m["umbral_cli"] - float(umbral)) < 1e-9), None)
    if entrada is None:
        raise ValueError(f"el banco no trae la corrida de {eleccion['combinacion']}")
    unidades = [(n, p, True) for n, p in entrada["proyectos"].items()] + [(n, p, False) for n, p in entrada["limpio"].items()]
    filas = []
    for nombre, proyecto, es_vulnerable in unidades:
        valor = puntajes(proyecto)[eleccion["regla"]]
        dice = valor >= eleccion["corte"]
        filas.append({"proyecto": nombre, "es_vulnerable": es_vulnerable, "tipo": (tipos or {}).get(nombre), "lineas": proyecto["lineas"],
                      "valor": round(valor, 3), "dice_vulnerable": dice, "acierta": dice == es_vulnerable})
    n = len(filas)
    aciertos = sum(f["acierta"] for f in filas)
    positivos = [f["valor"] for f in filas if f["es_vulnerable"]]
    negativos = [f["valor"] for f in filas if not f["es_vulnerable"]]
    bajo, alto = wilson(aciertos, n)

    def tasa(sel):
        return round(sum(f["acierta"] for f in sel) / len(sel), 3) if sel else None

    por_tipo = {}
    for tipo in sorted({f["tipo"] for f in filas if f["tipo"]}):
        sel = [f for f in filas if f["tipo"] == tipo]
        por_tipo[tipo] = {"aciertos": sum(f["acierta"] for f in sel), "de": len(sel), "fallan": [f["proyecto"] for f in sel if not f["acierta"]]}
    return {"combinacion": eleccion["combinacion"], "regla": eleccion["regla"], "corte": eleccion["corte"], "proyectos": n,
            "aciertos": aciertos, "exactitud": round(aciertos / n, 3), "wilson_95": [round(bajo, 3), round(alto, 3)],
            "sensibilidad": tasa([f for f in filas if f["es_vulnerable"]]), "especificidad": tasa([f for f in filas if not f["es_vulnerable"]]),
            "auc": round(auc(positivos, negativos), 3) if positivos and negativos else None,
            "fallan": [f["proyecto"] for f in filas if not f["acierta"]], "minimo_aciertos": minimo_aciertos,
            "cumple_el_criterio": aciertos >= minimo_aciertos, "por_tipo": por_tipo, "filas": filas}


def markdown_fijada(r: dict) -> str:
    n_v = sum(f["es_vulnerable"] for f in r["filas"])
    l = ["# Resultado en los proyectos reservados", "",
         "Generado por `python scripts/decision_proyecto.py --regla-fijada`. La regla se tomó **tal cual** de `decision_desarrollo.json` (fijada con un commit "
         "antes de escanear): no se ajustó nada con estos proyectos y se escanearon **una sola vez**.", "",
         f"- **Regla:** con `{r['combinacion']}`, un proyecto con `{r['regla']}` ≥ **{r['corte']:g}** se declara vulnerable.",
         f"- **Aciertos: {r['aciertos']} de {r['proyectos']}** ({n_v} vulnerables y {r['proyectos'] - n_v} limpios) · exactitud {r['exactitud']:.3f} · "
         f"intervalo de Wilson 95 %: {r['wilson_95'][0]:.2f} a {r['wilson_95'][1]:.2f}.",
         f"- **Sensibilidad** (vulnerables que declara vulnerables): {r['sensibilidad']} · **especificidad** (limpios que declara limpios): {r['especificidad']} · AUC {r['auc']}.",
         f"- **Criterio fijado antes de escanear:** acertar {r['minimo_aciertos']} de {r['proyectos']}. "
         + ("**Se cumple.**" if r["cumple_el_criterio"] else "**No se cumple: la regla no se logra con estos proyectos y así se informa.**"),
         f"- **Falla en:** {', '.join(r['fallan']) or 'ninguno'}."]
    if r["por_tipo"]:
        l += ["", "## Por tipo de proyecto", "", "| Tipo | Aciertos | Falla en |", "|---|---:|---|"]
        l += [f"| {t} | {x['aciertos']}/{x['de']} | {', '.join(x['fallan']) or '—'} |" for t, x in r["por_tipo"].items()]
    l += ["", "## Por proyecto", "", "| Proyecto | Clase | Tipo | Líneas | Valor | Dice | ¿Acierta? |", "|---|---|---|---:|---:|---|:---:|"]
    for f in sorted(r["filas"], key=lambda f: -f["valor"]):
        l.append(f"| {f['proyecto']} | {'vulnerable' if f['es_vulnerable'] else 'limpio'} | {f['tipo'] or '—'} | {f['lineas']} | {f['valor']:g} | "
                 f"{'vulnerable' if f['dice_vulnerable'] else 'limpio'} | {'sí' if f['acierta'] else '**no**'} |")
    l += ["", "Cómo leerlo: 13 proyectos dan un intervalo ancho (con 12 de 13, de 0,67 a 0,99). Los «vulnerables» lo son a propósito y los «limpios» "
          "son proyectos maduros: es una versión optimista del problema real. Ver `ampliacion_banco.md`."]
    return "\n".join(l) + "\n"


def unir_bancos(bancos: list[dict]) -> dict:
    """Une varias salidas de `banco_fiabilidad.py --hallazgos` (p. ej. los proyectos ya vistos y los del registro) en una sola.

    Todas deben traer los mismos modelos y umbrales, y ningún proyecto puede estar en dos."""
    if not bancos:
        raise ValueError("hace falta al menos un banco")
    etiquetas = list(bancos[0]["modelos"])
    for b in bancos[1:]:
        if list(b["modelos"]) != etiquetas:
            raise ValueError("los bancos no traen los mismos modelos y umbrales")
    unido: dict = {"modelos": {}}
    for etiqueta in etiquetas:
        proyectos: dict = {}
        limpios: dict = {}
        for b in bancos:
            m = b["modelos"][etiqueta]
            for destino, origen in ((proyectos, m["proyectos"]), (limpios, m["limpio"])):
                repetidos = set(destino) & set(origen)
                if repetidos:
                    raise ValueError(f"proyecto repetido en dos bancos: {', '.join(sorted(repetidos))}")
                destino.update(origen)
        if set(proyectos) & set(limpios):
            raise ValueError(f"un proyecto no puede ser vulnerable y limpio: {', '.join(sorted(set(proyectos) & set(limpios)))}")
        unido["modelos"][etiqueta] = {**bancos[0]["modelos"][etiqueta], "proyectos": proyectos, "limpio": limpios}
    return unido


def analizar(banco: dict, sin: list[str]) -> dict:
    salida: dict = {"sin": sin, "reglas": REGLAS, "modelos": {}}
    for etiqueta, m in banco["modelos"].items():
        unidades = [(n, p, True) for n, p in m["proyectos"].items() if n not in sin] + \
                   [(n, p, False) for n, p in m["limpio"].items() if n not in sin]
        nombres = [n for n, _, _ in unidades]
        es_positivo = [e for _, _, e in unidades]
        resumen = [puntajes(p) for _, p, _ in unidades]
        salida["modelos"][etiqueta] = {
            "proyectos": {n: {"vulnerable": e, "lineas": p["lineas"], "puntajes": {k: round(v, 3) for k, v in r.items()}}
                          for (n, p, e), r in zip(unidades, resumen)},
            # Solo los proyectos con vulnerabilidades localizadas por líneas: en los que solo traen la etiqueta no hay «verdaderos».
            "hechos_vulnerables": {n: hechos(p) for n, p, e in unidades if e and p.get("con_verdad", True)},
            "reglas": {regla: evaluar_regla(nombres, [r[regla] for r in resumen], es_positivo) for regla in REGLAS}}
    salida["eleccion"] = elegir_combinacion(salida) if len(set(es_positivo)) == 2 and len(nombres) >= 6 else None
    return salida


def _pct(x: float) -> str:
    return f"{100 * x:.2g}".replace(".", ",") + " %"  # 2 cifras significativas: 6,7 %; 0,0041 % si hay muchos proyectos


def markdown(r: dict, detalle: list[str]) -> str:
    primero = next(iter(r["modelos"].values()))
    n_v = sum(p["vulnerable"] for p in primero["proyectos"].values())
    n_l = len(primero["proyectos"]) - n_v
    minimo = 1 / comb(n_v + n_l, n_v)
    probadas = len(r["modelos"]) * len(REGLAS)
    l = ["# Decisión por proyecto", "",
         "Generado por `python scripts/decision_proyecto.py` a partir de `scripts/banco_fiabilidad.py --hallazgos`. No entrena ni abre `test`.", "",
         f"Proyectos: **{n_v} vulnerables** ({', '.join(n for n, p in primero['proyectos'].items() if p['vulnerable'])}) y "
         f"**{n_l} limpios** ({', '.join(n for n, p in primero['proyectos'].items() if not p['vulnerable'])})."
         + (f" Se dejó fuera: {', '.join(r['sin'])}." if r["sin"] else ""), "",
         f"- **AUC**: probabilidad de que un proyecto vulnerable puntúe más alto que uno limpio (0,5 = azar; 1 = los separa a todos).",
         f"- **p exacto**: fracción de repartos de etiquetas con un AUC igual o mejor. **Con {n_v} + {n_l} proyectos el mínimo posible es "
         f"{_pct(minimo)}**, y se probaron {probadas} combinaciones (modelo, umbral y regla): aun una separación perfecta pudo salir por azar.",
         "- **Dejar uno fuera**: el corte se elige con los otros proyectos y se aplica al que quedó fuera.", "",
         "## Reglas", "", "| Regla | Qué mide |", "|---|---|"]
    l += [f"| `{k}` | {v} |" for k, v in r["reglas"].items()]
    l += ["", "## Resultado por modelo, umbral de la CLI y regla", "",
          "| Modelo @ `--threshold` | Regla | AUC | p exacto | Menor vulnerable | Mayor limpio | ¿Los separa? | Dejar uno fuera | Falla en |",
          "|---|---|---:|---:|---:|---:|:---:|---:|---|"]
    for etiqueta, m in r["modelos"].items():
        for regla, x in m["reglas"].items():
            f = x["dejar_uno_fuera"]
            l.append(f"| `{etiqueta}` | `{regla}` | {x['auc']:.2f} | {x['p_exacto']:.3f} | {x['menor_vulnerable']:g} | {x['mayor_limpio']:g} | "
                     f"{'sí' if x['los_separa'] else 'no'} | {f['aciertos']}/{f['de']} | {', '.join(f['fallan']) or '—'} |")
    e = r.get("eleccion")
    if e:
        l += ["", "## Elección de la combinación (criterio mecánico de `elegir_combinacion`)", "",
              f"- **Combinación:** `{e['combinacion']}` con la regla `{e['regla']}` (de {len(r['modelos']) * len(REGLAS)} probadas con {e['proyectos']} proyectos).",
              f"- **Corte:** `{e['corte']:g}` (un proyecto con un valor mayor o igual se declara vulnerable).",
              f"- **Exactitud balanceada al dejar uno fuera:** {e['balanceada_al_dejar_uno_fuera']:.3f} · AUC {e['auc']:.2f} · "
              f"empatadas en ese primer criterio: {e['empatadas_en_el_primer_criterio']}.",
              f"- **Puerta de {e['puerta']:g}:** " + ("**la pasa**: se puede abrir `reservado` cuando el equipo confirme la regla con un commit."
                                                     if e["pasa_la_puerta"] else "**no la pasa: no se abre `reservado`**; ninguna regla pasa el desarrollo."),
              "- Esta cifra es de **desarrollo**, con la mejor de las combinaciones: es optimista y **no es el resultado**; el resultado es el de `reservado`."]
    for etiqueta in detalle:
        m = r["modelos"][etiqueta]
        l += ["", f"## Detalle · `{etiqueta}`", "", "| Proyecto | Tipo | Líneas | " + " | ".join(f"`{k}`" for k in REGLAS) + " |",
              "|---|---|---:|" + "---:|" * len(REGLAS)]
        for n, p in m["proyectos"].items():
            l.append(f"| {n} | {'vulnerable' if p['vulnerable'] else 'limpio'} | {p['lineas']} | " +
                     " | ".join(f"{p['puntajes'][k]:g}" for k in REGLAS) + " |")
        l += ["", "Cuántos hallazgos de los proyectos vulnerables son una vulnerabilidad documentada (cota inferior de la precisión: "
              "los demás pueden ser vulnerabilidades no documentadas):", "",
              "| Proyecto | Hallazgos | Verdaderos | Bloqueantes | Bloqueantes verdaderos |", "|---|---:|---:|---:|---:|"]
        for n, h in m["hechos_vulnerables"].items():
            l.append(f"| {n} | {h['hallazgos']} | {h['verdaderos']} | {h['bloqueantes']} | {h['bloqueantes_verdaderos']} |")
    return "\n".join(l) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--banco", type=Path, action="append", required=True,
                    help="salida .json de banco_fiabilidad.py --hallazgos; se puede repetir para unir corridas (mismos modelos y umbrales)")
    ap.add_argument("--sin", action="append", default=[], help="dejar fuera un proyecto (p. ej. demo_microservices, que es del equipo)")
    ap.add_argument("--detalle", action="append", default=[], help="modelo@umbral del que mostrar los puntajes por proyecto (por defecto, el primero y el último)")
    ap.add_argument("--salida", type=Path, help="base de los archivos .json y .md de salida")
    ap.add_argument("--regla-fijada", type=Path, metavar="DECISION.json",
                    help="aplica la regla ya elegida (la `eleccion` de ese archivo, p. ej. docs/modelo/decision_desarrollo.json) a los proyectos "
                         "del banco, sin elegir nada: es el paso de `reservado`")
    ap.add_argument("--registro", type=Path, help="banco_decision.json, para informar también por tipo (aplicación o biblioteca)")
    ap.add_argument("--minimo-aciertos", type=int, default=12, help="criterio de éxito fijado antes de escanear (12 de 13)")
    a = ap.parse_args()
    if a.regla_fijada:
        eleccion = json.loads(a.regla_fijada.read_text(encoding="utf-8"))["eleccion"]
        tipos = {}
        if a.registro:
            tipos = {p["nombre"]: p["tipo"] for p in json.loads(a.registro.read_text(encoding="utf-8"))["proyectos"]}
        banco = unir_bancos([json.loads(b.read_text(encoding="utf-8")) for b in a.banco])
        r = aplicar_regla_fijada(banco, eleccion, tipos, a.minimo_aciertos)
        texto = markdown_fijada(r)
        if a.salida:
            a.salida.parent.mkdir(parents=True, exist_ok=True)
            a.salida.with_suffix(".json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
            a.salida.with_suffix(".md").write_text(texto, encoding="utf-8")
            print(f"Escrito {a.salida.with_suffix('.json')} y {a.salida.with_suffix('.md')}")
        else:
            print(texto)
        return
    banco = unir_bancos([json.loads(b.read_text(encoding="utf-8")) for b in a.banco])
    resultado = analizar(banco, a.sin)
    etiquetas = list(resultado["modelos"])
    texto = markdown(resultado, a.detalle or [etiquetas[0], etiquetas[-1]])
    if a.salida:
        a.salida.parent.mkdir(parents=True, exist_ok=True)
        a.salida.with_suffix(".json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
        a.salida.with_suffix(".md").write_text(texto, encoding="utf-8")
        print(f"Escrito {a.salida.with_suffix('.json')} y {a.salida.with_suffix('.md')}")
    else:
        print(texto)


if __name__ == "__main__":
    main()
