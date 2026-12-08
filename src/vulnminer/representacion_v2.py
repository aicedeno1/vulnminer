"""Representación v2 del código para el modelo (fase Modify): menos memorización y más estructura.

El modelo 0.3.0 mira bolsas de palabras y de caracteres del código. Dos problemas medidos en
`notebooks/05_explicabilidad.ipynb` y en `docs/informe/informe.md` (§5.2 y §6):

* **Memoriza valores y estilos de pocos proyectos** (`hgfedcba`, el Dockerfile de ejemplo de KICS): el F1 macro es 0,94
  en entrenamiento y 0,48 en test.
* **No ve la estructura**: no sabe que una consulta SQL armada con datos de la petición y *sin* parámetros es distinta
  de una parametrizada, así que en código real no detecta lo que no se parece literalmente a un caso de libro.

`RepresentacionV2` es un transformador de scikit-learn que sustituye al paso `tfidf` del pipeline (misma interfaz que
usa `predictor.Predictor`: `transform` y `get_feature_names_out`) y suma tres cosas, cada una opcional para poder
medirla por separado (`scripts/experimentar_representacion.py`):

1. `credenciales`: `normalizar_codigo_v2` quita los docstrings y **vacía** el literal que se asigna a una variable con
   nombre de credencial (`password = ""`), sin dejar un marcador (en el v1 un marcador fijo acabó siendo el token más
   pesado). La estructura «una credencial recibe un literal» sigue siendo visible; el valor no.
2. `min_grupos`: un token entra al modelo solo si aparece en al menos `min_grupos` grupos distintos de entrenamiento
   (vocabulario por grupos, calculado SOLO con los datos de entrenamiento de cada ajuste). Lo que sale de uno o dos
   proyectos no es un patrón de vulnerabilidad.
3. `reglas` y `estructura`: indicadores binarios de seguridad (entrada de la petición, sumideros peligrosos, y también
   sus contrapartes seguras: consulta parametrizada, ruta saneada, hash de contraseñas…) como columnas del modelo. Son los
   «mecanismos complementarios de extracción de características» que permite el enunciado (§7.4): **no asignan
   categorías**, el modelo aprende cuánto pesa cada uno. Se calculan sobre el texto con los espacios colapsados, igual
   en entrenamiento y en la CLI, porque el dataset trae métodos de CVEfixes aplanados en una línea y la CLI los trae en
   varias.

Debe seguir siendo un módulo estable: joblib guarda por referencia la clase y las funciones del artefacto.
"""
from __future__ import annotations

import re
from collections import defaultdict

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline

from .fragmentos import normalizar_codigo
from .reglas import REGLAS

# ----------------------------------------------------------------------------------------- normalización v2
_RE_DOCSTRING = re.compile(r"""^[ \t]*[rRuUbBfF]{0,2}("\"\"|''')(?:(?!\1).)*?\1(?=[ \t]*$)""", re.S | re.M)
_NOMBRE_CREDENCIAL = (r"(?:password|passwd|pwd|passphrase|secret|token|api[_-]?key|apikey|private[_-]?key|"
                      r"access[_-]?key|client[_-]?secret|credential|auth[_-]?key|bearer)")
_RE_CREDENCIAL = re.compile(
    rf"""(?P<pre>["']?{_NOMBRE_CREDENCIAL}\w*["']?\s*[:=]\s*)(?P<q>["'`])(?P<valor>[^"'`\n]*)(?P=q)""", re.I)


def quitar_docstrings(texto: str) -> str:
    """Quita las cadenas de triple comilla que ocupan sus propias líneas (docstrings). Las que van como argumento o se
    asignan a una variable (SQL, plantillas) no se tocan."""
    return _RE_DOCSTRING.sub("", texto)


def vaciar_credenciales(texto: str) -> str:
    """`password = "hunter2"` → `password = ""`. Solo literales entre comillas: lo que se lee de otra parte
    (`os.environ[...]`, `request.form[...]`) no se toca."""
    return _RE_CREDENCIAL.sub(lambda m: f"{m.group('pre')}{m.group('q')}{m.group('q')}", texto)


