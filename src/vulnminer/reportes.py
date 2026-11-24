"""Renderizadores de reportes de vulnminer."""
from __future__ import annotations

from collections import defaultdict
from html import escape


def _lista(valores: list[str]) -> str:
    return escape(", ".join(valores) if valores else "—")


def renderizar_html(reporte: dict) -> str:
    por_servicio = defaultdict(list)
    for hallazgo in reporte.get("hallazgos", []):
        por_servicio[hallazgo["microservicio"]].append(hallazgo)
    filas = []
    for servicio in sorted(por_servicio):
        filas.append(f'<section><h2>Microservicio: {escape(servicio)}</h2>')
        filas.append('<table><thead><tr><th>Archivo y líneas</th><th>Categorías OWASP</th>'
                     '<th>Categorías API</th><th>CWE</th><th>Severidad</th><th>Confianza</th>'
                     '<th>Estado</th><th>Recomendación</th></tr></thead><tbody>')
        for h in sorted(por_servicio[servicio], key=lambda x: (x["archivo"], x["linea_inicio"])):
            filas.append(
                "<tr>"
                f"<td><code>{escape(h['archivo'])}:{h['linea_inicio']}-{h['linea_fin']}</code></td>"
                f"<td>{_lista(h['categorias_owasp_2025'])}</td>"
                f"<td>{_lista(h['categorias_api_2023'])}</td>"
                f"<td>{_lista(h['cwe'])}</td>"
                f"<td class=\"sev-{escape(h['severidad'])}\">{escape(h['severidad'])}</td>"
                f"<td>{escape(str(h['confianza_modelo']))}</td>"
                f"<td>{escape(h['estado_verificacion'])}</td>"
                f"<td>{escape(h['recomendacion'])}</td>"
                "</tr>"
            )
        filas.append("</tbody></table></section>")
    contenido = "\n".join(filas) or '<p>No se detectaron hallazgos con el umbral configurado.</p>'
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
<p>Archivos: {reporte.get('archivos_analizados', 0)} · Fragmentos: {reporte.get('fragmentos_analizados', 0)} · Hallazgos: {len(reporte.get('hallazgos', []))}</p>
</header>{contenido}</body></html>"""
