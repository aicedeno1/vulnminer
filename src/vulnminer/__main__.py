"""CLI de vulnminer."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .catalogo import cargar_catalogo, seleccionar_estandares
from .descubrimiento import descubrir, microservicio_de
from .fragmentos import fragmentar, quitar_comentarios
from .hallazgos import completar
from .predictor import Predictor
from .reportes import renderizar_html

MODELO_POR_DEFECTO = Path(__file__).resolve().parents[2] / "models" / "vulnminer_baseline.joblib"


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vulnminer", description="Clasifica fragmentos de microservicios según OWASP.")
    sub = p.add_subparsers(dest="comando", required=True)
    scan = sub.add_parser("scan", help="descubre archivos y genera un reporte inicial")
    scan.add_argument("ruta", nargs="?", default=".")
    scan.add_argument("--standards", default="owasp2025,api2023")
    scan.add_argument("--format", dest="formatos", default="json")
    scan.add_argument("--output", default="./reportes")
    scan.add_argument("--model", type=Path, default=MODELO_POR_DEFECTO)
    scan.add_argument("--threshold", type=float, default=0.5,
                      help="probabilidad mínima para aceptar una etiqueta (0-1)")
    return p


def escanear(args: argparse.Namespace) -> dict:
    raiz = Path(args.ruta).resolve()
    catalogo = cargar_catalogo()
    categorias = seleccionar_estandares(catalogo, {x.strip().lower() for x in args.standards.split(",") if x.strip()})
    if not 0 <= args.threshold <= 1:
        raise ValueError("--threshold debe estar entre 0 y 1")
    predictor = Predictor(args.model, args.threshold)
    permitidas = {item["id"] for item in categorias}
    hallazgos = []
    fragmentos_analizados = 0
    archivos = descubrir(raiz)
    for item in archivos:
        texto = item["ruta"].read_text(encoding="utf-8", errors="replace")
        for fr in fragmentar(texto, item["lenguaje"]):
            codigo = quitar_comentarios(fr.texto, item["lenguaje"])
            if not codigo:
                continue
            fragmentos_analizados += 1
            etiquetas, confianza = predictor.predecir(codigo)
            etiquetas = [etiqueta for etiqueta in etiquetas if etiqueta in permitidas]
            if not etiquetas:
                continue
            owasp = sorted(x for x in etiquetas if x.startswith("A") and not x.startswith("API"))
            api = sorted(x for x in etiquetas if x.startswith("API"))
            hallazgo = {
                "id": f"{item['relativa']}:{fr.inicio}-{fr.fin}",
                "microservicio": microservicio_de(item["relativa"]),
                "archivo": item["relativa"],
                "linea_inicio": fr.inicio,
                "linea_fin": fr.fin,
                "lenguaje": item["lenguaje"],
                "categorias_owasp_2025": owasp,
                "categorias_api_2023": api,
                "cwe": [],
                "severidad": "pendiente",
                "confianza_modelo": round(confianza, 4),
                "evidencia": codigo[:500],
                "estado_verificacion": "pendiente de revisión",
            }
            completar(hallazgo, etiquetas, catalogo)
            hallazgos.append(hallazgo)
    return {"herramienta": "vulnminer", "version": "0.1.0", "modelo": predictor.version,
            "raiz": str(raiz),
            "estandares": args.standards, "categorias_disponibles": categorias,
            "archivos_analizados": len(archivos), "fragmentos_analizados": fragmentos_analizados,
            "hallazgos": hallazgos}


def main() -> int:
    args = parser().parse_args()
    if args.comando == "scan":
        reporte = escanear(args)
        salida = Path(args.output)
        salida.mkdir(parents=True, exist_ok=True)
        if "json" in {f.strip().lower() for f in args.formatos.split(",")}:
            destino = salida / "reporte.json"
            destino.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Reporte JSON: {destino}")
        if "html" in {f.strip().lower() for f in args.formatos.split(",")}:
            destino = salida / "reporte.html"
            destino.write_text(renderizar_html(reporte), encoding="utf-8")
            print(f"Reporte HTML: {destino}")
        print(f"Archivos analizados: {reporte['archivos_analizados']} | "
              f"Fragmentos: {reporte['fragmentos_analizados']} | Hallazgos: {len(reporte['hallazgos'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
