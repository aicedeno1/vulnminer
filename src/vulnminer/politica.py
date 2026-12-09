"""Política de bloqueo (D2 del plan de trabajo): qué hallazgos impiden el merge.

Un hallazgo es *bloqueante* si cumple las tres condiciones de la política: severidad igual o mayor que la mínima,
un estado de verificación de los que bloquean y confianza del modelo igual o mayor que la mínima. Los demás se
listan como advertencia y no cambian el código de salida.

Por ahora rige la política por defecto (D2: severidad alta y estado «potencial»). M3 la leerá de un archivo
versionado y le pasará a `es_bloqueante` el diccionario resultante, sin cambiar esta función.
"""
from __future__ import annotations

from .hallazgos import ESTADO_POTENCIAL

_NIVEL = {"baja": 1, "media": 2, "alta": 3}

POLITICA_POR_DEFECTO = {
    "severidad_minima": "alta",
    "estados_que_bloquean": [ESTADO_POTENCIAL],
    "confianza_minima": 0.0,
}


def es_bloqueante(hallazgo: dict, politica: dict | None = None) -> bool:
    """Si el hallazgo impide el merge según la política. Un campo ausente o desconocido nunca bloquea."""
    politica = politica or POLITICA_POR_DEFECTO
    nivel = _NIVEL.get(hallazgo.get("severidad"), 0)
    return (nivel >= _NIVEL[politica["severidad_minima"]]
            and hallazgo.get("estado_verificacion") in politica["estados_que_bloquean"]
            and float(hallazgo.get("confianza_modelo", 0)) >= politica["confianza_minima"])


def contar_bloqueantes(hallazgos: list[dict], politica: dict | None = None) -> int:
    return sum(es_bloqueante(h, politica) for h in hallazgos)
