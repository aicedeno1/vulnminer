#!/usr/bin/env python3
"""A6 · Diccionario de datos de data/processed/dataset_v0.csv

Las DEFINICIONES de abajo son la fuente de verdad. El script:
  1. comprueba que las columnas del CSV son exactamente las documentadas (mismo orden) y que los valores observados
     están dentro de los permitidos; si no, sale con código 1 (y tests/test_diccionario.py falla);
  2. calcula las cifras observadas (vacíos, valores distintos, mínimos, máximos, frecuencias);
  3. escribe docs/datos/diccionario_datos.md (para leer) y docs/datos/diccionario_datos.csv (para cargar en código).

Uso:  python scripts/generar_diccionario_datos.py
"""
import re
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
CSV = RAIZ / "data" / "processed" / "dataset_v0.csv"
DESCARTES = RAIZ / "data" / "processed" / "dataset_v0_descartes.csv"
DUDOSOS = RAIZ / "data" / "processed" / "dataset_v0_dudosos.csv"
TABLA_CWE = RAIZ / "docs" / "owasp" / "tabla_cwe_owasp.csv"
SALIDA_MD = RAIZ / "docs" / "datos" / "diccionario_datos.md"
SALIDA_CSV = RAIZ / "docs" / "datos" / "diccionario_datos.csv"

# Roles y uso en el modelo (cómo se debe tratar cada columna al entrenar).
ENTRADA, AUX, OBJETIVO = "entrada", "entrada auxiliar", "objetivo"
NO_ENTRADA = "NO usar como entrada"
USO = {
    ENTRADA: "Es el texto que ve el modelo.",
    AUX: "Existe también al escanear un proyecto nuevo, pero hay que comprobar que no sea un atajo.",
    OBJETIVO: "Lo que el modelo debe predecir.",
    NO_ENTRADA: "No usarla como entrada del modelo (el motivo depende del rol, ver la tabla).",
}
MOTIVO_ROL = {  # por qué una columna NO debe entrar al modelo
    "identificador": "Sirve para seguir el registro; no dice nada del código.",
    "procedencia": "No existe para código nuevo y está ligada a la etiqueta (qué repositorio y qué archivo lo aportó).",
    "partición": "Solo sirve para repartir en entrenamiento, validación y prueba.",
    "etiqueta": "Describe el patrón vulnerable o su CWE: equivale a la etiqueta. Usarla como entrada es hacer trampa.",
    "calidad": "Dice cómo se obtuvo la etiqueta; no existe para código nuevo.",
}

# columna: dict(tipo, rol, uso, valores (lista de permitidos o None), formato, descripcion, origen)
D = {}


def col(nombre, tipo, rol, uso, descripcion, origen, formato="", valores=None):
    D[nombre] = dict(tipo=tipo, rol=rol, uso=uso, descripcion=descripcion, origen=origen, formato=formato, valores=valores)


col("id", "texto", "identificador", NO_ENTRADA,
    "Identificador del registro. **Se reasigna en cada construcción del dataset**: no es estable entre versiones; "
    "para seguir un fragmento entre versiones usar `hash_codigo`.",
    "scripts/construir_dataset_v0.py", "`<fuente>-<5 cifras>`, p. ej. `codeql-00301`")
col("fuente", "texto", "procedencia", NO_ENTRADA,
    "Proyecto público del que sale el fragmento. Está muy ligada a la etiqueta (p. ej. KICS solo aporta Dockerfile y compose).",
    "scripts/descargar_fuentes.py", "uno de los valores permitidos", ["bandit", "codeql", "kics", "vampi"])
col("url_fuente", "texto", "procedencia", NO_ENTRADA, "Dirección del repositorio de la fuente, para citar el fragmento.",
    "scripts/descargar_fuentes.py", "URL de GitHub sin `.git`")
col("commit", "texto", "procedencia", NO_ENTRADA,
    "Commit exacto del repositorio del que se leyó el fragmento (los cuatro están fijados para que la descarga sea reproducible).",
    "scripts/descargar_fuentes.py", "10 primeros caracteres hexadecimales")