def normalizar_codigo_v2(texto: str) -> str:
    """Entrada de los vectorizadores de la representación v2: `normalizar_codigo` sin docstrings y sin valores de
    credenciales. Función de módulo (joblib la guarda por referencia); `normalizar_codigo` no cambia."""
    return normalizar_codigo(vaciar_credenciales(quitar_docstrings(texto)))


def _plano(texto: str) -> str:
    """Texto sin docstrings, con espacios colapsados y en minúsculas, pero CON los valores (los indicadores necesitan ver
    si hay un literal, aunque la representación de palabras no lo vea)."""
    return re.sub(r"\s+", " ", quitar_docstrings(texto)).strip().lower()


# ------------------------------------------------------------------------------------- literales raros por grupos
# Una cadena de una sola palabra («hgfedcba», «s3cr3t-key-2024») no tiene espacios: se parece a un valor (secreto,
# identificador de ejemplo), no a texto de una consulta. Las que tienen espacios (SQL, mensajes) no se tocan.
_RE_LITERAL_OPACO = re.compile(r"""(?P<q>["'`])(?P<c>[^\s"'`\\]{4,64})(?P=q)""")


def literales_por_grupos(textos, grupos, minimo: int) -> frozenset[str]:
    """Contenidos (en minúsculas) de literales de una sola palabra que aparecen en al menos `minimo` grupos distintos.

    `password`, `sha256` o `authorization` salen de muchos proyectos y son señal; `hgfedcba` sale de uno y es un valor.
    """
    grupos_de: dict[str, set] = defaultdict(set)
    for texto, grupo in zip(textos, grupos):
        for m in _RE_LITERAL_OPACO.finditer(texto):
            grupos_de[m.group("c").lower()].add(grupo)
    return frozenset(c for c, g in grupos_de.items() if len(g) >= minimo)


def vaciar_literales_raros(texto: str, frecuentes: frozenset[str]) -> str:
    """Vacía (sin marcador) los literales de una palabra que no están entre los frecuentes: `'hgfedcba'` → `''`."""
    return _RE_LITERAL_OPACO.sub(lambda m: m.group(0) if m.group("c").lower() in frecuentes else m.group("q") * 2, texto)


# --------------------------------------------------------------------------------------- vocabulario por grupos
_RE_PALABRA = re.compile(r"[a-z_$][\w$]*|\d+")


def vocabulario_por_grupos(textos, grupos, minimo: int) -> frozenset[str]:
    """Palabras (identificadores y números, en minúsculas) que aparecen en al menos `minimo` grupos distintos."""
    grupos_de: dict[str, set] = defaultdict(set)
    for texto, grupo in zip(textos, grupos):
        for palabra in set(_RE_PALABRA.findall(texto)):
            grupos_de[palabra].add(grupo)
    return frozenset(p for p, g in grupos_de.items() if len(g) >= minimo)


def filtrar_vocabulario(texto: str, vocabulario: frozenset[str]) -> str:
    """Cambia por un espacio cada palabra que no está en el vocabulario. No deja marcador: solo desaparece."""
    return _RE_PALABRA.sub(lambda m: m.group() if m.group() in vocabulario else " ", texto)


# --------------------------------------------------------------------------------------- indicadores binarios
_ENTRADA = (r"(?:request\.(?:args|form|json|values|files|get_json|query_params|path_params|data|headers|cookies|body)"
            r"|req\.(?:query|params|body|headers|cookies)|\$_(?:get|post|request)"
            r"|@(?:requestbody|requestparam|pathvariable|body|query|param)\b)")

