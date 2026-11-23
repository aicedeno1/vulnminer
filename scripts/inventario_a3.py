#!/usr/bin/env python3
"""A3 · Inventario de candidatos para el dataset (Sample).

Recorre data/external/ (bajado con scripts/descargar_fuentes.py) y escribe data/raw/inventario_a3.csv
con UN ARCHIVO (o un punto de VAmPI) por fila: fuente, tema, categorías OWASP provisionales y etiqueta
de origen. Todavía no son los registros del dataset (un registro = un fragmento): eso es A4.

Las categorías son PROVISIONALES: salen de la pestaña «Categorías» del Excel del equipo, no de una tabla
CWE-OWASP oficial (esa es la tarea A5). Solo se lee texto: no se ejecuta nada de lo descargado.

Uso:  python scripts/inventario_a3.py
"""
import re
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from descargar_fuentes import FUENTES  # noqa: E402  (commits y licencias fijados)

EXT = RAIZ / "data" / "external"
SALIDA = RAIZ / "data" / "raw" / "inventario_a3.csv"

A01, A02, A04, A05, A07 = "A01:2025", "A02:2025", "A04:2025", "A05:2025", "A07:2025"
API2, API3, API7, API8 = "API2:2023", "API3:2023", "API7:2023", "API8:2023"
SEL, RES, OPC = "seleccionado", "reserva", "opcional"

EXT_CODIGO = {".py": "python", ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript",
              ".ts": "typescript", ".tsx": "typescript"}

# Comentarios que contienen la ETIQUETA dentro del propio código (hay que quitarlos antes de entrenar: A12).
RE_ALERTA = re.compile(r"(?:#|//|/\*)[^\n]*?\$\s*Alert|(?:#|//)\s*(?:NOT OK|BAD)\b")
RE_SEGURO = re.compile(r"(?:#|//)\s*(?:GOOD|OK)\b")
RE_DELATOR_BANDIT = re.compile(r"#\s*(?:Possible|Severity|Medium|High|Low)\b", re.I)

# ---- CodeQL: carpeta de prueba -> (tema, owasp2025, api2023, estado, nota) ----------------------------
# Verificado leyendo el .qlref de cada carpeta; NO se asigna por número de CWE (p. ej. el CWE-862 de JS es
# «contraseña vacía en configuración» y el CWE-915 de JS es contaminación de prototipos, no asignación masiva).
CODEQL_PY = {
    "CWE-022-PathInjection": ("path_traversal", [A01], [], SEL, ""),
    "CWE-022-TarSlip": ("path_traversal", [A01], [], SEL, "extracción de tar con rutas relativas"),
    "CWE-918-ServerSideRequestForgery": ("ssrf", [A01], [API7], SEL, ""),
    "CWE-942-CorsMisconfigurationMiddleware": ("cors_abierto", [A02], [API8], SEL, "FastAPI/Starlette"),
    "CWE-215-FlaskDebug": ("debug_activo", [A02], [API8], SEL, ""),
    "CWE-327-BrokenCryptoAlgorithm": ("cripto_debil", [A04], [], SEL, ""),
    "CWE-327-WeakSensitiveDataHashing": ("cripto_debil", [A04], [], SEL, "hash débil de datos sensibles"),
    "CWE-326-WeakCryptoKey": ("cripto_debil", [A04], [], SEL, ""),
    "CWE-327-InsecureProtocol": ("cripto_debil", [A04], [], SEL, "versiones de protocolo TLS/SSL"),
    "CWE-327-InsecureDefaultProtocol": ("cripto_debil", [A04], [], SEL, ""),
    "CWE-089-SqlInjection": ("inyeccion_sql", [A05], [], SEL, ""),
    "CWE-078-CommandInjection": ("inyeccion_comandos", [A05], [], SEL, ""),
    "CWE-078-UnsafeShellCommandConstruction": ("inyeccion_comandos", [A05], [], SEL, ""),
    "CWE-079-ReflectedXss": ("xss", [A05], [], SEL, ""),
    "CWE-079-Jinja2WithoutEscaping": ("xss", [A05], [], SEL, ""),
    "CWE-094-CodeInjection": ("inyeccion_codigo", [A05], [], SEL, ""),
    "CWE-798-HardcodedCredentials": ("credenciales_en_codigo", [A07], [API2], SEL, ""),
}
# Carpetas excluidas a propósito: variantes de las anteriores (duplicados casi exactos) y -py2 (sintaxis Python 2).
CODEQL_JS = {  # subruta bajo javascript/ql/test/query-tests/Security
    "CWE-022/TaintedPath": ("path_traversal", [A01], [], SEL, ""),
    "CWE-022/ZipSlip": ("path_traversal", [A01], [], SEL, ""),
    "CWE-918": ("ssrf", [A01], [API7], SEL, "incluye ClientSideRequestForgery (navegador): revisar a mano"),
    "CWE-942": ("cors_abierto", [A02], [API8], SEL, ""),
    "CWE-327": ("cripto_debil", [A04], [], SEL, "BadRandomness y BrokenCryptoAlgorithm"),
    "CWE-338": ("aleatoriedad_insegura", [A04], [], SEL, "Math.random para valores sensibles"),
    "CWE-326": ("cripto_debil", [A04], [], SEL, ""),
    "CWE-089/untyped": ("inyeccion_sql", [A05], [], SEL, ""),
    "CWE-089/typed": ("inyeccion_sql", [A05], [], SEL, "TypeScript"),
    "CWE-078/CommandInjection": ("inyeccion_comandos", [A05], [], SEL, ""),
    "CWE-078/UnsafeShellCommandConstruction": ("inyeccion_comandos", [A05], [], SEL, ""),
    "CWE-079/ReflectedXss": ("xss", [A05], [], SEL, ""),
    "CWE-079/StoredXss": ("xss", [A05], [], SEL, ""),
    "CWE-094/CodeInjection": ("inyeccion_codigo", [A05], [], SEL, ""),
    "CWE-347": ("jwt_sin_verificar", [A07], [API2], SEL, "jwt sin clave de verificación"),
    "CWE-798": ("credenciales_en_codigo", [A07], [API2], SEL, ""),
}