col("licencia", "texto", "procedencia", NO_ENTRADA,
    "Licencia del repositorio de origen, leída en su archivo `LICENSE`. Obliga a citar la fuente al redistribuir.",
    "LICENSE de cada repositorio", "identificador SPDX", ["MIT", "Apache-2.0"])
col("tipo_origen", "texto", "procedencia", NO_ENTRADA,
    "Naturaleza del código. **Ningún fragmento es código de producción real**: son casos de prueba de herramientas de análisis "
    "(CodeQL, KICS, Bandit) o una aplicación vulnerable a propósito (VAmPI).",
    "scripts/construir_dataset_v0.py", "uno de los valores permitidos", ["caso_de_prueba_de_herramienta", "app_vulnerable_didactica"])
col("ruta_original", "texto", "procedencia", NO_ENTRADA,
    "Ruta del archivo dentro del repositorio de la fuente, con `/`. Solo es única junto con `fuente`: dos fuentes pueden repetir ruta.",
    "data/raw/inventario_a3.csv", "ruta relativa a la raíz del repositorio de la fuente")
col("linea_inicio", "entero", "procedencia", NO_ENTRADA,
    "Primera línea del fragmento en el archivo original (base 1). En los pares de VAmPI (`par_id`) es la primera línea de la función completa.",
    "src/vulnminer/fragmentos.py", "≥ 1")
col("linea_fin", "entero", "procedencia", NO_ENTRADA,
    "Última línea del fragmento en el archivo original. En fragmentos unidos (`metodo_etiqueta` termina en `|fusionado`) es la última del "
    "último bloque unido, así que el rango puede incluir líneas que no están en `codigo`.",
    "src/vulnminer/fragmentos.py", "≥ `linea_inicio`")
col("proyecto_origen", "texto", "partición", NO_ENTRADA,
    "Proyecto de origen, para separar entrenamiento y prueba por proyecto. **En v0 coincide con `fuente`**; la tarea A9 lo refinará.",
    "scripts/construir_dataset_v0.py", "igual que `fuente` en v0", ["bandit", "codeql", "kics", "vampi"])
col("grupo_particion", "texto", "partición", NO_ENTRADA,
    "Clave de agrupación de la partición: `<fuente>:<ruta_original>`. Todos los fragmentos de un mismo archivo van a la misma partición "
    "para que no se repartan entre entrenamiento y prueba.",
    "scripts/construir_dataset_v0.py", "`<fuente>:<ruta_original>`")
col("particion_v0", "texto", "partición", NO_ENTRADA,
    "Partición **provisional** (70/15/15 aproximado, por archivo y repartiendo cada categoría). La definitiva y la revisión de "
    "casi-duplicados son A9. Semilla elegida entre 300 por reparto de tamaño, de clases y de categorías.",
    "scripts/construir_dataset_v0.py", "uno de los valores permitidos", ["train", "val", "test"])
col("lenguaje", "texto", "entrada", AUX,
    "Lenguaje o tipo de archivo. TypeScript está aparte de JavaScript (conviene tratarlo como la misma familia). Al escanear un proyecto "
    "nuevo se conoce por la extensión del archivo.",
    "extensión del archivo", "uno de los valores permitidos", ["python", "javascript", "typescript", "dockerfile", "docker-compose"])
col("vulnerable", "entero (0/1)", "etiqueta", OBJETIVO,
    "**Etiqueta binaria.** 1 = el fragmento contiene el patrón vulnerable; 0 = no (suele ser la versión corregida del mismo patrón).",
    "marcas de la fuente, `positive/negative` de KICS o rama `if vuln` de VAmPI (ver `metodo_etiqueta`)", "0 o 1", [0, 1])
col("tema", "texto", "etiqueta", NO_ENTRADA,
    "Patrón de seguridad que ilustra el fragmento, sea en su versión vulnerable o en la segura (15 temas, ver el catálogo). "
    "Equivale a la etiqueta: **no usar como entrada**.",
    "data/raw/inventario_a3.csv", "uno de los 15 temas del catálogo")
col("cwe", "texto", "etiqueta", NO_ENTRADA,
    "Debilidad(es) CWE del tema, con el formato `CWE-<n>`; si son varias, separadas por `;` (p. ej. `CWE-215;CWE-489`). Equivale a la etiqueta.",
    "carpeta de CodeQL, `metadata.json` de KICS o propuesta de A5 (ver `cwe_origen`)", "`CWE-<n>[;CWE-<m>]`")