# Cada indicador es (nombre, patrón sobre el texto en minúsculas con espacios colapsados). Hay de riesgo y de «seguro»:
# el modelo decide qué peso tiene cada uno. Ninguno asigna una categoría.
ESTRUCTURA: tuple[tuple[str, str], ...] = (
    # entradas y sumideros de inyección (A05)
    ("entrada_peticion", _ENTRADA),
    ("sql_palabras", r"\bselect\b.{0,200}?\bfrom\b|\binsert into\b|\bupdate\b.{0,100}?\bset\b|\bdelete from\b"),
    ("sql_ejecucion", r"\.(?:execute|executemany|executescript|query|raw)\s*\("),
    ("concat_o_formato", r"['\"`]\s*\+|\+\s*['\"`]|\.format\s*\(|['\"]\s*%\s*[\(\w]|\$\{|\bf['\"]"),
    ("consulta_parametrizada",
     r"(?:execute|query)\s*\([^)]*,\s*[\(\[\{]|\?\s*[,)]|%s['\"]\s*,\s*[\(\[]|\$\d+\b|:\w+['\"]\s*,\s*\{|"
     r"\.prepare\s*\(|preparedstatement|bindparam|\.where\s*\(\s*\{"),
    ("ejecuta_comando", r"\bos\.(?:system|popen)\s*\(|\bsubprocess\.\w+|child_process|\bexecsync\s*\(|\bspawn\s*\(|\bpopen\s*\("),
    ("shell_true", r"shell\s*=\s*true"),
    ("shell_false_o_lista", r"shell\s*=\s*false|\bexecfile\s*\("),
    ("eval_o_exec", r"\beval\s*\(|(?<![\w.])exec\s*\(|new\s+function\s*\(|vm\.run\w*"),
    ("deserializacion", r"pickle\.loads?\b|yaml\.load\s*\((?![^)]*safeloader)|marshal\.loads|node-serialize|unserialize"),
    # rutas de archivo y URL (A01, API7)
    ("abre_archivo", r"\b(?:open|send_file|send_from_directory|sendfile|readfilesync|readfile|createreadstream|writefile|"
                     r"writefilesync|unlink|rmtree)\s*\("),
    ("une_ruta", r"os\.path\.join|path\.join|path\.resolve"),
    ("ruta_saneada", r"secure_filename|os\.path\.basename|path\.basename|realpath|abspath|is_relative_to|"
                     r"\.startswith\s*\(|normalize\s*\("),
    ("peticion_http_saliente", r"\brequests\.\w+\s*\(|\burlopen\s*\(|\bhttpx\.|\baxios|\bfetch\s*\(|\bhttps?\.get\s*\(|\bgot\s*\(|urllib"),
    ("destino_validado", r"allowlist|whitelist|allowed_hosts|\burlparse\s*\(|new\s+url\s*\(|\.hostname|\.netloc|ipaddress|is_private"),
    ("redireccion", r"\bredirect\s*\("),
    ("redireccion_validada", r"is_safe_url|url_has_allowed_host|startswith\s*\(\s*['\"]/"),
    ("html_de_salida", r"innerhtml|document\.write|render_template_string|\|\s*safe\b|\bmarkup\s*\(|dangerouslysetinnerhtml|res\.send\s*\("),
    ("escape_de_salida", r"\bescape\s*\(|sanitize|dompurify|\bbleach\b|encodeuricomponent|htmlspecialchars|textcontent"),
    # criptografía, tokens y autenticación (A04, A07, API2)
    ("hash_debil", r"\bmd5\b|\bsha-?1\b"),
    ("hash_de_contrasenas", r"bcrypt|argon2|scrypt|pbkdf2|werkzeug\.security|passlib"),
    ("modo_cripto_debil", r"\becb\b|\bdes\b|\brc4\b|sslv[23]|tlsv1\b"),
    ("aleatorio_debil", r"math\.random|\brandom\.(?:random|randint|choice|randrange|getrandbits)\s*\("),
    ("aleatorio_seguro", r"\bsecrets\.|crypto\.randombytes|randomuuid|os\.urandom|securerandom"),
    ("jwt_en_uso", r"\bjwt\b"),
    ("jwt_verifica", r"jwt\.verify|algorithms\s*=|verify_signature['\"]?\s*:\s*true|jwtverify"),
    ("jwt_sin_verificar", r"jwt\.decode\s*\((?![^)]*(?:algorithms|key|secret))|verify_signature['\"]?\s*:\s*false|"
                          r"algorithms?\s*[:=]\s*\[?\s*['\"]none"),
    ("credencial_literal", r"(?:password|passwd|pwd|secret|token|api_?key|private_?key|access_?key)\w*['\"]?\s*[:=]\s*['\"][^'\"\s]{4,}['\"]"),
    ("credencial_desde_entorno", r"os\.environ|os\.getenv|process\.env|\bgetenv\s*\(|vault|secretsmanager|keyring|\bconfig\["),
    ("tls_sin_verificar", r"verify\s*=\s*false|rejectunauthorized\s*:\s*false|cert_none|node_tls_reject_unauthorized"),
    # configuración (A02, API8)
    ("cors_abierto", r"\bcors\(\s*\)|origins?\s*=\s*['\"]\*|allow_origins\s*=\s*\[\s*['\"]\*|"
                     r"access-control-allow-origin['\"]?\s*[,:]\s*['\"]\*|origin\s*:\s*(?:true|['\"]\*)"),
    ("cors_restringido", r"origins?\s*[:=]\s*\[?\s*['\"]https?://"),
    ("debug_activo", r"\bdebug\s*=\s*true|app\.run\([^)]*debug|flask_debug|node_env\s*[:=]\s*['\"]?development"),
    ("traza_expuesta", r"traceback\.print|print_exc|\.stack\b|jsonify\s*\(\s*str\s*\(\s*e"),
    ("privilegios_de_contenedor", r"privileged\s*:\s*true|docker\.sock|cap_add|network_mode\s*:\s*['\"]?host|"
                                  r"\bpid\s*:\s*['\"]?host|\buser\s+(?:root|0)\b|\bsudo\b|\bexpose\s+22\b"),
    # `from x import y` de Python no encaja: tras la imagen del FROM tiene que venir otra instrucción de Dockerfile.
    ("dockerfile_sin_user", r"^from\s+\S+(?:\s+as\s+\S+)?\s+(?:run|copy|add|env|workdir|expose|cmd|entrypoint|label|arg|"
                            r"volume|healthcheck)\b(?!.*\buser\b)"),
    # API: endpoint, autenticación, propietario y límites (A01, API1, API2, API4)
    ("endpoint", r"@(?:app|router|bp|blueprint|api)\.(?:route|get|post|put|delete|patch)|@(?:get|post|put|delete|patch)"
                 r"(?:mapping)?\b|\b(?:app|router)\.(?:get|post|put|delete|patch|use)\s*\(|@restcontroller|@requestmapping|"
                 r"@controller\b"),
    ("exige_autenticacion", r"login_required|jwt_required|requires_auth|permission_classes|permission_required|"
                            r"@useguards|authguard|passport\.authenticate|verifytoken|isauthenticated|@preauthorize|"
                            r"@secured|get_jwt_identity|current_user|req\.user|request\.user"),
    ("comprueba_propietario", r"owner_?id|\.owner\b|user_?id\s*==|\.user\s*==|filter\([^)]*user|where[^;]*user_?id|"
                              r"is_admin|has_role|@roles\s*\(|role\s*==|permission"),
    ("limite_del_cliente", r"(?:limit|page_?size|per_?page|size|count|top)\w*\s*=\s*(?:int\s*\(|parseint\s*\(|number\s*\()?\s*(?:request|req)\."),
    ("limite_maximo", r"\bmin\s*\([^)]*\d+|max_?page|max_?limit|\bclamp\b|\.limit\s*\(\s*\d+"),
    ("limite_de_tasa", r"ratelimit|rate_limit|throttle|limiter|slowdown"),
    ("manejo_de_errores", r"\btry\s*[:{]|\bexcept\b|\bcatch\s*\("),
)
_ESTRUCTURA_RE = tuple((nombre, re.compile(patron)) for nombre, patron in ESTRUCTURA)
# Las reglas de `reglas.py` (RF04) como columnas del modelo. `contenedor_privilegiado` va anclada a líneas y aquí el
# texto no tiene saltos: la cubre `privilegios_de_contenedor` / `dockerfile_sin_user`.
_REGLAS_RE = tuple((r.id, r.patron) for r in REGLAS if r.id != "contenedor_privilegiado")

