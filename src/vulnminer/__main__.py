"""CLI base de vulnminer (S1-S4)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .catalogo import cargar_catalogo, seleccionar_estandares
from .descubrimiento import descubrir, microservicio_de
from .fragmentos import fragmentar, quitar_comentarios


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vulnminer", description="Clasifica fragmentos de microservicios según OWASP.")
    sub = p.add_subparsers(dest="comando", required=True)
    scan = sub.add_parser("scan", help="descubre archivos y genera un reporte inicial")
    scan.add_argument("ruta", nargs="?", default=".")
    scan.add_argument("--standards", default="owasp2025,api2023")
    scan.add_argument("--format", dest="formatos", default="json")
    scan.add_argument("--output", default="./reportes")
    return p


def escanear(args: argparse.Namespace) -> dict:
    raiz = Path(args.ruta).resolve()
    catalogo = cargar_catalogo()
    categorias = seleccionar_estandares(catalogo, {x.strip().lower() for x in args.standards.split(",") if x.strip()})
    hallazgos = []
    archivos = descubrir(raiz)
    for item in archivos:
        texto = item["ruta"].read_text(encoding="utf-8", errors="replace")
        for fr in fragmentar(texto, item["lenguaje"]):
            codigo = quitar_comentarios(fr.texto, item["lenguaje"])
            if not codigo:
                continue
            # S4: evidencia de prueba explícita, sin afirmar una predicción inexistente.
            hallazgos.append({
                "id": f"{item['relativa']}:{fr.inicio}-{fr.fin}",
                "microservicio": microservicio_de(item["relativa"]),
                "archivo": item["relativa"],
                "linea_inicio": fr.inicio,
                "linea_fin": fr.fin,
                "lenguaje": item["lenguaje"],
                "categorias_owasp_2025": [],
                "categorias_api_2023": [],
                "cwe": [],
                "severidad": "pendiente",
                "confianza_modelo": None,
                "evidencia": codigo[:500],
                "estado_verificacion": "pendiente de revisión",
            })
    return {"herramienta": "vulnminer", "version": "0.1.0", "raiz": str(raiz),
            "estandares": args.standards, "categorias_disponibles": categorias,
            "archivos_analizados": len(archivos), "hallazgos": hallazgos}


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
        print(f"Archivos analizados: {reporte['archivos_analizados']} | Hallazgos: {len(reporte['hallazgos'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
