"""Renderizadores de reportes de vulnminer: HTML y resumen de consola."""
from __future__ import annotations

from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote

_BORDE = "=" * 40
_LINEA = "-" * 40
_ORDEN_SEVERIDAD = {"alta": 0, "media": 1, "baja": 2}
_SIN_MODELO = "dependencias, OpenAPI, application.yml/properties o Java"  # descubrimiento.LENGUAJES_SIN_MODELO


def _lista(valores: list[str]) -> str:
    return escape(", ".join(valores) if valores else "—")


def _ubicacion_html(h: dict) -> str:
    """Archivo y línea señalada, el código de esa línea y el fragmento completo con la línea resaltada."""
    rango = f"{h['linea_inicio']}-{h['linea_fin']}"
    if "linea" not in h:
        return f"<code>{escape(h['archivo'])}:{rango}</code>"
    partes = [f"<code>{escape(h['archivo'])}:{h['linea']}</code>",
              f"<pre class=\"linea\">{escape(h.get('linea_codigo', ''))}</pre>"]
    if h.get("fragmento"):
        filas = []
        tambien = set(h.get("lineas_relevantes", [])) - {h["linea"]}
        for n, texto in enumerate(h["fragmento"].split("\n"), start=h["linea_inicio"]):
            fila = f"{n:>4} | {escape(texto)}"
            if n == h["linea"]:
                fila = f"<mark>{fila}</mark>"
            elif n in tambien:
                fila = f'<mark class="tambien">{fila}</mark>'
            filas.append(fila)
        partes.append(f"<details><summary>Fragmento analizado (líneas {rango})</summary>"
                      f"<pre>{chr(10).join(filas)}</pre></details>")
    return "".join(partes)


def _tokens_html(h: dict) -> str:
    """Campo opcional `explicacion_tokens`: los tokens que más empujaron la predicción (vacío si no está)."""
    exp = h.get("explicacion_tokens")
    if not exp:
        return ""
    items = "".join(f"<li><code>{escape(t['token'])}</code> {t['peso']:+.3f}</li>" for t in exp["tokens"])
    return f'<details><summary>Tokens ({escape(exp["metodo"])})</summary><ul class="tokens">{items}</ul></details>'


def _texto_indicador(i: dict) -> str:
    acuerdo = "coincide con el modelo" if i.get("coincide_con_modelo") else "otra categoría"
    return f"{i['regla']} ({i['cwe']}, línea {i['linea']}, {acuerdo})"


def _indicadores_html(h: dict) -> str:
    """Campo `indicadores_estaticos`: reglas de análisis estático presentes en el fragmento (evidencia, no clasifican)."""
    estaticos = h.get("indicadores_estaticos") or []
    return "<br>".join(escape(_texto_indicador(i)) for i in estaticos) or "—"


def _ancla(h: dict) -> str:
    return h.get("id") or f"{h['archivo']}:{h['linea_inicio']}-{h['linea_fin']}"


def resumen_por_categoria(reporte: dict) -> list[dict]:
    """Hallazgos de cada categoría por microservicio (condición 9 del enunciado: examinar por microservicio y
    categoría). Una fila por categoría de los estándares pedidos, con su estado: las no evaluadas también salen."""
    conteo: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for h in reporte.get("hallazgos", []):
        for c in h["categorias_owasp_2025"] + h["categorias_api_2023"]:
            conteo[c][h["microservicio"]] += 1
    categorias = reporte.get("categorias_disponibles") or [{"id": c} for c in sorted(conteo)]
    return [{"categoria": c["id"], "nombre": c.get("nombre_es", ""), "estado": c.get("estado", ""),
             "total": sum(conteo[c["id"]].values()), "por_microservicio": dict(conteo[c["id"]])} for c in categorias]