# Interacciones («flujo» entre una entrada y un sumidero sin su contraparte segura). Un modelo lineal no puede hacer un Y
# lógico entre columnas: sin esto, `subprocess` en una biblioteca pesa igual que `subprocess` con `request.args`.
# Cada una usa solo indicadores de `ESTRUCTURA`: (nombre, función de los valores por nombre).
INTERACCIONES: tuple[tuple[str, object], ...] = (
    ("entrada_a_comando", lambda e: e["entrada_peticion"] and (e["ejecuta_comando"] or e["shell_true"])),
    ("entrada_a_eval", lambda e: e["entrada_peticion"] and e["eval_o_exec"]),
    ("entrada_a_sql_sin_parametros", lambda e: e["entrada_peticion"] and e["sql_ejecucion"] and e["concat_o_formato"]
     and not e["consulta_parametrizada"]),
    ("entrada_a_archivo_sin_sanear", lambda e: e["entrada_peticion"] and (e["abre_archivo"] or e["une_ruta"])
     and not e["ruta_saneada"]),
    ("entrada_a_http_sin_validar", lambda e: e["entrada_peticion"] and e["peticion_http_saliente"] and not e["destino_validado"]),
    ("entrada_a_redireccion_sin_validar", lambda e: e["entrada_peticion"] and e["redireccion"] and not e["redireccion_validada"]),
    ("entrada_a_html_sin_escapar", lambda e: e["entrada_peticion"] and e["html_de_salida"] and not e["escape_de_salida"]),
    ("endpoint_sin_autenticacion", lambda e: e["endpoint"] and not e["exige_autenticacion"]),
    ("endpoint_con_limite_sin_maximo", lambda e: e["endpoint"] and e["limite_del_cliente"] and not e["limite_maximo"]),
    ("jwt_sin_verificacion", lambda e: e["jwt_en_uso"] and not e["jwt_verifica"]),
    ("credencial_literal_sin_entorno", lambda e: e["credencial_literal"] and not e["credencial_desde_entorno"]),
)

