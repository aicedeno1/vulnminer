#!/usr/bin/env python3
"""A6 · Diccionario de datos de data/processed/dataset_v1.csv

Las DEFINICIONES de abajo son la fuente de verdad. El script:
  1. comprueba que las columnas del CSV son exactamente las documentadas (mismo orden) y que los valores observados
     están dentro de los permitidos; si no, sale con código 1 (y tests/test_diccionario.py falla);
  2. calcula las cifras observadas (vacíos, valores distintos, mínimos, máximos, frecuencias);
  3. escribe docs/datos/diccionario_datos_v1.md (para leer) y docs/datos/diccionario_datos_v1.csv (para cargar en código).

Uso:  python scripts/generar_diccionario_datos_v1.py
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

# Reutilizamos verificar, observado, columnas_md, escribir_csv de generar_diccionario_datos.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generar_diccionario_datos as gd0  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
CSV = RAIZ / "data" / "processed" / "dataset_v1.csv"
RESUMEN_JSON = RAIZ / "data" / "processed" / "dataset_v1_resumen.json"
TABLA_CWE = RAIZ / "docs" / "owasp" / "tabla_cwe_owasp.csv"
SALIDA_MD = RAIZ / "docs" / "datos" / "diccionario_datos_v1.md"
SALIDA_CSV = RAIZ / "docs" / "datos" / "diccionario_datos_v1.csv"

# Roles y uso en el modelo
ENTRADA, AUX, OBJETIVO = "entrada", "entrada auxiliar", "objetivo"
NO_ENTRADA = "NO usar como entrada"
USO = gd0.USO
MOTIVO_ROL = gd0.MOTIVO_ROL

# columna: dict(tipo, rol, uso, valores (lista de permitidos o None), formato, descripcion, origen)
D = {}


def col(nombre, tipo, rol, uso, descripcion, origen, formato="", valores=None):
    D[nombre] = dict(tipo=tipo, rol=rol, uso=uso, descripcion=descripcion, origen=origen, formato=formato, valores=valores)


col("id", "texto", "identificador", NO_ENTRADA,
    "Identificador del registro. **Se reasigna en cada construcción del dataset**: no es estable entre versiones; "
    "para seguir un fragmento entre versiones usar `hash_codigo`.",
    "scripts/construir_dataset_v1.py", "`v1-<5 cifras>`, p. ej. `v1-00301` (ordenados por partición, fuente y grupo)")
col("fuente", "texto", "procedencia", NO_ENTRADA,
    "Proyecto público del que sale el fragmento. Está muy ligada a la etiqueta (p. ej. KICS solo aporta Dockerfile y compose). "
    "En el v1 se añaden `cvefixes`, `crossvul` y `libreria` a las cuatro del v0.",
    "scripts/descargar_fuentes.py y scripts/construir_dataset_v1.py",
    "uno de los valores permitidos",
    ["bandit", "codeql", "controlado", "crossvul", "cvefixes", "kics", "libreria", "vampi"])
col("url_fuente", "texto", "procedencia", NO_ENTRADA,
    "Dirección de la fuente, para citar el fragmento: el repositorio de GitHub (v0, CVEfixes y librerías) o la réplica de "
    "CrossVul en Hugging Face. **Vacío en los casos controlados** (son del propio repositorio).",
    "scripts/descargar_fuentes.py y scripts/construir_dataset_v1.py", "URL sin `.git`, o vacío")
col("commit", "texto", "procedencia", NO_ENTRADA,
    "Versión exacta de la que se leyó el fragmento. En las fuentes del v0 es el commit fijado del repositorio; en "
    "librerías, el paquete y la versión instalada (p. ej. `express@5.2.1`). **Vacío en CVEfixes, CrossVul y casos "
    "controlados**: los extractos no traen el commit (para CVEfixes, `cve_id` identifica la corrección).",
    "scripts/descargar_fuentes.py y scripts/construir_dataset_v1.py",
    "10 caracteres hexadecimales, `<paquete>@<versión>` o vacío")
col("licencia", "texto", "procedencia", NO_ENTRADA,
    "Licencia del repositorio o paquete de origen. Obliga a citar la fuente al redistribuir.",
    "LICENSE de cada repositorio o metadata npm/pip",
    "identificador SPDX", ["Apache-2.0", "BSD-3-Clause", "CC-BY-4.0", "MIT", "propia"])
col("tipo_origen", "texto", "procedencia", NO_ENTRADA,
    "Naturaleza del código. Los del v0 son casos de prueba de herramientas o app vulnerable didáctica; "
    "los nuevos son métodos de commits de corrección reales, código de librería sin revisar o casos controlados.",
    "scripts/construir_dataset_v1.py", "uno de los valores permitidos",
    ["app_vulnerable_didactica", "archivo_de_commit_de_correccion", "caso_controlado",
     "caso_de_prueba_de_herramienta", "codigo_de_libreria", "metodo_de_commit_de_correccion"])
col("ruta_original", "texto", "procedencia", NO_ENTRADA,
    "Archivo de origen. v0: ruta dentro del repositorio, con `/`. CVEfixes: nombre del archivo tal como lo da el "
    "extracto. Librerías: `<paquete>/<ruta>`. CrossVul no trae ruta: `crossvul:<huella>`, con los 10 primeros caracteres "
    "del SHA-1 del archivo vulnerable. Casos controlados: `data/controlados/<archivo>#<n.º de caso>`. Solo es única "
    "junto con `fuente`.",
    "data/raw/inventario_a3.csv y scripts/construir_dataset_v1.py",
    "depende de la fuente (ver la descripción)")
col("linea_inicio", "entero o vacío", "procedencia", NO_ENTRADA,
    "Primera línea del fragmento en el archivo original (base 1). **Vacío en CVEfixes, CrossVul y casos controlados**: "
    "los extractos de CVEfixes traen el método aplanado, CrossVul se compara por fragmentos sin guardar su posición y los "
    "controlados son casos sueltos.",
    "src/vulnminer/fragmentos.py", "≥ 1 o vacío")
col("linea_fin", "entero o vacío", "procedencia", NO_ENTRADA,
    "Última línea del fragmento en el archivo original. Puede estar vacío junto con `linea_inicio`.",
    "src/vulnminer/fragmentos.py", "≥ `linea_inicio` o vacío")
col("proyecto_origen", "texto", "partición", NO_ENTRADA,
    "Proyecto de origen. En el v0 coincide con `fuente` (todo CodeQL es un proyecto). En CVEfixes y librerías es la URL "
    "del repositorio. En CrossVul, que no trae repositorio, es el archivo (`crossvul:<huella>`). En los casos "
    "controlados, cada par (`controlado:<archivo>:<n.º>`).",
    "scripts/construir_dataset_v1.py", "nombre de la fuente, URL o clave del archivo o par")
col("grupo_particion", "texto", "partición", NO_ENTRADA,
    "Clave de agrupación de la partición: todo el grupo va a la misma partición. Parte de `<fuente>:<ruta_original>` "
    "en el v0 y de `proyecto_origen` en las fuentes nuevas. Después, los grupos con casi-duplicados (coseno TF-IDF ≥ 0,90) "
    "se unen y queda como clave la de uno de ellos. Por eso puede no coincidir con la `ruta_original` ni con el "
    "`proyecto_origen` de la fila, y un grupo puede reunir varios archivos o proyectos.",
    "scripts/construir_dataset_v1.py", "cadena que identifica el grupo")
col("particion", "texto", "partición", NO_ENTRADA,
    "Partición **definitiva** del v1 (70/15/15 aproximado, por grupos y estratificando por categoría). "
    "Reemplaza a `particion_v0` del v0. Semilla de búsqueda local: 17.",
    "scripts/construir_dataset_v1.py", "uno de los valores permitidos", ["train", "val", "test"])
col("lenguaje", "texto", "entrada", AUX,
    "Lenguaje o tipo de archivo. TypeScript está aparte de JavaScript (conviene tratarlo como la misma familia). "
    "Al escanear un proyecto nuevo se conoce por la extensión del archivo.",
    "extensión del archivo", "uno de los valores permitidos",
    ["python", "javascript", "typescript", "dockerfile", "docker-compose"])
col("vulnerable", "entero (0/1)", "etiqueta", OBJETIVO,
    "**Etiqueta binaria.** 1 = el fragmento contiene el patrón vulnerable; 0 = no (versión corregida, código común o caso negativo).",
    "marcas de la fuente, commits de corrección o caso controlado (ver `metodo_etiqueta`)", "0 o 1", [0, 1])
col("tema", "texto", "etiqueta", NO_ENTRADA,
    "Patrón de seguridad que ilustra el fragmento (ver el catálogo). En el v0 y en los vulnerables nuevos sale del CWE "
    "(`TEMA_CWE` del constructor; `otro` si el CWE no tiene tema). Los no vulnerables nuevos llevan `corregido` (versión "
    "después de la corrección) o `codigo_comun`. Equivale a la etiqueta: **no usar como entrada**.",
    "data/raw/inventario_a3.csv y scripts/construir_dataset_v1.py", "uno de los temas del catálogo")
col("cwe", "texto", "etiqueta", NO_ENTRADA,
    "Debilidad(es) CWE, con el formato `CWE-<n>`; si son varias, separadas por `;`. **En las filas corregidas "
    "(`tema = corregido`) es el CWE que la corrección arregló**, no una debilidad presente en el fragmento. Vacío en el "
    "código común de librerías. Equivale a la etiqueta.",
    "carpeta de CodeQL, `metadata.json` de KICS, columna `cwe_id` de CVEfixes y CrossVul, propuesta de A5 o del equipo",
    "`CWE-<n>[;CWE-<m>]` o vacío")
col("cwe_origen", "texto", "etiqueta", NO_ENTRADA,
    "De dónde sale `cwe`: `fuente` si lo trae la fuente (CodeQL, KICS, CVEfixes y CrossVul), `propuesto_a5` si lo "
    "propone la tabla de A5 (Bandit y VAmPI), `propuesto_equipo` en los casos controlados, o vacío en el código común.",
    "scripts/construir_dataset_v1.py", "uno de los valores permitidos o vacío",
    ["", "fuente", "propuesto_a5", "propuesto_equipo"])
col("owasp_2025", "texto", "etiqueta", OBJETIVO,
    "Categoría OWASP Top 10:2025. **Parte multietiqueta del objetivo** junto con `api_2023`. **Vacío = ninguna**: "
    "todo fragmento no vulnerable. Las categorías salen del CWE a través de `docs/owasp/tabla_cwe_owasp.csv`, limitadas a las "
    "evaluadas: A01, A02, A04, A05 y A07. Hoy ninguna fila lleva más de un código en esta columna.",
    "pestaña «Categorías» del Excel del equipo", "`A0n:2025` o vacío",
    ["", "A01:2025", "A02:2025", "A04:2025", "A05:2025", "A07:2025"])
col("api_2023", "texto", "etiqueta", OBJETIVO,
    "Categoría OWASP API Security Top 10:2023. Segunda parte del objetivo multietiqueta. **Vacío = ninguna.** "
    "Las categorías evaluadas son API2, API4, API7 y API8. API3 ya no está evaluada en el v1.",
    "pestaña «Categorías» del Excel del equipo", "`APIn:2023` o vacío",
    ["", "API2:2023", "API4:2023", "API7:2023", "API8:2023"])
col("confianza_etiqueta", "texto", "calidad", NO_ENTRADA,
    "Fiabilidad de la etiqueta. `alta`: marca de herramienta o caso positivo/negativo de KICS (del v0). "
    "`media`: vulnerable porque el commit de corrección lo tocó (CVEfixes/CrossVul). "
    "`corregida`: versión después de la corrección. "
    "`comun`: código de librería que no tocó ninguna corrección (no revisado). "
    "`controlado`: caso escrito por el equipo (API4).",
    "scripts/construir_dataset_v1.py", "uno de los valores permitidos",
    ["alta", "comun", "controlado", "corregida", "media"])
col("metodo_etiqueta", "texto", "calidad", NO_ENTRADA,
    "Cómo se decidió `vulnerable`. Los métodos del v0: `marca_en_comentario`, `positive/negative`, `rama_if_vuln`, "
    "`lectura_manual`. Los nuevos: `metodo_tocado_por_la_correccion` (método de CVEfixes tocado por la corrección), "
    "`fragmento_cambiado_por_la_correccion` (fragmento de archivo que cambió), "
    "`fragmento_corregido` (versión post-corrección de fragmento de archivo), "
    "`version_corregida_realineada` (versión corregida de un método CVEfixes), "
    "`codigo_de_libreria_sin_revisar` (código común de npm/pip), "
    "`fragmento_sin_cambios_en_archivo_corregido` (código común de CrossVul; hoy no entra ninguno), "
    "`caso_controlado_vulnerable` y `caso_controlado_corregido` (pares escritos por el equipo). "
    "El sufijo `|fusionado` indica fragmentos cortos unidos.",
    "scripts/construir_dataset_v1.py", "método, con `|fusionado` opcional",
    ["caso_controlado_corregido", "caso_controlado_vulnerable",
     "codigo_de_libreria_sin_revisar",
     "fragmento_cambiado_por_la_correccion", "fragmento_corregido", "fragmento_sin_cambios_en_archivo_corregido",
     "lectura_manual",
     "marca_en_comentario", "marca_en_comentario|fusionado",
     "metodo_tocado_por_la_correccion",
     "positive/negative", "rama_if_vuln",
     "version_corregida_realineada"])
col("par_id", "texto", "calidad", NO_ENTRADA,
    "Une la versión vulnerable y la corregida. `controlado:<archivo>:<n.º>` y `cvefixes:<hash_codigo del vulnerable>` "
    "unen dos filas. `crossvul:<huella>` une **todos** los fragmentos que cambiaron en un archivo, vulnerables y "
    "corregidos (hasta 10 filas). `vampi:…` viene del v0, cuya versión segura quedó en `dataset_v0_dudosos.csv`. Algunos "
    "pares tienen un solo miembro: el otro se descartó como duplicado, o la corrección solo borró código. **Vacío** en el "
    "resto.",
    "scripts/construir_dataset_v1.py", "`<fuente>:<clave>` o vacío")
col("cve_id", "texto", "calidad", NO_ENTRADA,
    "Identificador CVE del commit de corrección. Solo lo trae CVEfixes; **vacío** en las demás fuentes (también en "
    "CrossVul, cuyo extracto no lo incluye). "
    "No usar como entrada: equivale a la etiqueta.",
    "columna `cve_id` de CVEfixes", "`CVE-AAAA-NNNN` o vacío")
col("n_lineas", "entero", "entrada", AUX,
    "Líneas no vacías de `codigo` (ya sin comentarios). No es `linea_fin - linea_inicio + 1`. **Vale 1 en los métodos "
    "de CVEfixes**, que vienen aplanados en una sola línea, y en algunas sentencias sueltas de CrossVul.",
    "calculado sobre `codigo`", "entre 1 y 60")
col("hash_codigo", "texto", "identificador", NO_ENTRADA,
    "Huella del código: SHA-1 truncado a 16 caracteres, calculado sobre `codigo` con todos los espacios y saltos de línea "
    "reducidos a un espacio. **Único en el dataset** (los duplicados exactos se descartaron) y estable entre versiones: "
    "es la clave para seguir un fragmento. No es un uso de seguridad.",
    "scripts/construir_dataset_v1.py", "16 caracteres hexadecimales")
col("nombre_delata_etiqueta", "entero (0/1)", "calidad", NO_ENTRADA,
    "1 si `codigo` contiene un identificador que empieza por `bad`, `good`, `vuln` o `vulnerable` (sin distinguir "
    "mayúsculas): el nombre regala la etiqueta. Solo se marca; `normalizar_codigo` los borra al inferir.",
    "scripts/construir_dataset_v1.py", "0 o 1", [0, 1])
col("codigo", "texto (varias líneas)", "entrada", ENTRADA,
    "**Fragmento de código, sin comentarios ni líneas vacías.** Los comentarios se quitan porque en las fuentes la etiqueta "
    "viaja escrita en ellos. Una función o método, o un grupo de sentencias sin línea en blanco entre ellas (≤ 60 líneas); "
    "los Dockerfile y docker-compose son un fragmento entero. Los métodos de CVEfixes vienen aplanados en una línea "
    "(así los da la fuente).",
    "src/vulnminer/fragmentos.py", "UTF-8, saltos de línea `\\n` dentro del campo")


TEMAS = dict(gd0.TEMAS)
# Temas adicionales presentes en el v1 (CVEfixes y CrossVul)
TEMAS["codigo_comun"] = "Código de librería npm o pip que no ha tocado ningún commit de corrección. No es vulnerable (etiqueta 0)."
TEMAS["autenticacion"] = "Autenticación débil o ausente: credenciales sin verificar, sesión sin expiración o sin MFA."
TEMAS["certificado_sin_validar"] = "Conexión TLS/SSL sin verificar el certificado del servidor (`verify=False`, `SSLContext` inseguro)."
TEMAS["consumo_de_recursos"] = "Ausencia de límite de recursos: sin `LIMIT`, sin timeout, sin tope de tamaño (CWE-400 / CWE-770)."
TEMAS["control_de_acceso"] = "Autorización ausente o incorrecta: acceso a recursos sin comprobar el rol o identidad del usuario."
TEMAS["corregido"] = "Versión segura de un fragmento de CrossVul o CVEfixes (etiqueta 0 en el par vulnerable/corregido)."
TEMAS["csrf"] = "Falta de protección contra CSRF: formulario o endpoint sin token o sin comprobación de origen."
TEMAS["error_con_informacion"] = "Mensajes de error que revelan detalles internos: traza de pila, ruta de archivo, versión del servidor."
TEMAS["exposicion_de_datos"] = "Datos sensibles expuestos en logs, respuestas o almacenamiento sin cifrar."
TEMAS["firma_sin_verificar"] = "Firma criptográfica aceptada sin comprobar (distinto de JWT: firma XML, SAML, etc.)."
TEMAS["inyeccion"] = "Inyección genérica: datos externos llegan a un intérprete sin sanitizar (categoría amplia de CrossVul)."
TEMAS["otro"] = "Vulnerabilidad no clasificada en los temas anteriores (CWE sin categoría evaluada en el dataset)."
TEMAS["redireccion_abierta"] = "Redireccionamiento a una URL controlada por el usuario sin validar el destino."
TEMAS["request_smuggling"] = "Manipulación de cabeceras HTTP para insertar peticiones adicionales (CWE-444)."
TEMAS["sesion"] = "Gestión insegura de sesión: ID predecible, sin expiración, sin `Secure`/`HttpOnly`."
TEMAS["xxe"] = "XML External Entity: procesador XML que resuelve entidades externas con datos del usuario."

MOTIVOS_DESCARTE = {
    "corregido_de_un_par_no_elegido": "La versión post-corrección de un par cuyo vulnerable no entró (tope de categoría o repositorio).",
    "crossvul_cambios_fuera_de_1_a_3": "Archivo de CrossVul con más de 3 fragmentos que cambian entre la versión vulnerable y la corregida: se considera una refactorización.",
    "crossvul_sin_categoria_evaluada": "Archivo de CrossVul cuyo CWE no cae en ninguna de las 9 categorías evaluadas.",
    "cvefixes_javascript_comentario_no_limpiable": "Método de CVEfixes JS aplanado con un `//` real, que se comería el resto del método (los `/* */` sí se quitan).",
    "cvefixes_javascript_commit_con_demasiados_metodos": "Commit de CVEfixes JS que toca más de 3 métodos: la etiqueta 'método tocado por la corrección' es demasiado ruidosa.",
    "cvefixes_javascript_cwe_nvd_sin_informacion": "CWE de NVD es `NVD-CWE-noinfo`, `NVD-CWE-Other` o genérico (CWE-20, CWE-264, CWE-254, CWE-16): no es asignable a ninguna categoría.",
    "cvefixes_javascript_igual_a_un_patch": "El método es idéntico al `patch`: la corrección no lo cambió, así que la etiqueta 'tocado' es incorrecta.",
    "cvefixes_javascript_longitud_fuera_de_rango": "Método de CVEfixes JS de menos de 40 o más de 6000 caracteres.",
    "cvefixes_javascript_minificado": "Archivo `.min.js` (minificado): el código es ilegible y no sirve para entrenar.",
    "cvefixes_javascript_sin_categoria_evaluada": "CWE de CVEfixes JS no cae en ninguna de las 9 categorías evaluadas.",
    "cvefixes_javascript_test": "El nombre del método contiene `test`, o el del archivo contiene `test` o `spec`.",
    "cvefixes_python_comentario_no_limpiable": "Método de CVEfixes Python aplanado con un comentario `#` real (detectado con `tokenize`), que se come el resto del método.",
    "cvefixes_python_commit_con_demasiados_metodos": "Commit de CVEfixes Python que toca más de 3 métodos.",
    "cvefixes_python_cwe_nvd_sin_informacion": "CWE de NVD es `NVD-CWE-noinfo`, `NVD-CWE-Other` o genérico.",
    "cvefixes_python_igual_a_un_patch": "El método es idéntico al `patch`: la corrección no lo cambió.",
    "cvefixes_python_longitud_fuera_de_rango": "Método de CVEfixes Python de menos de 40 o más de 6000 caracteres.",
    "cvefixes_python_minificado": "Archivo con `.min.` en el nombre (minificado).",
    "cvefixes_python_sin_categoria_evaluada": "CWE de CVEfixes Python no cae en ninguna de las 9 categorías evaluadas.",
    "cvefixes_python_test": "El nombre del archivo o del método indica que es un test.",
    "duplicado_exacto": "Mismo `hash_codigo` que otro fragmento ya presente (se queda el primero, y el v0 va primero).",
    "mismo_codigo_con_etiquetas_distintas": "Mismo código con etiquetas (`vulnerable`) contradictorias: se quitan todos.",
    "tope_categoria": "Vulnerable nuevo que superaría el tope de 450 filas de alguna de sus categorías (sobre todo A05).",
    "v0_api3_fuera_de_alcance": "El único fragmento de API3:2023 del v0 (CWE-915): API3 pasa a 'no evaluada' en el v1.",
}

CATEGORIAS_V1 = ["A01:2025", "A02:2025", "A04:2025", "A05:2025", "A07:2025", "API2:2023", "API4:2023", "API7:2023", "API8:2023"]


def leer(ruta):
    return pd.read_csv(ruta, keep_default_na=False)


def _catalogo_temas_v1(df, temas=TEMAS):
    """Como gd0.catalogo_temas pero tolera CWE vacío (temas sin CWE como codigo_comun)."""
    filas = []
    for tema, texto in temas.items():
        x = df[df.tema == tema]
        if x.empty:
            continue
        v = x[x.vulnerable == 1]
        cats = sorted(set(";\n".join(v.owasp_2025.tolist() + v.api_2023.tolist()).split(";")) - {""} - {"\n"})
        cwes_raw = {c for s in x.cwe for c in s.split(";") if c}
        try:
            cwes_sorted = sorted(cwes_raw, key=lambda z: int(z.split("-")[1]))
        except (IndexError, ValueError):
            cwes_sorted = sorted(cwes_raw)
        filas.append((tema, texto, "; ".join(cwes_sorted),
                      ", ".join(cats), len(v), len(x) - len(v),
                      ", ".join(sorted(x.lenguaje.unique()))))
    return filas


def _catalogo_categorias_v1(df):
    nombres = {}
    if TABLA_CWE.exists():
        t = leer(TABLA_CWE).drop_duplicates("categoria")
        nombres = {r.categoria: (r.categoria_nombre_es, r.categoria_nombre_en) for r in t.itertuples()}
    v = df[df.vulnerable == 1]
    filas = []
    for c in CATEGORIAS_V1:
        n = int(((v.owasp_2025 == c) | (v.api_2023 == c)).sum())
        es, en = nombres.get(c, ("", ""))
        filas.append((c, es, en, n))
    return filas


def escribir(df, resumen):
    n = len(df)
    L = []
    a = L.append
    a("# Diccionario de datos · `dataset_v1.csv`\n")
    a("Describe cada columna de `data/processed/dataset_v1.csv`, los valores que puede tomar y cómo debe tratarse al modelar. "
      "**Se genera con `python scripts/generar_diccionario_datos_v1.py`** y ese script falla si el CSV y este diccionario dejan de coincidir "
      f"(también `tests/test_diccionario.py`). Cifras observadas en la versión actual: **{n} filas × {df.shape[1]} columnas**.\n")
    a("## Cómo leer el CSV\n")
    a("- UTF-8, separador coma, comillas dobles. **`codigo` tiene saltos de línea dentro del campo** (todas las filas): usar un lector de CSV, no `split('\\n')`.")
    a("- Leer con `pd.read_csv(ruta, keep_default_na=False)`: así los vacíos significativos de `owasp_2025`, `api_2023`, `par_id`, `cve_id` y `cwe` quedan como cadena vacía.")
    a("- Un registro = un fragmento de código (acuerdo E2). La unidad de la etiqueta es el fragmento, no el archivo.\n")
    # columnas_md reutiliza la función de generar_diccionario_datos.py pero con nuestros D y TEMAS
    L += gd0.columnas_md(df, D)
    a("## Catálogo de temas (`tema`)\n")
    a("| Tema | Qué ilustra | CWE | Categorías (equipo) | Vulnerables | No vulnerables | Lenguajes |\n|---|---|---|---|---|---|---|")
    for f in _catalogo_temas_v1(df, TEMAS):
        a("| `{}` | {} | {} | {} | {} | {} | {} |".format(*[gd0.esc(x) for x in f]))
    a("")
    a("## Catálogo de categorías OWASP en el dataset\n")
    a("| Código | Nombre (PDF) | Nombre oficial | Fragmentos vulnerables |\n|---|---|---|---|")
    for f in _catalogo_categorias_v1(df):
        a("| `{}` | {} | {} | {} |".format(*[gd0.esc(x) for x in f]))
    a("")
    a("Las otras 11 categorías de los dos estándares **no están evaluadas** (ver `docs/owasp/tabla_cwe_owasp.csv`). "
      "API3:2023 se quitó del v1 (el único fragmento era CWE-915 y no había datos suficientes).\n")
    a("## Motivos de descarte\n")
    a(f"El script `scripts/construir_dataset_v1.py` descartó **{sum(resumen['descartes'].values())} registros** antes de llegar a las {n} filas finales:\n")
    a("| Motivo | Significado | Filas descartadas |\n|---|---|---|")
    for m, texto in MOTIVOS_DESCARTE.items():
        a(f"| `{m}` | {gd0.esc(texto)} | {int(resumen['descartes'].get(m, 0))} |")
    a("")
    a("## Archivos relacionados\n")
    a("- `dataset_v0.csv` (619 filas): primera versión. Las filas de confianza `alta` del v0 entran íntegramente en el v1.")
    a("- `dataset_v1_resumen.json`: semillas, cifras por fuente/lenguaje/categoría/partición y cuenta de descartes.\n")
    with open(SALIDA_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))
    gd0.escribir_csv(df, SALIDA_CSV, D)


def main():
    if not CSV.exists():
        print("Falta data/processed/dataset_v1.csv. Ejecuta: python scripts/construir_dataset_v1.py", file=sys.stderr)
        return 1
    df = leer(CSV)
    problemas = gd0.verificar(df, D, TEMAS)
    if problemas:
        print("El diccionario y el CSV no coinciden:")
        for p in problemas:
            print("  -", p)
        return 1
    resumen = json.loads(RESUMEN_JSON.read_text(encoding="utf-8")) if RESUMEN_JSON.exists() else {"descartes": {}}
    escribir(df, resumen)
    print(f"OK: {len(D)} columnas documentadas y coinciden con el CSV ({len(df)} filas).")
    print(f"Escrito {SALIDA_MD.relative_to(RAIZ)} y {SALIDA_CSV.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
