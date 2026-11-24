"""Renderizadores de reportes de vulnminer: HTML y resumen de consola."""
from __future__ import annotations

from collections import defaultdict
from html import escape
from pathlib import Path

_BORDE = "=" * 40
_LINEA = "-" * 40
_ORDEN_SEVERIDAD = {"alta": 0, "media": 1, "baja": 2}


def _lista(valores: list[str]) -> str:
    return escape(", ".join(valores) if valores else "—")


def renderizar_html(reporte: dict) -> str:
    por_servicio = defaultdict(list)
    for hallazgo in reporte.get("hallazgos", []):
        por_servicio[hallazgo["microservicio"]].append(hallazgo)
    filas = []
    for servicio in sorted(por_servicio):
        filas.append(f'<section><h2>Microservicio: {escape(servicio)}</h2>')
        filas.append('<table><thead><tr><th>Archivo y líneas</th><th>Problema potencial</th>'
                     '<th>Categorías OWASP</th><th>Categorías API</th><th>CWE</th><th>Severidad</th>'
                     '<th>Confianza</th><th>Estado</th><th>Recomendación</th></tr></thead><tbody>')
        for h in sorted(por_servicio[servicio], key=lambda x: (x["archivo"], x["linea_inicio"])):
            filas.append(
                "<tr>"
                f"<td><code>{escape(h['archivo'])}:{h['linea_inicio']}-{h['linea_fin']}</code></td>"
                f"<td>{escape(h.get('descripcion') or '—')}</td>"
                f"<td>{_lista(h['categorias_owasp_2025'])}</td>"
                f"<td>{_lista(h['categorias_api_2023'])}</td>"
                f"<td>{_lista(h['cwe'])}</td>"
                f"<td class=\"sev-{escape(h['severidad'])}\" title=\"{escape(h.get('justificacion_severidad', ''))}\">"
                f"{escape(h['severidad'])}</td>"
                f"<td>{escape(str(h['confianza_modelo']))}</td>"
                f"<td>{escape(h['estado_verificacion'])}</td>"
                f"<td>{escape(h['recomendacion'])}</td>"
                "</tr>"
            )
        filas.append("</tbody></table></section>")
    contenido = "\n".join(filas) or '<p>No se detectaron hallazgos con el umbral configurado.</p>'
    servicios = reporte.get("microservicios")
    resumen_servicios = f" · Microservicios: {len(servicios)}" if servicios is not None else ""
    sin_modelo = reporte.get("archivos_sin_modelo", 0)
    nota_sin_modelo = (f"<p>{sin_modelo} archivo(s) de dependencias u OpenAPI se descubrieron pero no se clasificaron: "
                       "el modelo no se entrenó con ese tipo de archivos.</p>") if sin_modelo else ""
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Reporte vulnminer</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #17202a; }}
header {{ border-bottom: 2px solid #34495e; margin-bottom: 1.5rem; }}
table {{ border-collapse: collapse; width: 100%; margin-bottom: 2rem; font-size: .9rem; }}
th, td {{ border: 1px solid #d5d8dc; padding: .55rem; text-align: left; vertical-align: top; }}
th {{ background: #ecf0f1; }} code {{ white-space: nowrap; }}
.sev-alta {{ color: #922b21; font-weight: 700; }}
.sev-media {{ color: #9a7d0a; font-weight: 700; }}
.sev-baja {{ color: #1e8449; font-weight: 700; }}
</style></head><body>
<header><h1>Reporte vulnminer</h1>
<p>Modelo: {escape(str(reporte.get('modelo', 'desconocido')))} · Raíz: {escape(str(reporte.get('raiz', '')))}</p>
<p>Archivos: {reporte.get('archivos_analizados', 0)} · Fragmentos: {reporte.get('fragmentos_analizados', 0)} · Hallazgos: {len(reporte.get('hallazgos', []))}{resumen_servicios}</p>
{nota_sin_modelo}</header>{contenido}</body></html>"""


def _ordenar(hallazgos: list[dict]) -> list[dict]:
    """Más severos primero y, dentro de cada severidad, los de mayor confianza del modelo."""
    return sorted(hallazgos, key=lambda h: (_ORDEN_SEVERIDAD.get(h.get("severidad"), 3),
                                            -float(h.get("confianza_modelo", 0)), h["archivo"], h["linea_inicio"]))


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
    if reporte.get("archivos_sin_modelo"):
        lineas.append(f"Archivos sin cobertura del modelo (dependencias, OpenAPI): {reporte['archivos_sin_modelo']}")
    lineas.append(f"Hallazgos potenciales: {len(hallazgos)}")
    if not hallazgos:
        lineas += ["", "No se detectaron hallazgos con el umbral configurado."]
    mostrados = hallazgos if max_hallazgos <= 0 else hallazgos[:max_hallazgos]
    for numero, h in enumerate(mostrados, start=1):
        ubicacion = (str(h["linea_inicio"]) if h["linea_fin"] <= h["linea_inicio"]
                     else f"{h['linea_inicio']}-{h['linea_fin']}")
        lineas += ["", _LINEA, f"HALLAZGO {numero:03d}", _LINEA, "",
                   f"Servicio: {h['microservicio']}", f"Archivo: {h['archivo']}", f"Linea: {ubicacion}", "",
                   f"OWASP Top 10: {', '.join(h['categorias_owasp_2025']) or '-'}",
                   f"OWASP API: {', '.join(h['categorias_api_2023']) or '-'}", "",
                   "Problema potencial:", h.get("descripcion") or "-", "",
                   f"Confianza del modelo: {float(h['confianza_modelo']):.2f}",
                   f"Severidad estimada: {str(h['severidad']).capitalize()}",
                   f"Estado: {h['estado_verificacion']}"]
    if len(mostrados) < len(hallazgos):
        lineas += ["", f"... y {len(hallazgos) - len(mostrados)} hallazgo(s) más en el reporte "
                       "(ordenados por severidad y confianza)."]
    lineas += ["", _LINEA, "REPORTES GENERADOS", _LINEA] + ([str(g) for g in generados] or ["(ninguno)"]) + [_BORDE]
    return "\n".join(lineas)
