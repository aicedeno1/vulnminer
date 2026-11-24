"""Reglas transparentes para completar los metadatos de un hallazgo."""
from __future__ import annotations

SEVERIDAD = {
    "A01:2025": "alta", "A02:2025": "media", "A04:2025": "alta", "A05:2025": "alta",
    "A07:2025": "alta", "API2:2023": "alta", "API3:2023": "alta", "API7:2023": "media",
    "API8:2023": "media",
}

RECOMENDACION = {
    "A01:2025": "Aplicar autorización en el servidor para cada recurso y verificar la pertenencia del usuario.",
    "A02:2025": "Usar configuraciones seguras por defecto, eliminar secretos expuestos y restringir servicios innecesarios.",
    "A04:2025": "Usar algoritmos criptográficos modernos, gestión segura de claves y proteger los datos en tránsito y reposo.",
    "A05:2025": "Validar entradas con listas permitidas y usar consultas parametrizadas o APIs seguras contra inyección.",
    "A07:2025": "Reforzar autenticación, gestión de sesiones, MFA y políticas de credenciales.",
    "API2:2023": "Validar tokens, expiración, audiencia e issuer; revocar credenciales comprometidas.",
    "API3:2023": "Aplicar autorización a nivel de objeto y comprobar que el objeto pertenece al usuario autenticado.",
    "API7:2023": "Aplicar límites de consumo, paginación, cuotas y protección contra abuso.",
    "API8:2023": "Validar flujos de negocio en el servidor y exigir estados y transiciones autorizadas.",
}


def completar(hallazgo: dict, etiquetas: list[str], catalogo: dict[str, dict]) -> dict:
    """Completa un hallazgo usando reglas explicables, no la confianza del modelo."""
    datos = [catalogo[e] for e in etiquetas if e in catalogo]
    niveles = {"baja": 1, "media": 2, "alta": 3}
    severidad = max((SEVERIDAD.get(e, "media") for e in etiquetas), key=niveles.get, default="pendiente")
    cwes = []
    for dato in datos:
        cwes.extend(dato["cwe"][:3])
    recomendaciones = [RECOMENDACION[e] for e in etiquetas if e in RECOMENDACION]
    nombres = ", ".join(e for e in etiquetas)
    hallazgo.update({
        "cwe": sorted(set(cwes)),
        "severidad": severidad,
        "justificacion_severidad": (
            f"Se estima como {severidad} por la categoría OWASP predicha ({nombres}). "
            "Es una priorización inicial y no sustituye un análisis CVSS o revisión humana."
        ),
        "recomendacion": " ".join(dict.fromkeys(recomendaciones)),
        "estado_verificacion": "potencial (pendiente de revisión)",
    })
    return hallazgo
