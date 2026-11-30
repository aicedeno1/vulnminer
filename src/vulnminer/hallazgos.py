"""Reglas transparentes para completar los metadatos de un hallazgo."""
from __future__ import annotations

SEVERIDAD = {
    "A01:2025": "alta", "A02:2025": "media", "A04:2025": "alta", "A05:2025": "alta",
    "A07:2025": "alta", "API2:2023": "alta", "API4:2023": "media", "API7:2023": "media",
    "API8:2023": "media",
}

RECOMENDACION = {
    "A01:2025": "Aplicar autorización en el servidor para cada recurso y verificar la pertenencia del usuario.",
    "A02:2025": "Usar configuraciones seguras por defecto, eliminar secretos expuestos y restringir servicios innecesarios.",
    "A04:2025": "Usar algoritmos criptográficos modernos, gestión segura de claves y proteger los datos en tránsito y reposo.",
    "A05:2025": "Validar entradas con listas permitidas y usar consultas parametrizadas o APIs seguras contra inyección.",
    "A07:2025": "Reforzar autenticación, gestión de sesiones, MFA y políticas de credenciales.",
    "API2:2023": "Validar tokens, expiración, audiencia e issuer; revocar credenciales comprometidas.",
    "API4:2023": "Poner límites a lo que controla el cliente: tamaño de página y de cuerpo, número de elementos, "
                 "tiempo de espera de llamadas salientes e intentos por minuto (rate limiting).",
    "API7:2023": "Validar el host de destino contra una lista permitida antes de hacer la petición del lado del servidor "
                 "y bloquear direcciones internas.",
    "API8:2023": "Usar configuraciones seguras: orígenes CORS explícitos, modo debug desactivado y contenedores sin privilegios.",
}

_CONFIGURACION = ("Posible configuración de seguridad incorrecta: opciones inseguras activadas, como CORS abierto, "
                  "modo debug o contenedores con privilegios.")
_AUTENTICACION = ("Posible falla de autenticación: credenciales o secretos escritos en el código, o tokens que "
                  "no se verifican.")

# Qué patrón sugiere cada categoría, en general (no describe el código concreto). Textos iguales cuando dos categorías
# comparten fragmentos (A02/API8, A07/API2), para que no se repitan en el hallazgo.
DESCRIPCION = {
    "A01:2025": "Posible pérdida de control de acceso: el código usa rutas o URLs controladas por el usuario sin "
                "comprobar que le correspondan (path traversal, SSRF).",
    "A02:2025": _CONFIGURACION,
    "A04:2025": "Posible falla criptográfica: algoritmos débiles, aleatoriedad predecible o claves mal gestionadas.",
    "A05:2025": "Posible inyección: datos externos usados para armar consultas, comandos o contenido sin validarlos "
                "ni escaparlos.",
    "A07:2025": _AUTENTICACION,
    "API2:2023": _AUTENTICACION,
    "API4:2023": "Posible consumo ilimitado de recursos: el código acepta tamaños, cantidades o tiempos controlados "
                 "por el cliente sin un máximo (paginación, cuerpos, archivos, llamadas sin timeout).",
    "API7:2023": "Posible falsificación de solicitudes del lado del servidor (SSRF): el servidor hace una petición a "
                 "una URL controlada por el usuario.",
    "API8:2023": _CONFIGURACION,
}


ESTADO_POTENCIAL = "potencial (requiere verificación)"
ESTADO_PENDIENTE = "pendiente de revisión (evidencia insuficiente)"
COMPUERTA_SEGURA = 0.7  # probabilidad de «vulnerable» por debajo de la cual el modelo duda
MARGEN_SEGURO = 0.15    # distancia mínima de cada categoría asignada a su umbral


def estado(compuerta: float | None, margen: float, coincide_regla: bool) -> str:
    """Regla Z5, variante B (acordada con el equipo el 2026-11-30): un hallazgo queda pendiente de revisión si el
    modelo duda (compuerta < 0,7 o alguna categoría a menos de 0,15 de su umbral) Y ninguna regla estática de su
    categoría lo confirma. Ningún hallazgo sale «confirmado»: eso solo lo decide una revisión humana (§8.3.2)."""
    duda = (compuerta is not None and compuerta < COMPUERTA_SEGURA) or margen < MARGEN_SEGURO
    return ESTADO_PENDIENTE if duda and not coincide_regla else ESTADO_POTENCIAL


def completar(hallazgo: dict, etiquetas: list[str], catalogo: dict[str, dict]) -> dict:
    """Completa un hallazgo usando reglas explicables, no la confianza del modelo."""
    datos = [catalogo[e] for e in etiquetas if e in catalogo]
    niveles = {"baja": 1, "media": 2, "alta": 3}
    severidad = max((SEVERIDAD.get(e, "media") for e in etiquetas), key=niveles.get, default="pendiente")
    cwes = []
    for dato in datos:
        cwes.extend(dato["cwe"][:3])
    recomendaciones = [RECOMENDACION[e] for e in etiquetas if e in RECOMENDACION]
    descripciones = [DESCRIPCION[e] for e in etiquetas if e in DESCRIPCION]
    nombres = ", ".join(e for e in etiquetas)
    hallazgo.update({
        "descripcion": " ".join(dict.fromkeys(descripciones)),
        "cwe": sorted(set(cwes)),
        "severidad": severidad,
        "justificacion_severidad": (
            f"Se estima como {severidad} por la categoría OWASP predicha ({nombres}). "
            "Es una priorización inicial y no sustituye un análisis CVSS o revisión humana."
        ),
        "recomendacion": " ".join(dict.fromkeys(recomendaciones)),
        "estado_verificacion": ESTADO_POTENCIAL,
    })
    return hallazgo