def _resumen_categorias_html(reporte: dict) -> str:
    hallazgos = reporte.get("hallazgos", [])
    servicios = sorted(set(reporte.get("microservicios") or []) | {h["microservicio"] for h in hallazgos})
    filas = []
    for fila in resumen_por_categoria(reporte):
        enlaces = ", ".join(
            f'<a href="#{quote(_ancla(h))}">{escape(h["archivo"])}:{h.get("linea", h["linea_inicio"])}</a>'
            for h in hallazgos if fila["categoria"] in h["categorias_owasp_2025"] + h["categorias_api_2023"])
        celdas = "".join(f"<td>{fila['por_microservicio'].get(s, 0)}</td>" for s in servicios)
        filas.append(f"<tr><td><code>{escape(fila['categoria'])}</code> {escape(fila['nombre'])}</td>"
                     f"<td>{escape(fila['estado'])}</td><td>{fila['total']}</td>{celdas}<td>{enlaces or '—'}</td></tr>")
    cabecera = "".join(f"<th>{escape(s)}</th>" for s in servicios)
    return ("<section><h2>Resumen por categoría</h2><table><thead><tr><th>Categoría</th><th>Estado</th>"
            f"<th>Hallazgos</th>{cabecera}<th>Dónde</th></tr></thead><tbody>{''.join(filas)}</tbody></table></section>")


