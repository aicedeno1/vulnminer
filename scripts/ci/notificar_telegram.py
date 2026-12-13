"""F5 / contrato C4: resumen de metadatos a Telegram, sin código ni secretos."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

MAX_JSON = 8 * 1024 * 1024
MAX_MESSAGE = 3900  # margen bajo los 4096 caracteres de sendMessage


class NotificationError(Exception):
    """Mensaje seguro: nunca contiene la URL que incorpora el token del bot."""


def read_json(path):
    with Path(path).open("rb") as source:
        raw = source.read(MAX_JSON + 1)
    if len(raw) > MAX_JSON:
        raise ValueError("JSON demasiado grande")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("Se esperaba un objeto JSON")
    return value


def validate_report(report):
    if not isinstance(report, dict):
        raise ValueError("Reporte inválido")
    if report.get("resultado_general") not in {"exitoso", "vulnerabilidades", "error"}:
        raise ValueError("Falta resultado_general del contrato C1")
    if type(report.get("bloqueantes")) is not int or report["bloqueantes"] < 0:
        raise ValueError("Falta número de bloqueantes del contrato C1")
    if not isinstance(report.get("commit"), str) or not re.fullmatch(r"[0-9a-fA-F]{7,64}", report["commit"]):
        raise ValueError("Falta commit válido del contrato C1")
    findings = report.get("hallazgos")
    if not isinstance(findings, list) or report["bloqueantes"] > len(findings):
        raise ValueError("Lista de hallazgos inválida")
    if (report["resultado_general"] == "exitoso" and report["bloqueantes"] != 0
            or report["resultado_general"] == "vulnerabilidades" and report["bloqueantes"] == 0):
        raise ValueError("Estado y bloqueantes contradictorios")
    for finding in findings:
        if not isinstance(finding, dict):
            raise ValueError("Hallazgo inválido")
        for field in ("archivo", "microservicio", "severidad"):
            if not isinstance(finding.get(field), str):
                raise ValueError("Metadatos incompletos")
        if type(finding.get("linea")) is not int or finding["linea"] < 1:
            raise ValueError("Línea inválida")
        for field, pattern in (("categorias_owasp_2025", r"A\d{2}:2025"), ("categorias_api_2023", r"API\d{1,2}:2023")):
            values = finding.get(field)
            if not isinstance(values, list) or any(not isinstance(v, str) or not re.fullmatch(pattern, v) for v in values):
                raise ValueError("Categorías inválidas")
        if finding["severidad"] not in {"alta", "media", "baja", "pendiente"}:
            raise ValueError("Severidad inválida")
    return report


def short(value, limit=120):
    text = " ".join(str(value if value is not None else "n/d").split())
    # Elimina controles de terminal y de dirección de texto del contexto no confiable del PR.
    text = "".join(c for c in text if c.isprintable())
    raw = text.encode("utf-16-le")
    return text if len(raw) <= limit * 2 else raw[:(limit - 1) * 2].decode("utf-16-le", errors="ignore") + "…"


def build_message(report, env, event=None):
    event = event or {}
    pr = event.get("pull_request") or {}
    if not isinstance(pr, dict):
        raise ValueError("Evento inválido")
    head, base = pr.get("head") or {}, pr.get("base") or {}
    expected = head.get("sha") or env.get("GITHUB_SHA")
    if isinstance(report, dict) and report.get("resultado_general") == "error" and report.get("commit") is None:
        report = dict(report, commit=expected)
    validate_report(report)
    if expected and report["commit"].lower() != expected.lower():
        raise ValueError("El commit del reporte no corresponde al evento")
    findings = report["hallazgos"]
    affected = sorted({f["microservicio"] for f in findings})
    categories = Counter(c for f in findings for c in f["categorias_owasp_2025"] + f["categorias_api_2023"])
    severities = Counter(f["severidad"] for f in findings)
    server = env.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    repo = short(env.get("GITHUB_REPOSITORY"), 160)
    run = short(env.get("GITHUB_RUN_ID"), 30)
    title, decision = {
        "vulnerabilidades": ("🚨 ALERTA DE SEGURIDAD · MERGE BLOQUEADO", "Integración rechazada por seguridad"),
        "error": ("⚠ BLOQUEO PREVENTIVO", "Análisis incompleto · revisar GitHub Actions"),
        "exitoso": ("Vulnminer · análisis de seguridad superado", "Sin bloqueantes de seguridad"),
    }[report["resultado_general"]]
    lines = [title,
             f"Repositorio: {repo}", f"Desarrollador: {short(env.get('GITHUB_ACTOR'))}",
             f"Commit: {report['commit']}", f"Pull Request: #{short(pr.get('number', event.get('number')), 20)}",
             f"Integración: {short(head.get('ref') or env.get('GITHUB_HEAD_REF'))} -> {short(base.get('ref') or env.get('GITHUB_BASE_REF') or env.get('GITHUB_REF_NAME'))}"]
    if "microservicios_modificados" in report:
        modified = report["microservicios_modificados"]
        if not isinstance(modified, list) or not all(isinstance(s, str) and s.strip() for s in modified):
            raise ValueError("Microservicios inválidos")
        lines.append("Microservicios modificados: " + short(", ".join(sorted(set(modified))) or "ninguno", 300))
    if report["resultado_general"] == "error":
        lines.append("Resultados no disponibles")
        findings = []
    else:
        lines.extend([
            "Microservicios con hallazgos: " + short(", ".join(affected) or "ninguno", 300),
            f"Advertencias: {len(findings) - report['bloqueantes']}",
             f"Total de vulnerabilidades detectadas: {len(findings)}",
             f"Bloqueantes: {report['bloqueantes']}",
             "Categorías: " + short(", ".join(f"{c} ({n})" for c, n in sorted(categories.items())) or "ninguna", 350),
             "Severidades: " + short(", ".join(f"{s} ({n})" for s, n in sorted(severities.items())) or "ninguna", 120),
        ])
    def priority(f):
        return (f.get("bloqueante") is not True, {"alta": 0, "media": 1, "baja": 2}.get(f["severidad"], 3),
                f["archivo"], f["linea"])

    if findings:
        # Solo se muestran nombres del catálogo versionado, nunca texto libre del análisis.
        catalog = Path(__file__).resolve().parents[2] / "docs/owasp/tabla_cwe_owasp.csv"
        with catalog.open(encoding="utf-8") as source:
            names = {row["categoria"]: row["categoria_nombre_es"] for row in csv.DictReader(source)}
    for index, finding in enumerate(sorted(findings, key=priority)[:8], 1):
        codes = finding["categorias_owasp_2025"] + finding["categorias_api_2023"]
        name = names.get(codes[0], "Sin clasificar") if codes else "Sin clasificar"
        lines.append(f"Vulnerabilidad {index}: {name} ({short(', '.join(codes) or 'Sin categoría', 100)} / {finding['severidad']})")
        lines.append(f"  {short(finding['archivo'], 110)}:{finding['linea']}")
    if len(findings) > 8:
        lines.append(f"Y {len(findings) - 8} hallazgos más en el artefacto del workflow.")
    status = "Integración rechazada" if report["resultado_general"] == "vulnerabilidades" else decision
    link = short(f"{server}/{repo}/actions/runs/{run}", 400)
    footer = f"\nEstado: {status}\nEnlace: {link}"
    body = "\n".join(lines)
    for key in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        if env.get(key):
            body = body.replace(env[key], "[redactado]")
            footer = footer.replace(env[key], "[redactado]")
    # Reservar espacio para el estado y el enlace incluso en reportes largos.
    budget = MAX_MESSAGE - len(footer.encode("utf-16-le")) // 2
    encoded = body.encode("utf-16-le")
    if len(encoded) > budget * 2:
        body = encoded[:(budget - 1) * 2].decode("utf-16-le", errors="ignore") + "…"
    message = body + footer
    return message


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def send_message(message, token, chat_id, opener=None):
    if not re.fullmatch(r"\d+:[A-Za-z0-9_-]+", token or "") or not chat_id:
        raise NotificationError("Faltan credenciales válidas de Telegram")
    payload = json.dumps({"chat_id": chat_id, "text": message, "link_preview_options": {"is_disabled": True}}).encode()
    request = Request(f"https://api.telegram.org/bot{token}/sendMessage", data=payload,
                      headers={"Content-Type": "application/json"}, method="POST")
    try:
        with (opener or build_opener(NoRedirect())).open(request, timeout=10) as response:
            raw = response.read(65537)
            if len(raw) > 65536:
                raise NotificationError("Respuesta de Telegram demasiado grande")
            result = json.loads(raw)
            if response.status != 200 or not isinstance(result, dict) or result.get("ok") is not True:
                raise NotificationError("Telegram rechazó el mensaje")
    except HTTPError as error:
        error.close()
        raise NotificationError(f"Telegram devolvió HTTP {error.code}") from None
    except (URLError, TimeoutError, OSError, ValueError, HTTPException):
        raise NotificationError("No se pudo confirmar el envío a Telegram") from None


def main(argv=None, env=None):
    # Conserva la codificación de la consola, sustituyendo símbolos no representables.
    # El mensaje enviado por HTTPS conserva su Unicode original.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reporte", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true", help="muestra solo los metadatos; no envía ni necesita secretos")
    args = parser.parse_args(argv)
    env = os.environ if env is None else env
    try:
        event = read_json(env["GITHUB_EVENT_PATH"]) if env.get("GITHUB_EVENT_PATH") else {}
        try:
            report = read_json(args.reporte)
        except FileNotFoundError:
            print("Telegram: análisis sin resultado disponible", file=sys.stderr)
            report = {"resultado_general": "error", "bloqueantes": 0, "hallazgos": []}
        message = build_message(report, env, event)
        if args.dry_run:
            print(message)
            return 0
        send_message(message, env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID"))
    except NotificationError as error:
        print(f"Telegram: {error}. El resultado del análisis no cambia.", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        print("Telegram: reporte, evento o contexto inválido; no se envió. Se requiere el contrato C1.", file=sys.stderr)
        return 2
    print("Telegram: mensaje enviado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