col("cwe_origen", "texto", "etiqueta", NO_ENTRADA,
    "De dónde sale `cwe`: `fuente` si lo trae el repositorio (CodeQL, KICS) o `propuesto_a5` si lo propone la tabla de A5 "
    "(Bandit y VAmPI no lo traen).",
    "scripts/construir_dataset_v0.py", "uno de los valores permitidos", ["fuente", "propuesto_a5"])
col("owasp_2025", "texto", "etiqueta", OBJETIVO,
    "Categoría OWASP Top 10:2025. **Parte multietiqueta del objetivo** junto con `api_2023`. **Vacío = ninguna**: todo fragmento no "
    "vulnerable y el de asignación masiva (solo API3). Las categorías son las que asignó el equipo; no todas están respaldadas por un "
    "CWE (ver `docs/owasp/cwe_owasp.md`). Hoy ninguna fila lleva más de un código en esta columna.",
    "pestaña «Categorías» del Excel del equipo", "`A0n:2025` o vacío", ["", "A01:2025", "A02:2025", "A04:2025", "A05:2025", "A07:2025"])
col("api_2023", "texto", "etiqueta", OBJETIVO,
    "Categoría OWASP API Security Top 10:2023. Segunda parte del objetivo multietiqueta. **Vacío = ninguna.** Un fragmento puede llevar "
    "una categoría en cada estándar (p. ej. `A01:2025` y `API7:2023` en SSRF).",
    "pestaña «Categorías» del Excel del equipo", "`APIn:2023` o vacío", ["", "API2:2023", "API3:2023", "API7:2023", "API8:2023"])
col("confianza_etiqueta", "texto", "calidad", NO_ENTRADA,
    "Fiabilidad de la etiqueta. En `dataset_v0.csv` solo hay `alta`; `media` aparece únicamente en `dataset_v0_dudosos.csv`.",
    "scripts/construir_dataset_v0.py", "`alta` o `media`", ["alta", "media"])
col("metodo_etiqueta", "texto", "calidad", NO_ENTRADA,
    "Cómo se decidió `vulnerable`: `marca_en_comentario` (marca de CodeQL o Bandit dentro del fragmento), `positive/negative` (nombre del "
    "archivo de prueba de KICS), `rama_if_vuln` (versión vulnerable de una función de VAmPI), `lectura_manual` (punto de VAmPI verificado "
    "leyendo el código). El sufijo `|fusionado` indica que se unieron fragmentos muy cortos del mismo archivo. Solo en "
    "`dataset_v0_dudosos.csv` aparecen además `sin_alerta_en_archivo_con_marcas` (sin marca dentro de un archivo de CodeQL que sí las tiene), "
    "`archivo_seguro` (archivo seguro de Bandit) y `rama_else` (versión segura de VAmPI).",
    "scripts/construir_dataset_v0.py", "método, con `|fusionado` opcional",
    ["marca_en_comentario", "marca_en_comentario|fusionado", "positive/negative", "rama_if_vuln", "lectura_manual",
     "sin_alerta_en_archivo_con_marcas", "archivo_seguro", "rama_else"])
col("par_id", "texto", "calidad", NO_ENTRADA,
    "Une la versión vulnerable y la segura de una misma función de VAmPI. **Vacío salvo en esos pares**; la versión segura está en "
    "`dataset_v0_dudosos.csv`.",
    "scripts/construir_dataset_v0.py", "`vampi:<ruta>#L<línea>` o vacío")
col("n_lineas", "entero", "entrada", AUX,
    "Líneas no vacías de `codigo` (ya sin comentarios). No es `linea_fin - linea_inicio + 1`.",
    "calculado sobre `codigo`", "entre 2 y 60")
col("hash_codigo", "texto", "identificador", NO_ENTRADA,
    "Huella del código: SHA-1 truncado a 16 caracteres, calculado sobre `codigo` con todos los espacios y saltos de línea reducidos a un "
    "espacio. **Único en el dataset** (los duplicados exactos se descartaron) y estable entre versiones: es la clave para seguir un fragmento. "
    "No es un uso de seguridad.",
    "scripts/construir_dataset_v0.py", "16 caracteres hexadecimales")
