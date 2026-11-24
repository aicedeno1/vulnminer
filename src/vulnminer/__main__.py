"""CLI de vulnminer."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .catalogo import cargar_catalogo, seleccionar_estandares
from .descubrimiento import LENGUAJES_SIN_MODELO, descubrir, listar_microservicios
from .fragmentos import fragmentar, quitar_comentarios
from .hallazgos import completar
from .predictor import Predictor
from .reportes import renderizar_html, resumen_consola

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
    scan.add_argument("--max-console", type=int, default=20,
                      help="máximo de hallazgos que se detallan en consola (0 = todos); los reportes los incluyen todos")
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
    # Dependencias y OpenAPI se cuentan pero no se clasifican: el modelo no vio ese tipo de archivos al entrenar.
    clasificables = [a for a in archivos if a["lenguaje"] not in LENGUAJES_SIN_MODELO]
    for item in clasificables:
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
                "microservicio": item["microservicio"],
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
            "raiz": str(raiz), "proyecto": raiz.name,
            "estandares": args.standards, "categorias_disponibles": categorias,
            "microservicios": listar_microservicios(archivos),
            "archivos_analizados": len(clasificables), "archivos_sin_modelo": len(archivos) - len(clasificables),
            "fragmentos_analizados": fragmentos_analizados,
            "hallazgos": hallazgos}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")   # una consola con otra codificación no debe romper el resumen
    args = parser().parse_args()
    if args.comando == "scan":
        reporte = escanear(args)
        salida = Path(args.output)
        salida.mkdir(parents=True, exist_ok=True)
        formatos = {f.strip().lower() for f in args.formatos.split(",")}
        generados = []
        if "json" in formatos:
            destino = salida / "reporte.json"
            destino.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")
            generados.append(destino.as_posix())
        if "html" in formatos:
            destino = salida / "reporte.html"
            destino.write_text(renderizar_html(reporte), encoding="utf-8")
            generados.append(destino.as_posix())
        print(resumen_consola(reporte, generados, args.max_console))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
