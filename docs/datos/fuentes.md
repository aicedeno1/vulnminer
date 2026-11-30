# Fuentes de datos (tarea A2 · fase Sample)

Fecha de la revisión: 23-nov-2026. La revisión inicial fue solo lectura de las páginas de cada proyecto. Después (A3) se clonaron, solo con las carpetas de prueba, Bandit, VAmPI, KICS y CodeQL en `data/external/` (ver `docs/datos/seleccion_a3.md`); lo que se confirmó con esos clones lleva **✔**.
Marcas: **✔** = lo leí en la página del proyecto · **⚠** = no aparece en lo que leí o viene solo de un buscador; hay que confirmarlo antes de usarlo.

Categorías que cubrimos (acuerdo E1): A01, A02, A04, A05, A07 (Top 10:2025) y API2, API3, API7, API8 (API 2023).
Lenguajes: Python y JavaScript, más archivos de configuración (Dockerfile, docker-compose.yml, OpenAPI, YAML).

## 1. Resumen: qué usar y para qué

| # | Fuente | Lenguaje | ¿Trae pares vulnerable / seguro? | Licencia | Prioridad |
|---|---|---|---|---|---|
| 1 | **Bandit** (`examples/`) | Python | ✔ casi solo vulnerables; un único par útil | ✔ Apache-2.0 | Alta |
| 2 | **CodeQL** (pruebas de consultas) | Python, JS | ✔ marcas `$ Alert` (vulnerable) y `GOOD`/`OK` (seguro) en comentarios | ✔ MIT | Alta |
| 3 | **KICS** (pruebas de consultas) | Dockerfile, docker-compose, OpenAPI | ✔ sí: `positive*` y `negative*` por consulta | ✔ Apache-2.0 | Alta (A02/API8) |
| 4 | **VAmPI** | Python (Flask) | ✔ 6 ramas `if vuln:` / `else` (3 útiles para nuestras categorías) | ✔ MIT | Alta (API) |
| 5 | **NodeGoat** | JavaScript | ⚠ tutorial con explicación y corrección (según OWASP) | ⚠ Apache-2.0 según buscador | Media |
| 6 | **DVNA** (repo `appsecco/dvna`) | JavaScript | ⚠ | ⚠ MIT según su README; algunos forks dicen GPL | Media |
| 7 | **PyGoat** (repo `adeyosemanputra/pygoat`) | Python (Django) | ⚠ muestra el código de cada fallo | ⚠ MIT según la página de OWASP | Media |
| 8 | **OWASP Juice Shop** | TypeScript/JS | ⚠ | ⚠ MIT según la página de OWASP | Baja (tamaño) |
| 9 | **SecurityEval** | Python | ✘ solo código inseguro (prompt + código) | ⚠ por confirmar | Media |
| 10 | **OWASP BenchmarkPython** | Python | ⚠ no aparece el número de casos | ✔ **GPL-3.0** | Baja (ver riesgos) |
| 11 | **CVEfixes** | Varios | ✔ código antes y después de la corrección | ✔ CC BY 4.0 | Opcional (12,7 GB) |
| 12 | **SecBench.js** | JavaScript (paquetes npm) | ✘ vulnerabilidad + exploit, no pares | ⚠ por confirmar | Baja |
| 13 | **Casos controlados** (los escribimos nosotros) | Py, JS, config | ✔ los hacemos en pares | Propia | Obligatoria para huecos |
| — | NIST SARD | C, C++, Java, PHP, C# | — | — | **Descartada** |
| — | OWASP Benchmark (Java) | Java | — | — | **Descartada** |
| — | Reglas de Semgrep | Varios | — | ✔ uso solo «internal business purposes» | **Descartada** |

## 2. Detalle por fuente

### Bandit — https://github.com/PyCQA/bandit (carpeta `examples/`)
- ✔ Unos 92 archivos `.py`, uno por tipo de problema (`eval.py`, `exec.py`, `os_system.py`, `subprocess_shell.py`, `pickle_deserialize.py`, `yaml_load.py`, `crypto-md5.py`, `hardcoded-passwords.py`, `requests-ssl-verify-disabled.py`, `sql_statements.py`, `django_sql_injection_*.py`, `jinja2_templating.py`, …).
- ✔ Casi todo es solo vulnerable. El único par útil es `mark_safe_insecure.py` / `mark_safe_secure.py`; `okay.py` es un `print()` sin contenido. Los comentarios (`# Possible hardcoded password`, `# Severity: ...`) delatan la etiqueta y hay que quitarlos.
- Aporta: A05 (inyección), A04 (hash MD5), A07/API2 (contraseñas escritas en el código), A02 (`flask_debug.py`).
- ✔ Licencia Apache-2.0, leída en el `LICENSE` del repo (commit `2d5467c45c`).