col("nombre_delata_etiqueta", "entero (0/1)", "calidad", NO_ENTRADA,
    "1 si `codigo` contiene un identificador que empieza por `bad`, `good`, `vuln` o `vulnerable` (sin distinguir mayúsculas): el nombre "
    "regala la etiqueta. Solo se marca; no se modifica el código (lo hará A12).",
    "scripts/construir_dataset_v0.py", "0 o 1", [0, 1])
col("codigo", "texto (varias líneas)", "entrada", ENTRADA,
    "**Fragmento de código, sin comentarios ni líneas vacías.** Los comentarios se quitan porque en las fuentes la etiqueta viaja escrita en ellos "
    "(`# $ Alert`, `# GOOD`, `# bad`). Una función o método, o un grupo de sentencias sin línea en blanco entre ellas (≤ 60 líneas); los "
    "Dockerfile y docker-compose son un fragmento entero.",
    "src/vulnminer/fragmentos.py", "UTF-8, saltos de línea `\\n` dentro del campo")

TEMAS = {  # tema: qué ilustra
    "path_traversal": "Ruta de archivo construida con datos del usuario sin normalizar ni limitar al directorio base (`open(BASE + nombre)`); incluye extraer tar/zip con rutas relativas.",
    "ssrf": "La petición HTTP del servidor usa una URL o un host controlado por el usuario (`requests.get(request.args['url'])`, `axios.get(req.query.url)`).",
    "cors_abierto": "Política CORS permisiva: `*`, `origin: true`, origen reflejado o controlado por el usuario.",
    "debug_activo": "Aplicación lanzada en modo depuración (`app.run(debug=True)`).",
    "contenedor_inseguro": "Dockerfile o docker-compose inseguros: sin `USER` o con root al final, `sudo`, puerto 22, contenedor privilegiado, socket de Docker montado, capacidades sin restringir, volúmenes sensibles o espacios de nombres del host compartidos.",
    "cripto_debil": "Algoritmo, tamaño de clave o protocolo débil o roto (MD5, SHA-1, DES, claves cortas, SSL/TLS antiguos).",
    "aleatoriedad_insegura": "Valor sensible generado con un generador no criptográfico (`Math.random()`, `random`).",
    "inyeccion_sql": "Consulta SQL armada concatenando o formateando datos externos en vez de usar parámetros.",
    "inyeccion_comandos": "Datos externos llegan a una orden del sistema (`os.system`, `child_process.exec`, `subprocess` con shell).",
    "inyeccion_codigo": "Datos externos se evalúan como código (`eval`, `exec`, `new Function`, plantillas de código).",
    "xss": "Datos externos se escriben en HTML sin escapar (`res.send(req.params.x)`, plantillas sin escape).",
    "credenciales_en_codigo": "Contraseñas, tokens o claves escritos en el código fuente (`password = '…'`, `SECRET_KEY = 'random'`).",
    "jwt_sin_verificar": "Token JWT aceptado sin verificar la firma (clave vacía o indefinida, algoritmo `none`).",
    "enumeracion_usuarios": "Respuestas distintas revelan si un usuario existe o si solo la contraseña es la incorrecta.",
    "asignacion_masiva": "Los campos de la petición se asignan directamente al modelo y permiten fijar atributos no permitidos (p. ej. `admin`).",
}

MOTIVOS_DESCARTE = {
    "sin_marca": "Fragmento de Bandit sin marca `bad`/`okay`: no se sabe si es vulnerable.",
    "muy_corto": "Menos de 2 líneas de código una vez quitados los comentarios.",
    "archivo_sin_marcas": "Fragmento de un archivo de CodeQL que no tiene ninguna marca (puede ser código auxiliar).",
    "ambiguo_marca_especial": "Marca `MISSING` o `SPURIOUS`, o un comentario que reconoce un falso negativo o positivo de la herramienta.",
    "duplicado_exacto": "Mismo código (ignorando espacios) que otro fragmento ya presente.",
    "mixto_no_separable": "Marcas de alerta y de seguro juntas que no se separan por líneas en blanco.",
    "mismo_codigo_con_etiquetas_distintas": "Mismo código con etiquetas contradictorias: se quitan todos.",
    "igual_a_un_fragmento_de_confianza_alta": "Fragmento dudoso idéntico a uno fiable.",
    "archivo_largo": "Archivo de configuración de más de 80 líneas.",
    "vampi_no_soportado": "Rama `if vuln` de VAmPI que no se pudo reescribir como par.",
}