# ---- Bandit: archivo de examples/ -> (tema, owasp2025, api2023, estado, etiqueta) --------------------
BANDIT = {
    "crypto-md5.py": ("cripto_debil", [A04], [], SEL, "vulnerable"),
    "hashlib_new_insecure_functions.py": ("cripto_debil", [A04], [], SEL, "vulnerable"),
    "weak_cryptographic_key_sizes.py": ("cripto_debil", [A04], [], SEL, "vulnerable"),
    "ciphers.py": ("cripto_debil", [A04], [], SEL, "vulnerable"),
    "cipher-modes.py": ("cripto_debil", [A04], [], SEL, "vulnerable"),
    "pycrypto.py": ("cripto_debil", [A04], [], SEL, "vulnerable"),
    "random_module.py": ("aleatoriedad_insegura", [A04], [], SEL, "vulnerable"),
    "hardcoded-passwords.py": ("credenciales_en_codigo", [A07], [API2], SEL, "vulnerable"),
    "flask_debug.py": ("debug_activo", [A02], [API8], SEL, "vulnerable"),
    "sql_statements.py": ("inyeccion_sql", [A05], [], SEL, "vulnerable"),
    "sql_multiline_statements.py": ("inyeccion_sql", [A05], [], SEL, "vulnerable"),
    "django_sql_injection_extra.py": ("inyeccion_sql", [A05], [], SEL, "vulnerable"),
    "django_sql_injection_raw.py": ("inyeccion_sql", [A05], [], SEL, "vulnerable"),
    "os_system.py": ("inyeccion_comandos", [A05], [], SEL, "vulnerable"),
    "subprocess_shell.py": ("inyeccion_comandos", [A05], [], SEL, "vulnerable"),
    "popen_wrappers.py": ("inyeccion_comandos", [A05], [], SEL, "vulnerable"),
    "os-popen.py": ("inyeccion_comandos", [A05], [], SEL, "vulnerable"),
    "os-exec.py": ("inyeccion_comandos", [A05], [], SEL, "vulnerable"),
    "eval.py": ("inyeccion_codigo", [A05], [], SEL, "vulnerable"),
    "exec.py": ("inyeccion_codigo", [A05], [], SEL, "vulnerable"),
    "jinja2_templating.py": ("xss", [A05], [], SEL, "vulnerable"),
    "mako_templating.py": ("xss", [A05], [], SEL, "vulnerable"),
    "mark_safe_insecure.py": ("xss", [A05], [], SEL, "vulnerable"),
    "markupsafe_markup_xss.py": ("xss", [A05], [], SEL, "vulnerable"),
    "mark_safe_secure.py": ("xss", [A05], [], SEL, "seguro"),
    # Categorías NO evaluadas que quedan de reserva (Excel: A08 y A10 son «reemplazo»).
    "pickle_deserialize.py": ("deserializacion", [], [], RES, "vulnerable"),
    "marshal_deserialize.py": ("deserializacion", [], [], RES, "vulnerable"),
    "yaml_load.py": ("deserializacion", [], [], RES, "vulnerable"),
    "dill.py": ("deserializacion", [], [], RES, "vulnerable"),
    "jsonpickle.py": ("deserializacion", [], [], RES, "vulnerable"),
    "try_except_pass.py": ("excepciones_silenciadas", [], [], RES, "vulnerable"),
    "try_except_continue.py": ("excepciones_silenciadas", [], [], RES, "vulnerable"),
}
# okay.py es un print() sin contenido: no sirve como ejemplo seguro y se descarta a propósito.