def renderizar_html(reporte: dict) -> str:
    por_servicio = defaultdict(list)
    for hallazgo in reporte.get("hallazgos", []):
        por_servicio[hallazgo["microservicio"]].append(hallazgo)
    filas = []
    for servicio in sorted(por_servicio):
        filas.append(f'<section><h2>Microservicio: {escape(servicio)}</h2>')
        filas.append('<table><thead><tr><th>Archivo y líneas</th><th>Problema potencial</th>'
                     '<th>Categorías OWASP</th><th>Categorías API</th><th>CWE</th><th>Indicadores estáticos</th>'
                     '<th>Severidad</th><th>Confianza</th><th>Estado</th><th>Recomendación</th></tr></thead><tbody>')
        for h in sorted(por_servicio[servicio], key=lambda x: (x["archivo"], x["linea_inicio"])):
            filas.append(
                f'<tr id="{escape(_ancla(h))}">'
                f"<td>{_ubicacion_html(h)}</td>"
                f"<td>{escape(h.get('descripcion') or '—')}</td>"
                f"<td>{_lista(h['categorias_owasp_2025'])}</td>"
                f"<td>{_lista(h['categorias_api_2023'])}</td>"
                f"<td>{_lista(h['cwe'])}</td>"
                f"<td>{_indicadores_html(h)}</td>"
                f"<td class=\"sev-{escape(h['severidad'])}\" title=\"{escape(h.get('justificacion_severidad', ''))}\">"
                f"{escape(h['severidad'])}</td>"
                f"<td>{escape(str(h['confianza_modelo']))}{_tokens_html(h)}</td>"
                f"<td>{escape(h['estado_verificacion'])}</td>"
                f"<td>{escape(h['recomendacion'])}</td>"
                "</tr>"
            )
        filas.append("</tbody></table></section>")
    contenido = _resumen_categorias_html(reporte) + (
        "\n".join(filas) or '<p>No se detectaron hallazgos con el umbral configurado.</p>')
    servicios = reporte.get("microservicios")
    resumen_servicios = f" · Microservicios: {len(servicios)}" if servicios is not None else ""
    sin_modelo = reporte.get("archivos_sin_modelo", 0)
    nota_sin_modelo = (f"<p>{sin_modelo} archivo(s) de {_SIN_MODELO} se descubrieron pero no se clasificaron: "
                       "el modelo no se entrenó con ese tipo de archivos.</p>") if sin_modelo else ""
    fuera = reporte.get("archivos_fuera_de_microservicios", 0)
    if fuera:
        nota_sin_modelo += (f"<p>{fuera} archivo(s) no pertenecen a ningún microservicio y no se analizaron.</p>")
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Reporte vulnminer</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #17202a; }}
header {{ border-bottom: 2px solid #34495e; margin-bottom: 1.5rem; }}
table {{ border-collapse: collapse; width: 100%; margin-bottom: 2rem; font-size: .9rem; }}
th, td {{ border: 1px solid #d5d8dc; padding: .55rem; text-align: left; vertical-align: top; }}
th {{ background: #ecf0f1; }} code {{ white-space: nowrap; }}
pre {{ margin: .3rem 0; font-size: .8rem; white-space: pre; overflow-x: auto; }}
pre.linea {{ background: #fdf2e9; padding: .2rem .4rem; white-space: pre-wrap; }}
mark {{ background: #fad7a0; font-weight: 700; }} mark.tambien {{ background: #fdf2e9; font-weight: 400; }}
ul.tokens {{ margin: .2rem 0; padding-left: 1rem; font-size: .8rem; }}
.sev-alta {{ color: #922b21; font-weight: 700; }}
.sev-media {{ color: #9a7d0a; font-weight: 700; }}
.sev-baja {{ color: #1e8449; font-weight: 700; }}
</style></head><body>
<header><h1>Reporte vulnminer</h1>
<p>Modelo: {escape(str(reporte.get('modelo', 'desconocido')))} · Raíz: {escape(str(reporte.get('raiz', '')))}</p>
<p>Archivos: {reporte.get('archivos_analizados', 0)} · Fragmentos: {reporte.get('fragmentos_analizados', 0)} · Hallazgos: {len(reporte.get('hallazgos', []))}{resumen_servicios}</p>
{nota_sin_modelo}</header>{contenido}</body></html>"""


def _ordenar(hallazgos: list[dict]) -> list[dict]:
    """Primero los que una regla estática confirma, al final los pendientes de revisión; dentro de cada grupo, más
    severos primero y luego los de mayor confianza del modelo."""
    return sorted(hallazgos, key=lambda h: (str(h.get("estado_verificacion", "")).startswith("pendiente"),
                                            not any(i.get("coincide_con_modelo") for i in h.get("indicadores_estaticos", [])),
                                            _ORDEN_SEVERIDAD.get(h.get("severidad"), 3),
                                            -float(h.get("confianza_modelo", 0)), h["archivo"], h["linea_inicio"]))


def _codigo_consola(h: dict, contexto: int = 3, ancho: int = 110) -> list[str]:
    """Código del fragmento con número de línea; «>» marca la línea que más pesó para el modelo y «*» las que
    también pesaron (al menos la mitad que ella).

    Si el fragmento es largo, se muestran solo `contexto` líneas antes y después de la señalada (el reporte JSON y
    el HTML traen el fragmento completo).
    """
    texto = h.get("fragmento")
    if not texto:
        return [f"> {h['linea']:>4} | {h.get('linea_codigo', '')}"]
    filas = list(enumerate(texto.split("\n"), start=h["linea_inicio"]))
    if len(filas) > 2 * contexto + 3:
        filas = [(n, t) for n, t in filas if abs(n - h["linea"]) <= contexto]
    tambien = set(h.get("lineas_relevantes", [])) - {h["linea"]}
    salida = []
    if filas and filas[0][0] > h["linea_inicio"]:
        salida.append("       ...")
    for n, t in filas:
        t = t.rstrip()
        t = t if len(t) <= ancho else t[:ancho - 3] + "..."
        marca = ">" if n == h["linea"] else ("*" if n in tambien else " ")
        salida.append(f"{marca} {n:>4} | {t}")
    if filas and filas[-1][0] < h["linea_fin"]:
        salida.append("       ...")
    return salida


def resumen_consola(reporte: dict, generados=(), max_hallazgos: int = 20) -> str:
    """Resumen de resultados con el formato de ejemplo del enunciado (sección 8.3.1).

    Detalla hasta `max_hallazgos` hallazgos (0 = todos), ordenados por severidad y confianza; el reporte JSON/HTML
    los incluye todos. `generados` son las rutas de los reportes escritos.
    """
    hallazgos = _ordenar(reporte.get("hallazgos", []))
    servicios = reporte.get("microservicios")
    lineas = [_BORDE, "VULNMINER - SECURITY SCAN", _BORDE, "",
              f"Proyecto: {reporte.get('proyecto') or Path(str(reporte.get('raiz', '.'))).name or '.'}", "",
              f"Microservicios identificados: {len(servicios) if servicios is not None else '?'}",
              f"Archivos analizados: {reporte.get('archivos_analizados', 0)}"]
    if reporte.get("modo") == "cambios":   # modo PR: lo que no se analizó es lo que el PR no tocó o no es analizable
        lineas.append(f"Modo PR: {reporte.get('archivos_modificados', 0)} archivo(s) en la lista de cambios, "
                      f"{reporte.get('archivos_modificados_ignorados', 0)} sin analizar (borrados, fuera de la ruta "
                      "o de un tipo que no se analiza)")
    if reporte.get("archivos_sin_modelo"):
        lineas.append(f"Archivos sin cobertura del modelo ({_SIN_MODELO}): {reporte['archivos_sin_modelo']}")
    if reporte.get("archivos_fuera_de_microservicios"):
        lineas.append("Archivos fuera de microservicios (no analizados): "
                      f"{reporte['archivos_fuera_de_microservicios']}")
    lineas.append(f"Hallazgos potenciales: {len(hallazgos)}")
    if "resultado_general" in reporte:   # contrato C1; los reportes anteriores no lo traen
        lineas.append(f"Hallazgos bloqueantes: {reporte.get('bloqueantes', 0)}")
        lineas.append(f"Resultado: {reporte['resultado_general']}")
        if reporte.get("politica"):
            lineas.append(f"Política de bloqueo: {reporte['politica'].get('archivo') or 'por defecto'}")
        if reporte.get("commit"):
            lineas.append(f"Commit analizado: {reporte['commit']}")
    if not hallazgos:
        lineas += ["", "No se detectaron hallazgos con el umbral configurado."]
    mostrados = hallazgos if max_hallazgos <= 0 else hallazgos[:max_hallazgos]
    for numero, h in enumerate(mostrados, start=1):
        rango = (str(h["linea_inicio"]) if h["linea_fin"] <= h["linea_inicio"]
                 else f"{h['linea_inicio']}-{h['linea_fin']}")
        lineas += ["", _LINEA, f"HALLAZGO {numero:03d}", _LINEA, "",
                   f"Servicio: {h['microservicio']}", f"Archivo: {h['archivo']}"]
        if "linea" in h:
            leyenda = " (> linea señalada, * tambien pesó)" if len(h.get("lineas_relevantes", [])) > 1 else ""
            lineas += [f"Linea: {h['linea']}", f"Fragmento analizado: lineas {rango}{leyenda}", ""]
            lineas += _codigo_consola(h)
        else:
            lineas.append(f"Linea: {rango}")
        lineas += ["",
                   f"OWASP Top 10: {', '.join(h['categorias_owasp_2025']) or '-'}",
                   f"OWASP API: {', '.join(h['categorias_api_2023']) or '-'}", "",
                   "Problema potencial:", h.get("descripcion") or "-", "",
                   "Indicadores estáticos: " + ("; ".join(_texto_indicador(i) for i in h.get("indicadores_estaticos") or [])
                                                or "-"),
                   f"Confianza del modelo: {float(h['confianza_modelo']):.2f}",
                   f"Severidad estimada: {str(h['severidad']).capitalize()}",
                   f"Estado: {h['estado_verificacion']}"]
        if "bloqueante" in h:   # lo decide la política; los reportes anteriores no lo traen
            lineas.append(f"Bloqueante: {'Sí' if h['bloqueante'] else 'No'}")
    if len(mostrados) < len(hallazgos):
        lineas += ["", f"... y {len(hallazgos) - len(mostrados)} hallazgo(s) más en el reporte "
                       "(ordenados por severidad y confianza)."]
    lineas += ["", _LINEA, "REPORTES GENERADOS", _LINEA] + ([str(g) for g in generados] or ["(ninguno)"]) + [_BORDE]
    return "\n".join(lineas)