def esc(t):
    return str(t).replace("|", "\\|")


def leer(ruta):
    return pd.read_csv(ruta, keep_default_na=False)


def verificar(df, D=D, temas=TEMAS):
    """Devuelve la lista de problemas entre el CSV y las definiciones (vacía si todo coincide).
    `D` y `temas` por defecto son los de v0; generar_diccionario_datos_v1.py pasa los suyos."""
    problemas = []
    if list(df.columns) != list(D):
        faltan = [c for c in D if c not in df.columns]
        sobran = [c for c in df.columns if c not in D]
        problemas.append(f"columnas distintas: sin documentar {sobran}; documentadas pero ausentes {faltan}"
                         if (faltan or sobran) else "las columnas coinciden pero el orden es distinto")
    for nombre, d in D.items():
        if nombre not in df.columns:
            continue
        if d["valores"] is not None:
            vistos = set(df[nombre].unique())
            fuera = vistos - set(d["valores"])
            if fuera:
                problemas.append(f"`{nombre}` tiene valores no documentados: {sorted(map(str, fuera))}")
        if d["tipo"].startswith("entero"):
            s = df[nombre].astype(str)
            vacio_permitido = "vacío" in d["tipo"]  # p. ej. «entero o vacío» (líneas que la fuente no da)
            if not s[s != ""].str.fullmatch(r"\d+").all() or (not vacio_permitido and (s == "").any()):
                problemas.append(f"`{nombre}` debería ser entero")
    if "tema" in df.columns and set(df.tema) - set(temas):
        problemas.append(f"temas sin describir: {sorted(set(df.tema) - set(temas))}")
    return problemas


def observado(df, nombre, D=D):
    s = df[nombre]
    vacios = int((s.astype(str) == "").sum())
    partes = [f"{len(s) - vacios} con valor, {vacios} vacíos", f"{s.nunique()} distintos"]
    d = D[nombre]
    if pd.api.types.is_integer_dtype(s):
        partes.append(f"mín {int(s.min())}, máx {int(s.max())}")
    elif d["tipo"].startswith("entero"):
        n = pd.to_numeric(s[s.astype(str) != ""])
        partes.append(f"mín {int(n.min())}, máx {int(n.max())}")
    elif d["valores"] is not None or s.nunique() <= 8:
        partes.append("frecuencias: " + ", ".join(f"`{v or '(vacío)'}` {n}" for v, n in s.value_counts().items()))
    elif nombre == "codigo":
        partes.append(f"longitud máx {int(s.str.len().max())} caracteres")
    return "; ".join(partes)


def catalogo_temas(df, temas=TEMAS):
    filas = []
    for tema, texto in temas.items():
        x = df[df.tema == tema]
        if x.empty:
            continue
        v = x[x.vulnerable == 1]
        cats = sorted(set(";".join(v.owasp_2025.tolist() + v.api_2023.tolist()).split(";")) - {""})
        filas.append((tema, texto, "; ".join(sorted({c for s in x.cwe for c in s.split(";")}, key=lambda z: int(z.split("-")[1]))),
                      ", ".join(cats), len(v), len(x) - len(v), ", ".join(sorted(x.lenguaje.unique()))))
    return filas


CATEGORIAS_V0 = ["A01:2025", "A02:2025", "A04:2025", "A05:2025", "A07:2025", "API2:2023", "API3:2023", "API7:2023", "API8:2023"]


def catalogo_categorias(df, codigos=CATEGORIAS_V0):
    nombres = {}
    if TABLA_CWE.exists():
        t = leer(TABLA_CWE).drop_duplicates("categoria")
        nombres = {r.categoria: (r.categoria_nombre_es, r.categoria_nombre_en) for r in t.itertuples()}
    v = df[df.vulnerable == 1]
    filas = []
    for c in codigos:
        n = int(((v.owasp_2025 == c) | (v.api_2023 == c)).sum())
        es, en = nombres.get(c, ("", ""))
        filas.append((c, es, en, n))
    return filas