# ---- KICS: consulta -> (tema, owasp2025, api2023, estado) ------------------------------------------
KICS = {
    "dockerfile": {
        "last_user_is_root": ("contenedor_inseguro", [A02], [API8], SEL),
        "missing_user_instruction": ("contenedor_inseguro", [A02], [API8], SEL),
        "run_using_sudo": ("contenedor_inseguro", [A02], [API8], SEL),
        "exposing_port_22": ("contenedor_inseguro", [A02], [API8], SEL),
    },
    "dockerCompose": {
        "privileged_containers_enabled": ("contenedor_inseguro", [A02], [API8], SEL),
        "docker_socket_mounted_in_container": ("contenedor_inseguro", [A02], [API8], SEL),
        "container_capabilities_unrestricted": ("contenedor_inseguro", [A02], [API8], SEL),
        "volume_has_sensitive_host_directory": ("contenedor_inseguro", [A02], [API8], SEL),
        "shared_host_network_namespace": ("contenedor_inseguro", [A02], [API8], SEL),
        "shared_host_ipc_namespace": ("contenedor_inseguro", [A02], [API8], SEL),
        "host_namespace_is_shared": ("contenedor_inseguro", [A02], [API8], SEL),
    },
    # OpenAPI no está en el Excel del equipo: queda OPCIONAL hasta que el equipo decida.
    "openAPI": {
        **{q: ("openapi_sin_autenticacion", [A07], [API2], OPC) for q in (
            "global_security_field_undefined", "security_field_undefined", "security_operation_field_undefined",
            "no_global_and_operation_security_defined", "security_definitions_undefined_or_empty",
            "security_scheme_undefined")},
        **{q: ("openapi_autenticacion_basica", [A07], [API2], OPC) for q in (
            "security_scheme_using_http_basic", "security_definitions_using_basic_auth", "operation_using_basic_auth",
            "global_security_scheme_using_basic_authentication", "cleartext_credentials_with_basic_auth_for_operation")},
        **{q: ("openapi_sin_https", [A02], [API8], OPC) for q in (
            "global_server_uses_http", "path_server_uses_http", "global_schemes_uses_http", "path_scheme_accepts_http")},
    },
}
KICS_LENGUAJE = {"dockerfile": "dockerfile", "dockerCompose": "docker-compose", "openAPI": "openapi"}

# ---- VAmPI: el comentario de cada «if vuln:» dice qué fallo es ---------------------------------------
VAMPI_TEMAS = [
    ("Password Enumeration", ("enumeracion_usuarios", [A07], [API2], SEL)),
    ("SQLi Injection", ("inyeccion_sql", [A05], [], SEL)),
    ("define if she/he wants to be an admin", ("asignacion_masiva", [], [API3], SEL)),
    ("Broken Object Level Authorization", ("bola", [], [], "excluido")),         # API1: no evaluada
    ("Regex DoS", ("regex_dos", [], [], "excluido")),                              # API4: no evaluada
    ("Unauthorized update of password", ("autorizacion_otro_usuario", [], [], "excluido")),  # API1/API5: no evaluadas
]


