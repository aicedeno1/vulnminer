"""Análisis estático complementario (RF04): patrones conocidos de código y configuración inseguros.

Las reglas NO asignan categorías: la clasificación es del modelo (sección 7.4 del enunciado: las reglas solo pueden ser
«mecanismos complementarios de extracción de características, identificación de evidencias o validación»). La CLI las
aplica a los fragmentos que el modelo marcó y las deja en el hallazgo como evidencia, indicando si la categoría de la
regla coincide con la del modelo. `notebooks/03_modify.ipynb` mide con qué frecuencia aparece cada regla en el dataset.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

CODIGO = frozenset({"python", "javascript", "typescript"})
JS = frozenset({"javascript", "typescript"})


@dataclass(frozen=True)
class Regla:
    id: str
    descripcion: str
    cwe: str
    categorias: tuple[str, ...]
    lenguajes: frozenset[str]
    patron: re.Pattern


def _r(id, descripcion, cwe, categorias, lenguajes, patron) -> Regla:
    return Regla(id, descripcion, cwe, tuple(categorias), frozenset(lenguajes), re.compile(patron, re.I))


_ENTRADA = r"(?:request\.(?:args|form|json|values|files|get_json|query_params|path_params|data)|req\.(?:query|params|body)|\$_(?:get|post))"
_SQL = r"\b(?:select|insert|update|delete)\b"

REGLAS: tuple[Regla, ...] = (
    _r("ejecucion_de_comandos", "Orden del sistema ejecutada desde el código (shell)", "CWE-78", ["A05:2025"], CODIGO,
       r"shell\s*=\s*true|\bos\.(?:system|popen)\s*\(|child_process|\bexecSync\s*\(|\bspawn\s*\(|\bcp\.exec\s*\("),
    _r("evaluacion_de_codigo", "Texto evaluado como código (eval, exec, new Function)", "CWE-94", ["A05:2025"], CODIGO,
       r"\beval\s*\(|new\s+Function\s*\(|(?<![\w.])exec\s*\("),
    _r("sql_concatenado", "Consulta SQL armada concatenando o formateando datos", "CWE-89", ["A05:2025"], CODIGO,
       rf"{_SQL}[^\n]*(?:['\"`]\s*\+|\+\s*\w|\.format\(|%\s*\(|['\"]\s*%\s*\w|\$\{{)|\bf['\"][^'\"\n]*{_SQL}[^'\"\n]*\{{"),
    _r("html_sin_escapar", "HTML armado o enviado sin escapar", "CWE-79", ["A05:2025"], CODIGO,
       rf"innerHTML\s*=|document\.write\s*\(|dangerouslySetInnerHTML|render_template_string\s*\(|\|\s*safe\b|"
       rf"\bMarkup\s*\(|res\.send\s*\([^)\n]*{_ENTRADA}"),
    _r("ruta_desde_la_peticion", "Ruta de archivo construida con datos de la petición", "CWE-22", ["A01:2025"], CODIGO,
       rf"(?:\bopen|send_file|send_from_directory|sendFile|readFileSync|readFile|createReadStream|unlink|path\.join|"
       rf"os\.path\.join|FileResponse)\s*\([^\n]*(?:{_ENTRADA}|\+\s*\w)"),
    _r("redireccion_abierta", "Redirección a un destino que viene de la petición", "CWE-601", ["A01:2025"], CODIGO,
       rf"redirect\s*\([^\n]*{_ENTRADA}"),
    _r("peticion_a_url_del_usuario", "Petición del servidor a una URL que viene de la petición", "CWE-918",
       ["A01:2025", "API7:2023"], CODIGO,
       rf"(?:requests\.\w+|urlopen|httpx\.\w+|axios(?:\.\w+)?|fetch|https?\.get|got)\s*\([^\n]*{_ENTRADA}"),
    _r("cripto_debil", "Algoritmo criptográfico o protocolo débil (MD5, SHA-1, DES, ECB, SSL/TLS antiguos)", "CWE-327",
       ["A04:2025"], CODIGO,
       r"hashlib\.(?:md5|sha1)\b|createHash\(\s*['\"](?:md5|sha1)['\"]|\bmd5\s*\(|\bDES\b|MODE_ECB|"
       r"PROTOCOL_(?:SSLv2|SSLv3|TLSv1)\b|TLSv1_method"),
    _r("aleatorio_inseguro", "Valor generado con un aleatorio no criptográfico", "CWE-338", ["A04:2025"], CODIGO,
       r"Math\.random\s*\(|\brandom\.(?:random|randint|choice|randrange|getrandbits)\s*\("),
    _r("jwt_sin_verificar", "Token JWT aceptado sin verificar la firma", "CWE-347", ["A07:2025", "API2:2023"], CODIGO,
       r"verify_signature['\"]?\s*:\s*false|algorithms\s*=\s*\[?\s*['\"]none['\"]|jwt\.decode\s*\([^\n]*verify\s*=\s*false|"
       r"\bjwt\.decode\s*\((?![^\n]*algorithms)"),
    _r("credencial_en_codigo", "Contraseña, secreto o clave escrita en el código", "CWE-798", ["A07:2025", "API2:2023"],
       # El valor no puede ser solo el nombre de un esquema de autenticación: `token_type: "Bearer"` no es un secreto.
       CODIGO, r"(?:password|passwd|secret|api_?key|token|private_?key)\w*['\"]?\s*[:=]\s*['\"](?!(?:bearer|basic|digest)['\"])[^'\"\s]{4,}['\"]"),
    _r("tls_sin_verificar", "Certificado TLS no verificado", "CWE-295", ["A07:2025"], CODIGO,
       r"verify\s*=\s*false|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED|CERT_NONE"),
    _r("cors_abierto", "CORS abierto a cualquier origen", "CWE-942", ["A02:2025", "API8:2023"], CODIGO,
       r"CORS\s*\([^\n]*origins?\s*=\s*['\"]\*|allow_origins\s*=\s*\[\s*['\"]\*|Access-Control-Allow-Origin['\"]?\s*[,:]\s*['\"]\*|"
       r"origin\s*:\s*(?:['\"]\*['\"]|true)|\bcors\(\s*\)"),
    _r("debug_activo", "Aplicación en modo depuración", "CWE-489", ["A02:2025", "API8:2023"], CODIGO | {"docker-compose", "dockerfile"},
       r"\bdebug\s*=\s*true|app\.run\([^\n]*debug|FLASK_DEBUG\s*[=:]\s*['\"]?1|NODE_ENV\s*[=:]\s*['\"]?development"),
    _r("limite_desde_la_peticion", "Tamaño, cantidad o límite controlado por el cliente sin máximo", "CWE-770",
       ["API4:2023"], CODIGO,
       rf"(?:limit|page_?size|per_?page|size|count|top)\w*\s*=\s*(?:int\s*\(|parseInt\s*\(|Number\s*\()?\s*{_ENTRADA}|"
       rf"\.limit\s*\(\s*(?:int\s*\(|parseInt\s*\(|Number\s*\()?\s*{_ENTRADA}"),
    _r("contenedor_privilegiado", "Contenedor con privilegios, sudo, socket de Docker o espacios del host", "CWE-250",
       ["A02:2025", "API8:2023"], {"dockerfile", "docker-compose"},
       r"privileged\s*:\s*true|docker\.sock|cap_add|(?:network_mode|pid|ipc)\s*:\s*['\"]?host|^\s*USER\s+root\b|\bsudo\b|"
       r"^\s*EXPOSE\s+22\b"),
)

_USUARIO = re.compile(r"^\s*USER\s+", re.I | re.M)


def indicadores(numeradas: list[tuple[int, str]], lenguaje: str) -> list[dict]:
    """Reglas que aparecen en las líneas (sin comentarios) de un fragmento. `numeradas` son (número de línea en el
    archivo, texto). Cada indicador trae la regla, su CWE y categorías relacionadas, y la primera línea donde aparece."""
    salida = []
    for regla in REGLAS:
        if lenguaje not in regla.lenguajes:
            continue
        linea = next((n for n, texto in numeradas if regla.patron.search(texto)), None)
        if linea is not None:
            salida.append({"regla": regla.id, "descripcion": regla.descripcion, "cwe": regla.cwe,
                           "categorias": list(regla.categorias), "linea": linea})
    # Un Dockerfile sin ninguna instrucción USER corre como root (el fragmento es el archivo entero).
    if lenguaje == "dockerfile" and numeradas and not _USUARIO.search("\n".join(t for _, t in numeradas)) \
            and not any(i["regla"] == "contenedor_privilegiado" for i in salida):
        salida.append({"regla": "contenedor_privilegiado", "descripcion": "Dockerfile sin instrucción USER: corre como root",
                       "cwe": "CWE-250", "categorias": ["A02:2025", "API8:2023"], "linea": numeradas[0][0]})
    return salida
