"""CLI de vulnminer."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from .cambios import leer_lista, seleccionar
from .catalogo import cargar_catalogo, seleccionar_estandares
from .descubrimiento import LENGUAJES_SIN_MODELO, RAIZ_SERVICIO, descubrir, listar_microservicios
from .fragmentos import fragmentar, lineas_sin_comentarios
from .hallazgos import completar, estado
from .politica import POLITICA_POR_DEFECTO, cargar_politica, es_bloqueante
from .predictor import Predictor
from .reglas import indicadores
from .reportes import renderizar_html, resumen_consola, resumen_por_categoria

MODELO_POR_DEFECTO = Path(__file__).resolve().parents[2] / "models" / "vulnminer_baseline.joblib"

# Códigos de salida (contrato C1): el pipeline distingue «hay bloqueantes» de «la herramienta falló».
CODIGO_EXITOSO = 0       # sin hallazgos bloqueantes
CODIGO_BLOQUEANTES = 1   # al menos un hallazgo bloqueante según la política
CODIGO_ERROR = 2         # cualquier error de ejecución (ruta, modelo, argumentos, escritura...)

_SHA = re.compile(r"[0-9a-fA-F]{7,64}")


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
    scan.add_argument("--changed-files", type=Path, default=None, metavar="ARCHIVO",
                      help="modo PR: analiza solo los archivos de esta lista (salida de `git diff --name-only "
                           "<base>...HEAD`, una ruta por línea, relativas al directorio actual o a la ruta "
                           "escaneada). Los microservicios se descubren en todo el proyecto")
    scan.add_argument("--policy", type=Path, default=None, metavar="ARCHIVO",
                      help="política de bloqueo (JSON: severidad_minima, estados_que_bloquean y confianza_minima), "
                           "p. ej. vulnminer-politica.json. Sin ella rige la política por defecto, con los mismos "
                           "valores. Un archivo ausente o inválido es un error (código 2), nunca se ignora")
    scan.add_argument("--commit", default=None,
                      help="SHA del commit analizado, que se escribe en el reporte. Sin él se usa el HEAD del "
                           "repositorio de la ruta; en CI hay que indicarlo (el HEAD de un pull_request es el commit "
                           "de fusión sintético de GitHub, no el de la rama que se revisa)")
    return p


class SinMicroservicios(Exception):
    """La ruta no tiene microservicios: no se analiza nada."""


def commit_analizado(indicado: str | None, raiz: Path) -> str | None:
    """SHA del commit analizado: el de `--commit` o, si no se indicó, el HEAD del repositorio de `raiz`.

    Fuera de un repositorio o sin git devuelve None: no se inventa un commit.
    """
    if indicado is not None:
        if not _SHA.fullmatch(indicado.strip()):
            raise ValueError("--commit debe ser un SHA hexadecimal de 7 a 64 caracteres")
        return indicado.strip().lower()
    try:
        salida = subprocess.run(["git", "-C", str(raiz), "rev-parse", "HEAD"], capture_output=True, text=True,
                                timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    sha = salida.stdout.strip()
    return sha.lower() if salida.returncode == 0 and _SHA.fullmatch(sha) else None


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
    if not raiz.exists():
        # Sin esta comprobación `descubrir` toma la carpeta padre de una ruta inexistente y analiza otra cosa:
        # un error de ruta saldría con 0 o con 1 (bloqueantes que no son de este proyecto) en lugar de con 2.
        raise FileNotFoundError(f"la ruta a escanear no existe: {args.ruta}")
    catalogo = cargar_catalogo()
    categorias = seleccionar_estandares(catalogo, {x.strip().lower() for x in args.standards.split(",") if x.strip()})
    if not 0 <= args.threshold <= 1:
        raise ValueError("--threshold debe estar entre 0 y 1")
    commit = commit_analizado(getattr(args, "commit", None), raiz)
    archivo_politica = getattr(args, "policy", None)
    politica = cargar_politica(archivo_politica) if archivo_politica is not None else POLITICA_POR_DEFECTO
    archivos = descubrir(raiz)
    servicios = listar_microservicios(archivos)
    if not servicios:
        raise SinMicroservicios(raiz)
    listados = None   # modo PR: solo se analiza lo que cambió, pero `servicios` ya sale de todo el proyecto
    if getattr(args, "changed_files", None) is not None:
        listados = leer_lista(args.changed_files)
        archivos = seleccionar(archivos, listados, raiz)
    predictor = Predictor(args.model, args.threshold)
    permitidas = {item["id"] for item in categorias}
    metodo = "lime" if getattr(args, "explain", "shap") == "lime" else "shap-lineal"
    explicar = getattr(predictor, "explicar_lime" if metodo == "lime" else "explicar_tokens", None)
    hallazgos = []
    fragmentos_analizados = 0
    de_servicios = [a for a in archivos if a["microservicio"]]
    # Dependencias y OpenAPI se cuentan pero no se clasifican: el modelo no vio ese tipo de archivos al entrenar.
    clasificables = [a for a in de_servicios if a["lenguaje"] not in LENGUAJES_SIN_MODELO]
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
    for h in hallazgos:
        h["bloqueante"] = es_bloqueante(h, politica)   # el reporte dice cuáles bloquean y por qué política
    bloqueantes = sum(h["bloqueante"] for h in hallazgos)
    reporte = {"herramienta": "vulnminer", "version": "0.1.0", "commit": commit,
               "resultado_general": "vulnerabilidades" if bloqueantes else "exitoso", "bloqueantes": bloqueantes,
               "politica": {"archivo": None if archivo_politica is None else str(archivo_politica), **politica},
               "modelo": predictor.version,
               "raiz": str(raiz), "proyecto": raiz.name,
               "estandares": args.standards, "categorias_disponibles": categorias,
               "microservicios": servicios,
               "archivos_analizados": len(clasificables), "archivos_sin_modelo": len(de_servicios) - len(clasificables),
               "archivos_fuera_de_microservicios": len(archivos) - len(de_servicios),
               "fragmentos_analizados": fragmentos_analizados,
               "hallazgos": hallazgos}
    reporte["resumen_por_categoria"] = resumen_por_categoria(reporte)
    reporte["modo"] = "completo" if listados is None else "cambios"
    if listados is not None:
        reporte["archivos_modificados"] = len(listados)
        reporte["archivos_modificados_ignorados"] = len(listados) - len(archivos)
        reporte["microservicios_modificados"] = sorted({a["microservicio"] for a in de_servicios} - {RAIZ_SERVICIO})
    return reporte


def _formatos(args: argparse.Namespace) -> set[str]:
    return {f.strip().lower() for f in args.formatos.split(",")}


def _escribir_reportes(reporte: dict, args: argparse.Namespace) -> list[str]:
    salida = Path(args.output)
    salida.mkdir(parents=True, exist_ok=True)
    formatos = _formatos(args)
    generados = []
    if "json" in formatos:
        destino = salida / "reporte.json"
        destino.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")
        generados.append(destino.as_posix())
    if "html" in formatos:
        destino = salida / "reporte.html"
        destino.write_text(renderizar_html(reporte), encoding="utf-8")
        generados.append(destino.as_posix())
    return generados


def _reporte_de_error(args: argparse.Namespace, mensaje: str) -> dict:
    """Reporte mínimo del contrato C1 para un fallo de ejecución: lo leen el notificador y el control final."""
    try:
        commit = commit_analizado(getattr(args, "commit", None), Path(args.ruta).resolve())
    except Exception:  # un --commit inválido ya es el error que se informa
        commit = None
    return {"herramienta": "vulnminer", "version": "0.1.0", "commit": commit, "resultado_general": "error",
            "bloqueantes": 0, "error": mensaje, "hallazgos": []}


def _fallar(args: argparse.Namespace, mensaje: str) -> int:
    """Informa el error por stderr y deja un reporte con `resultado_general: error` (sin reporte viejo que engañe)."""
    print(f"vulnminer: {mensaje}", file=sys.stderr)
    try:
        if "json" in _formatos(args):
            salida = Path(args.output)
            salida.mkdir(parents=True, exist_ok=True)
            (salida / "reporte.json").write_text(
                json.dumps(_reporte_de_error(args, mensaje.splitlines()[0]), ensure_ascii=False, indent=2),
                encoding="utf-8")
    except Exception:  # no se enmascara el error original: ya se informó y el código de salida es 2
        pass
    return CODIGO_ERROR


def main() -> int:
    """0 sin bloqueantes, 1 con bloqueantes, 2 ante cualquier error de ejecución (nunca el 1 de un traceback)."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")   # una consola con otra codificación no debe romper el resumen
    args = parser().parse_args()   # un argumento inválido sale con 2 (argparse)
    if args.comando == "scan":
        try:
            reporte = escanear(args)
            generados = _escribir_reportes(reporte, args)
            print(resumen_consola(reporte, generados, args.max_console))
        except SinMicroservicios as error:
            return _fallar(args, f"no se encontraron microservicios en {error.args[0]}.\n"
                           "Un microservicio es una subcarpeta con Dockerfile, package.json, requirements.txt, "
                           "pyproject.toml..., una carpeta que un docker-compose construye (build/context) o una "
                           "carpeta dentro de services/ o apps/.\n"
                           "Ejecuta vulnminer desde la raíz del proyecto de microservicios.")
        except Exception as error:
            return _fallar(args, f"error de ejecución ({type(error).__name__}): {error}")
        return CODIGO_BLOQUEANTES if reporte["bloqueantes"] else CODIGO_EXITOSO
    return CODIGO_EXITOSO


if __name__ == "__main__":
    raise SystemExit(main())