### CodeQL — https://github.com/github/codeql
- ✔ Licencia MIT para el repo (queries y librerías). El motor (CLI) tiene otra licencia, pero **no lo usamos**: solo leemos los archivos de prueba.
- ✔ `python/ql/test/query-tests/Security/` tiene ~51 carpetas por CWE (p. ej. `CWE-022-PathInjection`, `CWE-078-CommandInjection`, `CWE-089-SqlInjection`, `CWE-327-InsecureProtocol`, `CWE-798-HardcodedCredentials`, `CWE-918-ServerSideRequestForgery`).
- ✔ La alerta se marca con `# $ Alert` (Python) y `// $ Alert` (JS); lo seguro, con `# GOOD`, `# OK` o `// OK`. JS organiza las pruebas en subcarpetas por consulta (p. ej. `CWE-022/TaintedPath`). Se asignó el tema leyendo el `.qlref` de cada carpeta, no por número de CWE.
- ✔ Hay 51 carpetas de seguridad en Python y 57 en JS; usamos 17 y 16 (detalle en `docs/datos/seleccion_a3.md`).
- Aporta: A01 (path traversal), A05, A04, A07, API7 (SSRF), A02 (CORS y debug en Python). Las carpetas por CWE ayudan con la tabla CWE–OWASP (A5).

### KICS — https://github.com/Checkmarx/kics
- ✔ Apache-2.0.
- ✔ Cada consulta lleva en `test/` al menos un caso **positivo** (vulnerable) y uno **negativo** (seguro/buena práctica): `positive1`, `negative1`, … más `positive_expected_result.json`.
- ✔ Hay consultas para Dockerfile (48 contadas), docker-compose (21 contadas) y OpenAPI (total sin confirmar).
- ✔ Rutas: `assets/queries/dockerfile`, `dockerCompose` y `openAPI` (esta con subcarpetas `2.0`, `3.0` y `general`). Los archivos de prueba se llaman `positive1.dockerfile`, `negative1.dockerfile`, etc. Conteo en el clon: Dockerfile 48 consultas (141 positivos y 157 negativos), docker-compose 21 (64 y 47) y OpenAPI 194.
- Aporta los pares de **A02 / API8** (contenedor sin `USER`, `privileged`, configuración insegura) y de definición de API.
- ✔ Existen `missing_user_instruction`, `last_user_is_root`, `run_using_sudo`, `privileged_containers_enabled` y `docker_socket_mounted_in_container`. ✔ En OpenAPI no hay ninguna consulta de CORS: el CORS abierto de A02/API8 tendrá que venir de casos propios.

### VAmPI — https://github.com/erev0s/VAmPI
- ✔ MIT. Flask. Lista: inyección SQL, cambio de contraseña sin autorización, BOLA, asignación masiva, exposición excesiva de datos, enumeración de usuarios, ReDoS, falta de límite de peticiones y bypass de JWT por clave débil.
- ✔ Interruptor global de entorno vulnerable / no vulnerable (`vuln` = 1 o 0 en `app.py`; variable `vulnerable` en Docker).
- ✔ Leído el código: sí trae las dos ramas (`if vuln:` / `else`) en 6 sitios. Útiles para nosotros: asignación masiva y enumeración de usuarios (`api_views/users.py`) y SQLi (`models/user_model.py`). Los otros tres son BOLA, ReDoS y cambio de clave ajena (categorías no evaluadas). Además `app.py` arranca con `debug=True` y `config.py` fija `SECRET_KEY` en `'random'`. El propio `app.py` avisa de que algunas funciones siguen siendo vulnerables aunque `vuln` valga 0, así que la rama «segura» hay que leerla antes de etiquetarla como segura.
- ⚠ El README no mapea a categorías 2023. Mi lectura por nombre (a verificar con la documentación de OWASP): asignación masiva y exposición excesiva → API3; JWT débil → API2/A07; BOLA → API1; falta de límites → API4 (estas dos últimas no las evaluamos).
- Es un microservicio pequeño: sirve también como proyecto de prueba (ver A18).

### OWASP crAPI — https://github.com/OWASP/crAPI
- ✔ Apache-2.0. Aplicación de microservicios (`web`, `identity`, `community`, `workshop`) «vulnerable por diseño».
- ✔ Retos: BOLA (1–2), autenticación (3), exposición excesiva (4–5), límites (6), BFLA (7), asignación masiva (8–10), SSRF (11), inyección NoSQL (12), inyección SQL (13), acceso sin autenticar (14), JWT (15) y retos de LLM (16–18, no aplican).
- ⚠ Los lenguajes de cada servicio no aparecen en lo que leí. ⚠ Tampoco hay versiones corregidas de los retos.
- **Uso propuesto: no meterlo al entrenamiento.** Guardarlo como proyecto no visto para evaluar la CLI (A18), porque es justo la arquitectura que pide el PDF. Confirmar primero qué servicios son de Python o JavaScript.

### NodeGoat, DVNA, PyGoat, Juice Shop (aplicaciones vulnerables a propósito)
- NodeGoat — https://github.com/OWASP/NodeGoat — Node.js; ⚠ Apache-2.0 según buscador; el tutorial explica cada fallo y cómo corregirlo.
- DVNA — https://github.com/appsecco/dvna — Node.js; ⚠ MIT según su README. **Usar el repo `appsecco`**: algunos forks traen GPL.
- PyGoat — https://github.com/adeyosemanputra/pygoat — Django; ⚠ MIT según OWASP; muestra el código de cada fallo.
- Juice Shop — https://owasp.org/www-project-juice-shop/ — TypeScript; ⚠ MIT según OWASP. Es grande: solo vale si sobra tiempo.
- Sirven para A01, A04, A05, A07 y API2 en código «de aplicación real». La parte corregida hay que sacarla del tutorial o escribirla nosotros.