NOMBRES_REGLAS = tuple(f"regla_{i}" for i, _ in _REGLAS_RE)
NOMBRES_ESTRUCTURA = tuple(f"est_{n}" for n, _ in _ESTRUCTURA_RE) + tuple(f"int_{n}" for n, _ in INTERACCIONES)


def indicadores_binarios(texto: str, reglas: bool = True, estructura: bool = True) -> list[float]:
    """Valores 0/1 de las reglas y de los indicadores estructurales (con sus interacciones) de un fragmento, en el orden
    de `NOMBRES_REGLAS` y `NOMBRES_ESTRUCTURA`."""
    plano = _plano(texto)
    valores: list[float] = []
    if reglas:
        valores += [1.0 if patron.search(plano) else 0.0 for _, patron in _REGLAS_RE]
    if estructura:
        presentes = {nombre: bool(patron.search(plano)) for nombre, patron in _ESTRUCTURA_RE}
        valores += [1.0 if presentes[nombre] else 0.0 for nombre, _ in _ESTRUCTURA_RE]
        valores += [1.0 if funcion(presentes) else 0.0 for _, funcion in INTERACCIONES]
    return valores


# --------------------------------------------------------------------------------------------- transformador
_PALABRAS = dict(token_pattern=r"(?u)\b\w[\w.$:/-]*\b", lowercase=False, preprocessor=None, ngram_range=(1, 2),
                 min_df=2, sublinear_tf=True)
_CARACTERES = dict(analyzer="char_wb", lowercase=False, preprocessor=None, ngram_range=(3, 5), min_df=2,
                   sublinear_tf=True)