def escribir(df):
    n = len(df)
    L = []
    a = L.append
    a("# Diccionario de datos · `dataset_v0.csv` (tarea A6)\n")
    a("Describe cada columna de `data/processed/dataset_v0.csv`, los valores que puede tomar y cómo debe tratarse al modelar. "
      "**Se genera con `python scripts/generar_diccionario_datos.py`** y ese script falla si el CSV y este diccionario dejan de coincidir "
      f"(también `tests/test_diccionario.py`). Cifras observadas en la versión actual: **{n} filas × {df.shape[1]} columnas**.\n")
    a("## Cómo leer el CSV\n")
    a("- UTF-8, separador coma, comillas dobles. **`codigo` tiene saltos de línea dentro del campo** (todas las filas): usar un lector de CSV, no `split('\\n')`.")
    a("- Leer con `pd.read_csv(ruta, keep_default_na=False)`: así los vacíos significativos de `owasp_2025`, `api_2023` y `par_id` quedan como cadena vacía y "
      "no como `NaN`, y un fragmento cuyo texto fuera `NA` o `None` no se convierte en nulo.")
    a("- Un registro = un fragmento de código (acuerdo E2). La unidad de la etiqueta es el fragmento, no el archivo.\n")
    L += columnas_md(df)
    a("## Catálogo de temas (`tema`)\n")
    a("Cada tema debería verse en su versión vulnerable (`vulnerable = 1`) y en su versión segura (`vulnerable = 0`). **Los que tienen 0 en «No vulnerables» "
      "todavía no tienen versión segura** (faltan casos controlados). Un fragmento seguro no lleva categorías.\n")
    a("| Tema | Qué ilustra | CWE | Categorías (equipo) | Vulnerables | No vulnerables | Lenguajes |\n|---|---|---|---|---|---|---|")
    for f in catalogo_temas(df):
        a("| `{}` | {} | {} | {} | {} | {} | {} |".format(*[esc(x) for x in f]))
    a("")
    a("Las categorías de cada tema son las que acordó el equipo; cuáles respalda un CWE oficial y cuáles son criterio del equipo está en `docs/owasp/cwe_owasp.md`.\n")
    a("## Catálogo de categorías OWASP en el dataset\n")
    a("| Código | Nombre (PDF) | Nombre oficial | Fragmentos vulnerables |\n|---|---|---|---|")
    for f in catalogo_categorias(df):
        a("| `{}` | {} | {} | {} |".format(*[esc(x) for x in f]))
    a("")
    a("Las otras 11 categorías de los dos estándares **no están evaluadas**: no hay fragmentos suficientes ni mecanismo de detección (ver `docs/owasp/tabla_cwe_owasp.csv`, columna `estado_equipo`).\n")
    a("## Archivos relacionados\n")
    if DUDOSOS.exists():
        du = leer(DUDOSOS)
        solo_seguros = "todos con `vulnerable = 0`" if (du.vulnerable == 0).all() else "con `vulnerable` variable"
        a(f"- `dataset_v0_dudosos.csv` ({len(du)} filas): **mismo esquema** que este. Son fragmentos de confianza `{'/'.join(sorted(du.confianza_etiqueta.unique()))}` "
          f"({solo_seguros}) y su `id` empieza por `dudoso-`. No usar sin revisar.")
    if DESCARTES.exists():
        de = leer(DESCARTES)
        a(f"- `dataset_v0_descartes.csv` ({len(de)} filas): registro de auditoría de lo descartado. Columnas: `fuente`, `ruta_original`, "
          "`linea_inicio` (misma definición que arriba) y `motivo`:\n")
        a("| Motivo | Significado | Filas |\n|---|---|---|")
        cuentas = de.motivo.value_counts()
        for m, texto in MOTIVOS_DESCARTE.items():
            a(f"| `{m}` | {esc(texto)} | {int(cuentas.get(m, 0))} |")
        raros = sorted(set(cuentas.index) - set(MOTIVOS_DESCARTE))
        if raros:
            a(f"| (sin describir) {', '.join(raros)} | | |")
        a("")
    a("- `data/raw/inventario_a3.csv`: archivo intermedio (un archivo de la fuente por fila, antes de cortar en fragmentos). No forma parte del dataset.\n")
    with open(SALIDA_MD, "w", encoding="utf-8", newline="\n") as f:  # LF en todos los sistemas (como los CSV)
        f.write("\n".join(L))
    escribir_csv(df, SALIDA_CSV)