### SecurityEval — https://github.com/s2e-lab/securityeval
- ✔ Python, mapeado a CWE; son del orden de 121–130 ejemplos (la cifra varía entre versiones).
- ✘ Cada registro es un prompt más código **inseguro**: no trae la versión segura.
- ⚠ Licencia no verificada. Si se usa, cada fragmento inseguro necesita su par seguro escrito por nosotros.

### OWASP BenchmarkPython — https://github.com/AppSec-Tool-Benchmarking/OWASP-BenchmarkPython
- ✔ Existe, pero es un lanzamiento preliminar (v0.1) con 10 commits, y el README **no** da el número de casos ni las CWE.
- ✔ Licencia **GPL-3.0**: copiar sus fragmentos al dataset arrastra esa licencia a lo que redistribuyamos.
- ⚠ El archivo de resultados esperados (`expectedresults-0.1.csv`) existe pero no leí sus columnas.
- La corrección sobre el Excel de reparto: el OWASP Benchmark «clásico» es de Java y no sirve; la versión Python es este proyecto aparte y inmaduro. Se deja como fuente opcional, solo si el CSV resulta útil y aceptamos la GPL.

### CVEfixes — https://zenodo.org/records/13118970
- ✔ v1.0.8 (jul-2024), CC BY 4.0, **un único `.zip` de 12,7 GB** con volcado SQL.
- ✔ 12.107 commits de corrección, 4.249 proyectos, 272 CWE; código antes y después del cambio (138.974 funciones).
- ⚠ La página no lista los lenguajes (el artículo original dice que trae el lenguaje como metadato).
- Ventaja: trae proyecto de origen y CWE, lo que permite separar entrenamiento y prueba por proyecto (A9). Desventaja: 12,7 GB para dos días de trabajo. **No descargar sin decisión del equipo.**

### SecBench.js — https://github.com/cristianstaicu/SecBench.js
- ✔ 600 vulnerabilidades de paquetes npm (ReDoS, contaminación de prototipos, inyección de código, inyección de comandos, path traversal), cada una con exploit y prueba en Jest.
- ✘ No son pares de código; habría que bajar cada paquete en su versión vulnerable. Demasiado costo para el plazo.

### Descartadas
- **NIST SARD**: el PDF la sugiere, pero según NIST cubre C, C++, Java, PHP y C#; no tiene Python ni JavaScript (buscador, a confirmar en la página de SARD).
- **OWASP Benchmark (Java)**: lenguaje fuera de alcance.
- **Reglas de Semgrep**: su licencia (Semgrep Rules License v1.0) limita el uso a «internal business purposes» y no dice nada sobre datasets ni entrenamiento de modelos; no copiar fragmentos.

## 3. Cobertura prevista por categoría

| Categoría | Fuentes candidatas | Hueco probable |
|---|---|---|
| A01 (path traversal, SSRF) | CodeQL (CWE-022, CWE-918), NodeGoat, casos controlados | JS |
| A02 / API8 (CORS, debug, Docker) | KICS, casos controlados | **Python/JS (CORS abierto, `debug=True`)**: casi todo propio |
| A04 (cripto) | Bandit (`crypto-md5.py`), CodeQL (CWE-327), casos controlados | `Math.random()` en JS |
| A05 (inyección) | Bandit, CodeQL, VAmPI, PyGoat, DVNA | cubierta |
| A07 / API2 (autenticación) | VAmPI (JWT), Bandit (contraseñas), CodeQL (CWE-798), crAPI | `jwt.decode` sin verificar en JS |
| API3 (asignación masiva) | VAmPI, crAPI (retos 8–10) | **JS (`Object.assign(user, req.body)`)**: casi todo propio |
| API7 (SSRF) | CodeQL (CWE-918), crAPI (reto 11) | JS |

Las tres filas marcadas serán sobre todo **casos controlados**. Son justo las categorías donde un modelo entrenado con pocas plantillas corre más riesgo de memorizar.

## 4. Datos que se guardan por fragmento (trazabilidad, para A4)
`source_name`, `source_url`, `commit_o_version`, `original_path`, `license`, `origin_project` (clave para separar train/val/test por proyecto), `language`, `label_vulnerable`, `cwe`, `owasp_2025`, `api_2023`, `is_synthetic`.

## 5. Pendiente de confirmar
1. Licencia de NodeGoat, DVNA, PyGoat, Juice Shop y SecurityEval leída en su propio repo (no se clonaron).
2. Qué microservicios de crAPI son Python o JavaScript.
3. Si el profesor acepta fragmentos escritos con ayuda de un LLM como «casos controlados» (el PDF dice «NO SE ACEPTAN LLM» para la solución).
4. De dónde sale el código ordinario no vulnerable de proyectos reales (hoy no hay ninguna fuente para eso).
