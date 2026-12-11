"""Política de bloqueo (D2 del plan de trabajo): qué hallazgos impiden el merge.

Un hallazgo es *bloqueante* si cumple todas estas condiciones: severidad igual o mayor que la mínima, un estado de
verificación de los que bloquean, confianza del modelo igual o mayor que la mínima y, si ninguna regla estática
confirma la categoría que dio el modelo, confianza igual o mayor que `confianza_minima_sin_regla`. Los demás se listan
como advertencia y no cambian el código de salida.

La última condición sigue el mismo criterio que el estado «pendiente de revisión» (`hallazgos.estado`): un hallazgo que
el modelo da con poca seguridad y que ninguna regla respalda es el que más falsos positivos produce (M6), mientras que
uno respaldado por una regla bloquea aunque la confianza sea baja.

La política vive en un archivo versionado y protegido por CODEOWNERS (`vulnminer-politica.json`, M3), que se pasa con
`--policy`. Sin esa opción rige `POLITICA_POR_DEFECTO`, que tiene los mismos valores que el archivo del repositorio.
"""
from __future__ import annotations

import json
from pathlib import Path

from .hallazgos import ESTADO_PENDIENTE, ESTADO_POTENCIAL

_NIVEL = {"baja": 1, "media": 2, "alta": 3}
ESTADOS_CONOCIDOS = (ESTADO_POTENCIAL, ESTADO_PENDIENTE)
_CLAVES = ("severidad_minima", "estados_que_bloquean", "confianza_minima")
_CLAVES_OPCIONALES = ("confianza_minima_sin_regla",)   # si falta, vale lo mismo que confianza_minima
_CLAVES_LIBRES = ("version", "descripcion")             # documentan el archivo; no cambian el resultado

POLITICA_POR_DEFECTO = {
    "severidad_minima": "alta",
    "estados_que_bloquean": [ESTADO_POTENCIAL],
    "confianza_minima": 0.0,
    "confianza_minima_sin_regla": 0.70,
}


def _confirmado_por_regla(hallazgo: dict) -> bool:
    return any(i.get("coincide_con_modelo") for i in hallazgo.get("indicadores_estaticos") or [])


def es_bloqueante(hallazgo: dict, politica: dict | None = None) -> bool:
    """Si el hallazgo impide el merge según la política. Un campo ausente o desconocido nunca bloquea."""
    politica = politica or POLITICA_POR_DEFECTO
    nivel = _NIVEL.get(hallazgo.get("severidad"), 0)
    confianza = float(hallazgo.get("confianza_modelo", 0))
    sin_regla = politica.get("confianza_minima_sin_regla", politica["confianza_minima"])
    return (nivel >= _NIVEL[politica["severidad_minima"]]
            and hallazgo.get("estado_verificacion") in politica["estados_que_bloquean"]
            and confianza >= politica["confianza_minima"]
            and (_confirmado_por_regla(hallazgo) or confianza >= sin_regla))


def _confianza(valor, nombre: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not 0 <= valor <= 1:
        raise ValueError(f"--policy: {nombre} debe ser un número entre 0 y 1, no {valor!r}")
    return float(valor)


def cargar_politica(ruta: Path) -> dict:
    """Lee y valida un archivo de política. Devuelve las cuatro condiciones, ya normalizadas.

    Es estricta a propósito: una clave mal escrita, un valor desconocido o una clave ausente son un error de ejecución
    (código 2) y no se cae en silencio a otra política, que podría dejar pasar hallazgos que el equipo quiso bloquear.
    """
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise ValueError(f"--policy: {ruta} no es un JSON válido ({error.msg}, línea {error.lineno})") from None
    if not isinstance(datos, dict):
        raise ValueError(f"--policy: {ruta} debe ser un objeto JSON con {', '.join(_CLAVES)}")
    desconocidas = sorted(set(datos) - set(_CLAVES) - set(_CLAVES_OPCIONALES) - set(_CLAVES_LIBRES))
    if desconocidas:
        raise ValueError(f"--policy: {ruta} tiene claves desconocidas {desconocidas}; "
                         f"se esperan {list(_CLAVES)} y, opcional, {list(_CLAVES_OPCIONALES)}")
    faltan = [clave for clave in _CLAVES if clave not in datos]
    if faltan:
        raise ValueError(f"--policy: a {ruta} le faltan las claves {faltan}")
    severidad = datos["severidad_minima"]
    if severidad not in _NIVEL:
        raise ValueError(f"--policy: severidad_minima debe ser una de {list(_NIVEL)}, no {severidad!r}")
    estados = datos["estados_que_bloquean"]
    if not isinstance(estados, list) or not estados or any(e not in ESTADOS_CONOCIDOS for e in estados):
        raise ValueError(f"--policy: estados_que_bloquean debe ser una lista no vacía con valores de "
                         f"{list(ESTADOS_CONOCIDOS)}, no {estados!r}")
    confianza = _confianza(datos["confianza_minima"], "confianza_minima")
    sin_regla = _confianza(datos.get("confianza_minima_sin_regla", confianza), "confianza_minima_sin_regla")
    if sin_regla < confianza:
        raise ValueError("--policy: confianza_minima_sin_regla no puede ser menor que confianza_minima: lo que se "
                         "exige a un hallazgo sin regla estática nunca es menos que lo que se exige a todos")
    return {"severidad_minima": severidad, "estados_que_bloquean": list(dict.fromkeys(estados)),
            "confianza_minima": confianza, "confianza_minima_sin_regla": sin_regla}