def columnas_md(df, D=D):
    """Secciones «Resumen por rol» y «Columnas» (comunes a los diccionarios de v0 y v1)."""
    L = []
    a = L.append
    a("## Resumen por rol\n")
    a("| Rol | Columnas | Qué hacer |\n|---|---|---|")
    roles = {}
    for nombre, d in D.items():
        roles.setdefault((d["rol"], d["uso"]), []).append(f"`{nombre}`")
    for (rol, uso), cols in sorted(roles.items(), key=lambda kv: [OBJETIVO, ENTRADA, AUX].index(kv[0][1]) if kv[0][1] in (OBJETIVO, ENTRADA, AUX) else 9):
        etiqueta_rol = f"**{uso}**" if rol == uso else f"{rol} · **{uso}**"
        a(f"| {etiqueta_rol} | {', '.join(cols)} | {esc(MOTIVO_ROL[rol] if uso == NO_ENTRADA else USO[uso])} |")
    a("")
    a("**Regla de oro para Zaith (Z2):** la entrada es `codigo` (y, con cuidado, `lenguaje` y `n_lineas`). `tema`, `cwe` y `fuente` equivalen a la etiqueta "
      "o a la procedencia; si entran al modelo, las métricas saldrán perfectas y no valdrán nada.\n")
    a("## Columnas\n")
    a("| # | Columna | Tipo | Rol | Uso en el modelo |\n|---|---|---|---|---|")
    for i, (nombre, d) in enumerate(D.items(), 1):
        a(f"| {i} | `{nombre}` | {d['tipo']} | {d['rol']} | {d['uso']} |")
    a("")
    for nombre, d in D.items():
        a(f"### `{nombre}`\n")
        a(f"{d['descripcion']}\n")
        a(f"- **Tipo:** {d['tipo']} · **Rol:** {d['rol']} · **Uso en el modelo:** {d['uso']}")
        if d["formato"]:
            a(f"- **Formato / valores:** {d['formato']}")
        if d["valores"] is not None and nombre not in ("metodo_etiqueta",):
            a("- **Valores permitidos:** " + ", ".join(f"`{v if v != '' else '(vacío)'}`" for v in d["valores"]))
        a(f"- **Origen:** {d['origen']}")
        a(f"- **Observado:** {observado(df, nombre, D)}\n")
    return L


def escribir_csv(df, salida, D=D):
    filas = []
    for i, (nombre, d) in enumerate(D.items(), 1):
        filas.append(dict(orden=i, columna=nombre, tipo=d["tipo"], rol=d["rol"], uso_en_modelo=d["uso"], formato=d["formato"],
                          valores_permitidos=";".join("(vacío)" if v == "" else str(v) for v in d["valores"]) if d["valores"] is not None else "",
                          descripcion=re.sub(r"[*`]", "", d["descripcion"]), origen=d["origen"], observado=observado(df, nombre, D)))
    pd.DataFrame(filas).to_csv(salida, index=False, encoding="utf-8", lineterminator="\n")


def main():
    if not CSV.exists():
        print("Falta data/processed/dataset_v0.csv. Ejecuta: python scripts/construir_dataset_v0.py", file=sys.stderr)
        return 1
    df = leer(CSV)
    problemas = verificar(df)
    if problemas:
        print("El diccionario y el CSV no coinciden:")
        for p in problemas:
            print("  -", p)
        return 1
    escribir(df)
    print(f"OK: {len(D)} columnas documentadas y coinciden con el CSV ({len(df)} filas).")
    print(f"Escrito {SALIDA_MD.relative_to(RAIZ)} y {SALIDA_CSV.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
