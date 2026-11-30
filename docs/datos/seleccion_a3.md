# Selección de fragmentos (tarea A3 · fase Sample)

Fecha: 23-nov-2026. Se genera con dos scripts, así que Zaith y Stefany obtienen lo mismo:

```powershell
python scripts/descargar_fuentes.py     # clones parciales en data/external/ (commits fijados)
python scripts/inventario_a3.py         # escribe data/raw/inventario_a3.csv y muestra el resumen
```

Estado de A3: **la selección a nivel de archivo está hecha. Los casos controlados todavía NO** (ver sección 4).
Las categorías son **provisionales**: salen de la pestaña «Categorías» del Excel, no de una tabla CWE–OWASP validada (eso es A5).

## 1. Qué se seleccionó

Se descargaron solo las carpetas de prueba: Bandit `examples/` (1,8 MB), VAmPI completo (114 KB), KICS Dockerfile/docker-compose/OpenAPI (~14 MB) y las pruebas de seguridad de CodeQL en Python y JS (~17 MB). Las cuatro licencias se leyeron en el `LICENSE` de cada repo (Bandit y KICS Apache-2.0; CodeQL y VAmPI MIT). Los archivos se leen como texto; nada se ejecuta.

| Estado | Bandit | CodeQL | KICS | VAmPI | Qué es |
|---|---|---|---|---|---|
| seleccionado | 25 | 203 | 69 | 5 | entra al dataset (**302** filas) |
| reserva | 7 | – | – | – | A08 y A10 (no evaluadas, pero el Excel las deja como reemplazo) |
| opcional | – | – | 85 | – | OpenAPI de KICS: no está en el Excel, el equipo decide |
| excluido | – | – | – | 3 | BOLA, regex DoS y cambio de clave ajena (API1, API4, API5: no evaluadas) |

Criterio: la carpeta o consulta debe corresponder a un tema que el Excel pide (path traversal, SSRF, CORS, debug, Docker, hash débil, `random`, inyección, JWT, credenciales). **No se asignó por número de CWE**: se leyó el `.qlref` de cada carpeta de CodeQL. Eso evitó dos errores: el `CWE-862` de JS es «contraseña vacía en configuración» (no autorización) y el `CWE-915` de JS es contaminación de prototipos (no asignación masiva). Se dejaron fuera las variantes casi duplicadas (`-local-threat-model`, `-py2`) y el XSS basado en el DOM del navegador.

### Archivos distintos por tema y lenguaje (sin KICS)

| Tema | Python | JavaScript | TypeScript | Categorías |
|---|---|---|---|---|
| inyección SQL | 9 | 29 | 4 | A05 |
| inyección de comandos | 10 | 21 | 3 | A05 |
| inyección de código | 3 | 17 | – | A05 |
| XSS | 7 | 22 | 4 | A05 |
| path traversal | 7 | 38 | 1 | A01 |
| SSRF | 6 | 4 | 5 | A01 · API7 |
| criptografía débil | 19 | 3 | – | A04 |
| aleatoriedad insegura | 1 | 4 | – | A04 |
| credenciales en el código | 3 | 2 | – | A07 · API2 |
| JWT sin verificar | **0** | 1 | – | A07 · API2 |
| CORS abierto | 2 | 2 | – | A02 · API8 |
| debug activo | 4 | **0** | – | A02 · API8 |
| asignación masiva | **1** | **0** | – | API3 |
| enumeración de usuarios | 1 | – | – | A07 · API2 |
| contenedor inseguro (KICS) | Dockerfile 39 archivos (23 vulnerables, 16 seguros) · docker-compose 30 archivos (17 / 13) | | | A02 · API8 |

## 2. Cómo se etiquetó cada fuente

| Fuente | Método | Límite conocido |
|---|---|---|
| KICS | `positive*` = vulnerable, `negative*` = seguro | Solo se usan los negativos de las **mismas** consultas elegidas; un negativo de otra consulta podría ser inseguro por otro motivo |
| CodeQL | marcas en comentarios: `# $ Alert` / `// $ Alert` = vulnerable; `# GOOD`, `# OK`, `// OK` = seguro | 130 archivos solo vulnerables, 38 mixtos, 3 solo seguros y **32 sin marcas** (no se les asigna etiqueta hasta revisarlos) |
| Bandit | nombre de archivo | Casi todo es solo vulnerable; `okay.py` es un `print()` y se descartó. Un archivo mezcla líneas malas y neutras |
| VAmPI | rama `if vuln:` / `else` de la misma función | Solo 3 pares útiles (asignación masiva, enumeración de usuarios, SQLi) más 2 puntos sueltos (`debug=True`, `SECRET_KEY='random'`) |