class RepresentacionV2(BaseEstimator, TransformerMixin):
    """TF-IDF de palabras y de caracteres sobre `normalizar_codigo_v2` (con vocabulario por grupos opcional) más los
    indicadores binarios de reglas y de estructura (opcionales). Es el paso `tfidf` del pipeline.

    `fit(X, y, groups=...)`: `groups` es el grupo de cada fragmento de entrenamiento (obligatorio con
    `min_grupos > 1`). Con un `Pipeline` se pasa como `tfidf__groups=...`.
    `peso_indicadores` multiplica las columnas binarias: las columnas TF-IDF van normalizadas y valen mucho menos que 1.
    """

    def __init__(self, credenciales: bool = True, min_grupos: int = 1, reglas: bool = True, estructura: bool = True,
                 peso_indicadores: float = 1.0, max_caracteres: int | None = 50000, min_grupos_literales: int = 1):
        self.credenciales = credenciales
        self.min_grupos = min_grupos
        self.reglas = reglas
        self.estructura = estructura
        self.peso_indicadores = peso_indicadores
        self.max_caracteres = max_caracteres
        self.min_grupos_literales = min_grupos_literales

    # -- texto
    def _normalizar(self, texto: str) -> str:
        if not self.credenciales:
            return normalizar_codigo(texto)
        frecuentes = getattr(self, "literales_frecuentes_", None)
        if frecuentes is None:
            return normalizar_codigo_v2(texto)
        return normalizar_codigo(vaciar_literales_raros(vaciar_credenciales(quitar_docstrings(texto)), frecuentes))

    def _textos(self, X) -> list[str]:
        textos = [self._normalizar(x) for x in X]
        vocabulario = getattr(self, "vocabulario_", None)
        return [filtrar_vocabulario(t, vocabulario) for t in textos] if vocabulario is not None else textos

    def _nombres_indicadores(self) -> list[str]:
        return (list(NOMBRES_REGLAS) if self.reglas else []) + (list(NOMBRES_ESTRUCTURA) if self.estructura else [])

    # -- API de scikit-learn
    def fit(self, X, y=None, groups=None):
        X = list(X)
        self.vocabulario_ = None
        self.literales_frecuentes_ = None
        if self.credenciales and self.min_grupos_literales and self.min_grupos_literales > 1:
            if groups is None:
                raise ValueError("min_grupos_literales > 1 necesita `groups` (un grupo por fragmento de entrenamiento)")
            previos = [vaciar_credenciales(quitar_docstrings(x)) for x in X]
            self.literales_frecuentes_ = literales_por_grupos(previos, list(groups), int(self.min_grupos_literales))
        if self.min_grupos and self.min_grupos > 1:
            if groups is None:
                raise ValueError("min_grupos > 1 necesita `groups` (un grupo por fragmento de entrenamiento)")
            normalizados = [self._normalizar(x) for x in X]
            self.vocabulario_ = vocabulario_por_grupos(normalizados, list(groups), int(self.min_grupos))
        textos = self._textos(X)
        self.palabras_ = TfidfVectorizer(**_PALABRAS).fit(textos)
        self.caracteres_ = TfidfVectorizer(**_CARACTERES, max_features=self.max_caracteres).fit(textos)
        return self

    def transform(self, X):
        X = list(X)
        textos = self._textos(X)
        bloques = [self.palabras_.transform(textos), self.caracteres_.transform(textos)]
        if self._nombres_indicadores():
            fila = [indicadores_binarios(x, self.reglas, self.estructura) for x in X]
            bloques.append(csr_matrix(np.asarray(fila, dtype=float).reshape(len(X), -1) * self.peso_indicadores))
        return hstack(bloques, format="csr")

    def get_feature_names_out(self, input_features=None):
        nombres = [f"palabras__{n}" for n in self.palabras_.get_feature_names_out()]
        nombres += [f"caracteres__{n}" for n in self.caracteres_.get_feature_names_out()]
        nombres += [f"reglas__{n}" for n in self._nombres_indicadores()]
        return np.asarray(nombres, dtype=object)


def construir_pipeline_v2(algoritmo: str = "lr", representacion: RepresentacionV2 | None = None,
                          **hiperparametros) -> Pipeline:
    """Pipeline sin entrenar con la misma forma que el artefacto (`tfidf` → `clasificador`), con la representación v2.

    Se entrena con `pipeline.fit(textos, Y, tfidf__groups=grupos)` si `min_grupos > 1`.
    """
    from .modelos import ALGORITMOS, HIPERPARAMETROS  # import tardío: modelos importa predictor, que no depende de esto
    if algoritmo not in HIPERPARAMETROS:
        raise ValueError(f"Algoritmo desconocido: {algoritmo!r} (válidos: {', '.join(HIPERPARAMETROS)})")
    base = ALGORITMOS[algoritmo](**{**HIPERPARAMETROS[algoritmo], **hiperparametros})
    return Pipeline([("tfidf", representacion if representacion is not None else RepresentacionV2()),
                     ("clasificador", OneVsRestClassifier(base))])