def fila(**kw):
    base = dict(fuente="", commit="", licencia="", ruta="", linea="", lenguaje="", tema="", owasp2025="", api2023="",
                etiqueta_origen="", metodo_etiqueta="", marcas_vulnerable=0, marcas_seguro=0, comentarios_con_etiqueta=0,
                lineas=0, estado="", nota="")
    base.update(kw)
    return base


def meta(fuente):
    _, commit, _, lic = FUENTES[fuente]
    return dict(fuente=fuente, commit=commit[:10], licencia=lic)


def leer(p):
    return p.read_text(encoding="utf-8", errors="replace")


def codeql(base, lang, tabla, filas, rutas_ign):
    raiz = base / ("python/ql/test/query-tests/Security" if lang == "python"
                   else "javascript/ql/test/query-tests/Security")
    for sub, (tema, o, a, estado, nota) in tabla.items():
        carpeta = raiz / sub
        if not carpeta.is_dir():
            rutas_ign.append(f"codeql: falta {sub}")
            continue
        for p in sorted(carpeta.rglob("*")):
            if not p.is_file() or p.suffix not in EXT_CODIGO or "node_modules" in p.parts:
                continue
            t = leer(p)
            n_alerta = sum(1 for l in t.splitlines() if RE_ALERTA.search(l))
            n_seguro = sum(1 for l in t.splitlines() if RE_SEGURO.search(l))
            etiqueta = ("mixto" if n_alerta and n_seguro else "vulnerable" if n_alerta
                        else "seguro" if n_seguro else "sin_marcas")
            filas.append(fila(**meta("codeql"), ruta=p.relative_to(base).as_posix(), lenguaje=EXT_CODIGO[p.suffix],
                              tema=tema, owasp2025=";".join(o), api2023=";".join(a), etiqueta_origen=etiqueta,
                              metodo_etiqueta="marcas_en_comentarios", marcas_vulnerable=n_alerta, marcas_seguro=n_seguro,
                              comentarios_con_etiqueta=n_alerta + n_seguro, lineas=len(t.splitlines()),
                              estado=estado, nota=nota))


def bandit(base, filas):
    carpeta = base / "examples"
    for nombre, (tema, o, a, estado, etiqueta) in BANDIT.items():
        p = carpeta / nombre
        if not p.is_file():
            continue
        t = leer(p)
        delat = sum(1 for l in t.splitlines() if RE_DELATOR_BANDIT.search(l))
        filas.append(fila(**meta("bandit"), ruta=p.relative_to(base).as_posix(), lenguaje="python", tema=tema,
                          owasp2025=";".join(o), api2023=";".join(a), etiqueta_origen=etiqueta,
                          metodo_etiqueta="nombre_de_archivo", marcas_vulnerable=1 if etiqueta == "vulnerable" else 0,
                          marcas_seguro=1 if etiqueta == "seguro" else 0, comentarios_con_etiqueta=delat,
                          lineas=len(t.splitlines()), estado=estado,
                          nota="el archivo mezcla líneas vulnerables y neutras; separar en A4"))


def kics(base, filas):
    for tec, consultas in KICS.items():
        raiz = base / "assets" / "queries" / tec
        for carpeta in sorted(raiz.rglob("test")):
            consulta = carpeta.parent.name
            if consulta not in consultas:
                continue
            tema, o, a, estado = consultas[consulta]
            for p in sorted(carpeta.iterdir()):
                if not p.is_file() or p.name.endswith("expected_result.json"):
                    continue
                if p.name.startswith("positive"):
                    etiqueta = "vulnerable"
                elif p.name.startswith("negative"):
                    etiqueta = "seguro"
                else:
                    continue
                t = leer(p)
                filas.append(fila(**meta("kics"), ruta=p.relative_to(base).as_posix(), lenguaje=KICS_LENGUAJE[tec],
                                  tema=tema, owasp2025=";".join(o), api2023=";".join(a), etiqueta_origen=etiqueta,
                                  metodo_etiqueta="positive/negative", marcas_vulnerable=int(etiqueta == "vulnerable"),
                                  marcas_seguro=int(etiqueta == "seguro"), lineas=len(t.splitlines()), estado=estado,
                                  nota=f"consulta {consulta}"))


