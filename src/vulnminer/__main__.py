"""CLI de vulnminer."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .catalogo import cargar_catalogo, seleccionar_estandares
from .descubrimiento import LENGUAJES_SIN_MODELO, descubrir, listar_microservicios
from .fragmentos import fragmentar, lineas_sin_comentarios
from .hallazgos import completar, estado
from .predictor import Predictor
from .reglas import indicadores
from .reportes import renderizar_html, resumen_consola, resumen_por_categoria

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
    scan.add_argument("--explain", choices=("shap", "lime"), default="shap",
                      help="explicación por tokens de cada hallazgo: shap (SHAP lineal, rápido) o lime (lento)")
    scan.add_argument("--no-exclude", action="store_true",
                      help="analiza también los archivos que se excluyen por defecto (minificados, librerías de "
                           "terceros, JavaScript de static/public/assets, pruebas, migraciones y código generado)")
    scan.add_argument("--analyze-all", action="store_true",
                      help="analiza también el código que no pertenece a ningún microservicio (monolitos, aplicaciones "
                           "sin marcador de servicio); sus hallazgos salen con el servicio «(sin servicio)»")
    return p


class SinMicroservicios(Exception):
    """La ruta no tiene microservicios: no se analiza nada."""


def ubicar(predictor, numeradas: list[tuple[int, str]], etiquetas: list[str], inicio: int) -> tuple[int, list[int]]:
    """Línea del archivo que más pesó en la predicción y las que pesaron al menos la mitad que ella (máx. 3).

    `numeradas` son las líneas con código del fragmento, con su número en el archivo. Si el predictor no sabe
    explicar (p. ej. un predictor de prueba), se toma la primera línea con código.
    """
    if not numeradas:
        return inicio, [inicio]
    if not hasattr(predictor, "explicar_lineas"):
        return numeradas[0][0], [numeradas[0][0]]
    pesos = predictor.explicar_lineas([texto for _, texto in numeradas], etiquetas)
    orden = sorted(range(len(numeradas)), key=lambda k: (-pesos[k], k))
    maximo = pesos[orden[0]]
    relevantes = [numeradas[k][0] for k in orden if maximo > 0 and pesos[k] >= 0.5 * maximo][:3]
    return numeradas[orden[0]][0], relevantes or [numeradas[orden[0]][0]]


def escanear(args: argparse.Namespace) -> dict:
    raiz = Path(args.ruta).resolve()
    catalogo = cargar_catalogo()
    categorias = seleccionar_estandares(catalogo, {x.strip().lower() for x in args.standards.split(",") if x.strip()})
    if not 0 <= args.threshold <= 1:
        raise ValueError("--threshold debe estar entre 0 y 1")
    archivos = descubrir(raiz, incluir_todo=getattr(args, "analyze_all", False))
    servicios = listar_microservicios(archivos)
    if not servicios:
        raise SinMicroservicios(raiz)
    predictor = Predictor(args.model, args.threshold)
    permitidas = {item["id"] for item in categorias}
    metodo = "lime" if getattr(args, "explain", "shap") == "lime" else "shap-lineal"
    explicar = getattr(predictor, "explicar_lime" if metodo == "lime" else "explicar_tokens", None)
    hallazgos = []
    fragmentos_analizados = 0
    lineas_analizadas = 0  # líneas con código de los fragmentos que llegaron al modelo (para medir hallazgos por 1000 líneas)
    de_servicios = [a for a in archivos if a["microservicio"]]
    # Dependencias y OpenAPI se cuentan pero no se clasifican: el modelo no vio ese tipo de archivos al entrenar.
    candidatos = [a for a in de_servicios if a["lenguaje"] not in LENGUAJES_SIN_MODELO]
    # Minificados, librerías de terceros, pruebas, migraciones y código generado dan ruido: se cuentan, no se analizan.
    excluidos = [] if getattr(args, "no_exclude", False) else [a for a in candidatos if a.get("excluido")]
    ids_excluidos = {id(a) for a in excluidos}
    clasificables = [a for a in candidatos if id(a) not in ids_excluidos]
    excluidos_por_motivo: dict[str, int] = {}
    for a in excluidos:
        excluidos_por_motivo[a["excluido"]] = excluidos_por_motivo.get(a["excluido"], 0) + 1
    for item in clasificables:
        texto = item["ruta"].read_text(encoding="utf-8", errors="replace")
        for fr in fragmentar(texto, item["lenguaje"]):
            originales = fr.texto.split("\n")
            limpias = lineas_sin_comentarios(fr.texto, item["lenguaje"])
            numeradas = [(fr.inicio + k, linea) for k, linea in enumerate(limpias) if linea.strip()]
            if len(limpias) != len(originales) and numeradas:  # no debería pasar: sin correspondencia de líneas,
                numeradas = [(fr.inicio, "\n".join(linea for _, linea in numeradas))]  # todo a la 1.ª línea
            if not numeradas:
                continue
            codigo = "\n".join(linea for _, linea in numeradas)  # igual que quitar_comentarios(fr.texto)
            fragmentos_analizados += 1
            lineas_analizadas += len(numeradas)
            etiquetas, confianza = predictor.predecir(codigo)
            etiquetas = [etiqueta for etiqueta in etiquetas if etiqueta in permitidas]
            if not etiquetas:
                continue
            linea, relevantes = ubicar(predictor, numeradas, etiquetas, fr.inicio)
            owasp = sorted(x for x in etiquetas if x.startswith("A") and not x.startswith("API"))
            api = sorted(x for x in etiquetas if x.startswith("API"))
            hallazgo = {
                "id": f"{item['relativa']}:{fr.inicio}-{fr.fin}",
                "microservicio": item["microservicio"],
                "archivo": item["relativa"],
                "linea": linea,
                "linea_codigo": originales[linea - fr.inicio].strip(),
                "lineas_relevantes": relevantes,
                "linea_inicio": fr.inicio,
                "linea_fin": fr.fin,
                "lenguaje": item["lenguaje"],
                "categorias_owasp_2025": owasp,
                "categorias_api_2023": api,
                "cwe": [],
                "severidad": "pendiente",
                "confianza_modelo": round(confianza, 4),
                "evidencia": "\n".join(f"{n}: {originales[n - fr.inicio].strip()}" for n in relevantes),
                "fragmento": fr.texto,
                "estado_verificacion": "pendiente de revisión",
            }
            completar(hallazgo, etiquetas, catalogo)
            # Análisis estático complementario (RF04): evidencia y validación, nunca asigna categorías.
            estaticos = indicadores(numeradas, item["lenguaje"])
            for indicador in estaticos:
                indicador["coincide_con_modelo"] = bool(set(indicador["categorias"]) & set(etiquetas))
            hallazgo["indicadores_estaticos"] = estaticos
            if hasattr(predictor, "margen"):  # los dobles de prueba sin modelo real se quedan en «potencial»
                hallazgo["estado_verificacion"] = estado(predictor.probabilidad_vulnerable(codigo),
                                                         predictor.margen(codigo, etiquetas),
                                                         any(i["coincide_con_modelo"] for i in estaticos))
            # CWE: el de las reglas que coinciden con el modelo y el de los fragmentos de entrenamiento más parecidos;
            # si no hay ninguno, quedan los de la categoría.
            cwe = [i["cwe"] for i in estaticos if i["coincide_con_modelo"]]
            cwe += predictor.cwe_similares(codigo, etiquetas) if hasattr(predictor, "cwe_similares") else []
            if cwe:
                hallazgo["cwe"] = list(dict.fromkeys(cwe))[:3]
            # Campo opcional (fuera de los 13 del enunciado): tokens que más pesaron para el modelo.
            tokens = explicar(codigo, etiquetas) if explicar else []
            if tokens:
                hallazgo["explicacion_tokens"] = {"metodo": metodo, "tokens": tokens}
            hallazgos.append(hallazgo)
    reporte = {"herramienta": "vulnminer", "version": "0.1.0", "modelo": predictor.version,
               "raiz": str(raiz), "proyecto": raiz.name,
               "estandares": args.standards, "categorias_disponibles": categorias,
               "microservicios": servicios,
               "archivos_analizados": len(clasificables),
               "archivos_sin_modelo": len(de_servicios) - len(candidatos),
               "archivos_excluidos": len(excluidos), "excluidos_por_motivo": excluidos_por_motivo,
               "archivos_fuera_de_microservicios": len(archivos) - len(de_servicios),
               "fragmentos_analizados": fragmentos_analizados, "lineas_analizadas": lineas_analizadas,
               "hallazgos": hallazgos}
    reporte["resumen_por_categoria"] = resumen_por_categoria(reporte)
    return reporte


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")   # una consola con otra codificación no debe romper el resumen
    args = parser().parse_args()
    if args.comando == "scan":
        try:
            reporte = escanear(args)
        except SinMicroservicios as error:
            print(f"vulnminer: no se encontraron microservicios en {error.args[0]}.\n"
                  "Un microservicio es una subcarpeta con Dockerfile, package.json, requirements.txt, "
                  "pyproject.toml..., una carpeta que un docker-compose construye (build/context) o una carpeta "
                  "dentro de services/ o apps/.\nEjecuta vulnminer desde la raíz del proyecto de microservicios.",
                  file=sys.stderr)
            return 2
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