## 3. Problemas que hay que resolver antes de entrenar

1. **La etiqueta está escrita en los comentarios.** Hay 1 531 líneas con `# $ Alert`, `# GOOD`, `# Possible hardcoded password`, `# Severity: ...` en 172 archivos. Si no se quitan, el modelo aprende el comentario y no el código. Debe quitarlos A12 (limpieza) y también la CLI, que nunca verá esos comentarios.
2. **Las cifras de «marcas» están infladas.** El inventario suma ≈1 441 vulnerables y ≈156 seguros, pero 148 alertas salen de un solo archivo de 523 líneas (`CWE-798/HardcodedCredentials.js`). Lo que cuenta es el número de fragmentos distintos, que se sabrá en A4. Las marcas son solo una cota superior.
3. **Faltan seguros.** El PDF pide al menos 100 no vulnerables. En total hay ≈156 marcas de seguro, pero casi todas están en inyección y KICS. En A04 Python hay 1; en A07/API2 hay 1 en Python y 3 en JS; en API3 hay 1.
4. **Un modelo entrenado solo con «versión corregida» de fragmentos de prueba verá código normal por primera vez en la demo** y dará falsos positivos. Hace falta una parte de código ordinario no vulnerable (rutas, modelos, utilidades) de proyectos reales.
5. **A9 (separar por proyecto de origen):** CodeQL entero es un solo «proyecto». Propuesta: agrupar por **archivo** (que los fragmentos de un mismo archivo no se repartan entre entrenamiento y prueba) y dejar crAPI y el proyecto de la demo (A18) como prueba final fuera de distribución.
6. **TypeScript:** hay 17 archivos `.ts`. El ejemplo del PDF incluye NestJS, así que conviene tratarlo como la familia JavaScript (A13).

## 4. Casos controlados que faltan (propuesta mínima)

Pares «vulnerable → corregido», escritos por nosotros, para las categorías donde las fuentes públicas no alcanzan:

| Tema | Python | JS/TS | Ejemplo |
|---|---|---|---|
| asignación masiva (API3) | 12 | 12 | `User(**request.json)` / `Object.assign(user, req.body)` / `Model.create(req.body)` → campos explícitos |
| JWT sin verificar (A07 · API2) | 10 | 10 | `verify_signature: False`, `jwt.decode(token)` → `jwt.verify(token, secret)` |
| credenciales en el código (A07 · API2) | 8 | 8 | contraseña o secreto literal → variable de entorno |
| CORS abierto (A02 · API8) | 4 | 10 | `CORS(app, origins="*")`, `app.use(cors())` → orígenes explícitos |
| debug / trazas expuestas (A02 · API8) | 4 | 6 | `debug=True`, error con stack trace en la respuesta |
| cripto débil, solo versión segura (A04) | 10 | 6 | `md5(password)` → bcrypt; `random` → `secrets` / `crypto.randomBytes` |
| SSRF, versión segura (API7 · A01) | 8 | 8 | petición a URL del usuario → host contra lista permitida |
| **Total** | **56** | **60** | **≈116 pares (≈232 fragmentos)** |

**Quién los escribe es una decisión abierta**: el PDF dice «casos de vulnerabilidades desarrollados por los estudiantes» y «NO SE ACEPTAN LLM». Opciones: que los escriban los tres (≈40 pares cada uno), o que se redacten con ayuda y los adapten y revisen ustedes, confirmándolo antes con el profesor. Mientras tanto, no se ha escrito ninguno.

## 5. Siguiente paso: A4

A4 convierte estos archivos en registros (un registro = un fragmento): cortar los archivos mixtos en funciones o bloques, quitar los comentarios con la etiqueta, y escribir el CSV con las columnas de `docs/datos/fuentes.md` sección 4. Con esa primera versión Zaith puede probar su código de entrenamiento (Z2).