def vampi(base, filas):
    arch = list((base / "api_views").glob("*.py")) + [base / "models" / "user_model.py"]
    for p in sorted(arch):
        for n, linea in enumerate(leer(p).splitlines(), 1):
            if re.match(r"\s*(?:el)?if vuln\b", linea) and "#" in linea:
                comentario = linea.split("#", 1)[1].strip()
                for clave, (tema, o, a, estado) in VAMPI_TEMAS:
                    if clave in comentario:
                        filas.append(fila(**meta("vampi"), ruta=p.relative_to(base).as_posix(), linea=n,
                                          lenguaje="python", tema=tema, owasp2025=";".join(o), api2023=";".join(a),
                                          etiqueta_origen="par", metodo_etiqueta="rama_if_vuln/else",
                                          marcas_vulnerable=1, marcas_seguro=1, estado=estado,
                                          nota=f"par vulnerable/seguro en la misma función: «{comentario[:60]}»"))
    # Puntos sueltos (no son pares): se leyeron a mano.
    for nombre, patron, tema, o, a in [("app.py", r"debug\s*=\s*True", "debug_activo", [A02], [API8]),
                                       ("config.py", r"SECRET_KEY'\]\s*=\s*'random'", "credenciales_en_codigo", [A07], [API2])]:
        p = base / nombre
        for n, linea in enumerate(leer(p).splitlines(), 1):
            if re.search(patron, linea):
                filas.append(fila(**meta("vampi"), ruta=nombre, linea=n, lenguaje="python", tema=tema,
                                  owasp2025=";".join(o), api2023=";".join(a), etiqueta_origen="vulnerable",
                                  metodo_etiqueta="lectura_manual", marcas_vulnerable=1, estado=SEL,
                                  nota="punto suelto, sin versión corregida"))


def resumen(df):
    sel = df[df.estado == SEL].copy()
    print("\n=== Candidatos por estado y fuente (filas = archivos o puntos de VAmPI) ===")
    print(df.groupby(["estado", "fuente"]).size().unstack(fill_value=0).to_string())
    sel["categorias"] = (sel.owasp2025.fillna("") + ";" + sel.api2023.fillna("")).str.strip(";").str.split(";")
    ex = sel.explode("categorias")
    ex = ex[ex.categorias.notna() & (ex.categorias != "")]
    ex["lengua"] = ex.lenguaje.replace({"typescript": "javascript"})
    print("\n=== Cota superior de fragmentos por categoría y lenguaje (marcas; SOLO estado=seleccionado) ===")
    print("    V = vulnerables, S = seguros. TypeScript se suma a JavaScript. Un fragmento puede contar en 2 categorías.")
    tabla = ex.groupby(["categorias", "lengua"]).agg(V=("marcas_vulnerable", "sum"), S=("marcas_seguro", "sum"),
                                                     archivos=("ruta", "count"))
    print(tabla.to_string())
    print("\n=== Totales (estado=seleccionado) ===")
    print(f"vulnerables ≈ {int(sel.marcas_vulnerable.sum())}   seguros ≈ {int(sel.marcas_seguro.sum())}   "
          f"(meta del PDF: ≥500 registros y ≥100 no vulnerables, de FRAGMENTOS distintos)")
    print(f"comentarios que delatan la etiqueta: {int(sel.comentarios_con_etiqueta.sum())} líneas en "
          f"{int((sel.comentarios_con_etiqueta > 0).sum())} archivos (quitarlos antes de entrenar)")


def main():
    filas, ign = [], []
    for nombre in FUENTES:
        if not (EXT / nombre).is_dir():
            print(f"Falta data/external/{nombre}. Ejecuta: python scripts/descargar_fuentes.py", file=sys.stderr)
            return 1
    codeql(EXT / "codeql", "python", CODEQL_PY, filas, ign)
    codeql(EXT / "codeql", "javascript", CODEQL_JS, filas, ign)
    bandit(EXT / "bandit", filas)
    kics(EXT / "kics", filas)
    vampi(EXT / "vampi", filas)
    df = pd.DataFrame(filas)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SALIDA, index=False, encoding="utf-8")
    print(f"Escrito {SALIDA.relative_to(RAIZ)}: {len(df)} filas")
    for m in ign:
        print("AVISO:", m)
    resumen(df)
    return 0


if __name__ == "__main__":
    sys.exit(main())
