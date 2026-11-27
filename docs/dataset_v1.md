# Dataset v1 (fases Sample y Modify · sirve para A7, A8, A9 y Z3)

Segunda versión del dataset. Une las filas de confianza alta del v0 con métodos y fragmentos de commits de corrección
reales (CVEfixes y CrossVul) y con código común de librerías de microservicios. Se construyó para corregir el problema
principal del v0: había muy poco código no vulnerable (88 de 619) y la CLI marcaba casi todo lo que escaneaba. Un
registro sigue siendo un fragmento de código (acuerdo E2).

```powershell
python scripts/construir_dataset_v1.py --datos <ruta a la carpeta data con python/ y javascript/>
python scripts/validar_dataset_v1.py
```

| Archivo | Qué es |
|---|---|
| `data/processed/dataset_v1.csv` | **2114 filas** (1,8 MB). Es el que se entrena. |
| `data/processed/dataset_v1_resumen.json` | Semillas, cifras y cuántas filas se descartaron por cada motivo. |

Semillas: muestreo `SEMILLA = 0` y búsqueda local de la partición con la misma semilla. El punto de partida de la
partición (la semilla de `StratifiedGroupKFold`) queda anotado en el resumen.

## 1. Cambio de alcance (aprobado en el CHECKPOINT 1, 26-nov)

- **API3:2023 pasa a «no evaluada».** El v0 tenía un solo fragmento y los datos nuevos no traen ningún CWE-915 ni
  CWE-213. Ese fragmento se quita (`v0_api3_fuera_de_alcance`).
- **API4:2023 pasa a «evaluada»** (en el Excel figuraba como reemplazo). Tiene datos reales de CWE-400 y CWE-770.
- **API2 = A07 salvo validación de certificados** (CWE-295 a 299). Es criterio del equipo, como en el v0: la página
  de API2 solo cita CWE-204 y CWE-307, y ninguno aparece en los datos nuevos.

Categorías evaluadas: **A01, A02, A04, A05, A07** (Top 10:2025) y **API2, API4, API7, API8** (API 2023).

## 2. De dónde salen los datos (los crudos no se versionan)

Las carpetas `data/python`, `data/javascript`, `data/dataset_files` y `data/vul4j_*` están en `.gitignore`.
`data_JavaScript.csv` pesa 203 MB y GitHub rechaza archivos de más de 100 MB.

| Fuente | Archivo | Origen | Licencia |
|---|---|---|---|
| CVEfixes (métodos) | `data/python/data_Python.csv`, `data/javascript/data_JavaScript.csv` | Extracto a nivel de método de CVEfixes (Bhandari et al., 2021). Las mismas copias están en `data/dataset_files/`. | CC BY 4.0 |
| CrossVul | `data/python/final_expanded_python_dataset_5124.csv` (filas con `source = crossvul`) | CrossVul (Nikitopoulos et al., 2021), réplica en Hugging Face `hitoshura25/crossvul` (ver `data/python/__huggingface_repos__.json`) | CC BY 4.0 |
| Librerías | Paquetes instalados: Flask, Werkzeug, Jinja2, FastAPI, Starlette, Requests (Python) y Express, router, send, serve-static, finalhandler, body-parser, cors, morgan, compression, jsonwebtoken, axios, undici, pg, ws, qs (JS, desde `npm root -g`) | La versión exacta va en la columna `commit` (p. ej. `express@5.2.1`) | MIT, BSD-3-Clause o Apache-2.0 (columna `licencia`) |
| v0 | `data/processed/dataset_v0.csv` (solo confianza alta) | `docs/dataset_v0.md` | MIT / Apache-2.0 |

`vulneribilty_python_dataset_2808.csv` no aporta nada: sus filas únicas son las mismas 476 de CrossVul. C, C++, Go,
Java, PHP, Ruby y `vul4j_*` quedan fuera de alcance (solo se cubren Python y JavaScript).

## 3. Lo que se encontró en los datos crudos (y por qué el diseño es este)

1. **La columna `patch` no es la versión corregida del mismo método.** Solo coincide con su fila en 32 de 2316
   métodos de Python y en unos 6 de 2636 de JS (sin contar minificados). No hay un desfase constante de filas. Al
   buscar dentro de cada repositorio el `patch` más parecido (coseno ≥ 0,6 y difflib ≥ 0,7) aparecen apenas 52 pares
   en Python y 66 en JS sin contar tests, y tras los filtros quedan **33 pares** (6 de Python y 27 de JS). **Por eso
   los no vulnerables no salen del `patch`.**
2. **El 93 % del JS está minificado:** 37 342 de 39 978 filas son `.min.js` (35 730 de jgraph/drawio). Lo que queda
   de JS real son 2636 filas, y de ahí venían el 75 % de CWE-79 y los 17 307 «únicos».
3. **El código está aplanado en una línea.** Un comentario `#` de Python se come el resto del método y puede delatar
   la etiqueta. Se detectan con `tokenize` y se descartan (638). En JS no hay `//` reales fuera de cadenas o URLs, y
   los `/* */` se quitan.
4. **La etiqueta es «método tocado por la corrección», no «método vulnerable».** Por eso esas filas llevan confianza
   `media`. Se descartan los tests, los CWE `NVD-CWE-noinfo` y `NVD-CWE-Other`, los CWE demasiado genéricos (20, 264,
   254 y 16) y los métodos idénticos a algún `patch` (la corrección no los cambió).
5. **CrossVul trae archivos completos con saltos de línea y su versión corregida.** Se cortan con el mismo
   `fragmentos.py` que usa la CLI y se comparan:
   - los fragmentos que cambian son el par vulnerable/corregido (solo en archivos con 1 a 3 cambios; con más, es una
     refactorización y no se sabe cuál es el vulnerable);
   - los que no cambian son código normal de un proyecto real (`comun`).

## 4. Muestreo

| Paso | Regla | Por qué |
|---|---|---|
| v0 | Entra entero (618 filas de confianza alta). | Es lo único revisado a mano o con marca de herramienta. |
| Vulnerables nuevos | Se barajan y entran mientras la categoría tenga < 450 filas, el CWE < 180 y el repositorio < 25. | Que A05/CWE-79 o un repositorio no dominen. 1438 filas se quedaron fuera por el tope de categoría (A01 y A05). |
| Corregidos | Todos los de los pares elegidos. | El par vulnerable/corregido enseña la diferencia exacta. |
| Código común | Hasta llegar a **40 % de no vulnerables por familia de lenguaje**: mitad de CrossVul sin cambios (≤ 3 por archivo) y mitad de librerías (≤ 40 por paquete). En JS no hay CrossVul, así que el común de JS sale todo de librerías. | Los falsos positivos de la CLI salen sobre código normal. Mezclar orígenes evita que «estilo de librería» sea sinónimo de «seguro». |
| Duplicados | Mismo `hash_codigo` con etiquetas distintas: se quitan todos (6). Repetido con la misma etiqueta: se queda el primero, y v0 va primero (23). | Igual que en v0. |

### Valores de `confianza_etiqueta`

| Valor | Significado | Filas |
|---|---|---|
| `alta` | v0: marca de la herramienta o caso positivo/negativo de KICS. | 618 |
| `media` | Vulnerable porque el commit de corrección lo tocó (CVEfixes y CrossVul). | 738 |
| `corregida` | Versión **después** de la corrección. Es «corregida», no «código seguro» en general. | 250 |
| `comun` | Código que ninguna corrección tocó (CrossVul sin cambios) o de librerías. No está revisado. | 508 |

## 5. Partición 70/15/15

- **Grupos:**
  - proyecto (`repo_url`) en CVEfixes y en librerías; si una librería tiene CVE en CVEfixes, comparte grupo con ellos;
  - archivo en CrossVul (no trae repositorio) y en el v0 (todo CodeQL es un solo proyecto y no se podría repartir).
- **Casi-duplicados:** si dos fragmentos tienen coseno TF-IDF ≥ 0,90 con el texto normalizado del modelo, sus grupos
  se unen. Hubo 45 uniones. Así **ningún casi-duplicado puede quedar en particiones distintas** y cada par
  vulnerable/corregido va a la misma.
- **Reparto:** se parte de la mejor de 50 semillas de `StratifiedGroupKFold(20)`: 14 pliegues a train, 3 a val y 3 a
  test, estratificando por la categoría más escasa del fragmento. Después, una búsqueda local mueve grupos enteros
  entre particiones mientras baje el desvío respecto de 70/15/15:
  - en filas;
  - en proporción de clases por lenguaje;
  - en cada categoría.

  También exige al menos 5 positivos por categoría en val y en test.

## 6. Cifras

| | No vulnerable | Vulnerable | Total |
|---|---|---|---|
| **Total** | **846 (40 %)** | 1268 | 2114 |
| train / val / test | 587 / 132 / 127 | 893 / 185 / 190 | 1480 / 317 / 317 |
| Python | 369 | 551 | 920 |
| JavaScript (+15 TypeScript) | 449 | 677 | 1126 |
| Dockerfile y docker-compose | 28 | 40 | 68 |

La proporción de no vulnerables es del 40 % en cada partición, tanto en Python como en JavaScript.

| Fuente | No vulnerable | Vulnerable |
|---|---|---|
| CodeQL / KICS / Bandit / VAmPI (v0) | 88 | 530 |
| CVEfixes | 9 | 570 |
| CrossVul | 293 | 168 |
| Librerías | 456 | 0 |

Fragmentos vulnerables por categoría (uno puede llevar varias):

| Categoría | Total | train / val / test | Python · JS · config | Grupos | Del v0 |
|---|---|---|---|---|---|
| A01:2025 | 441 | 305 / 67 / 69 | 243 · 198 · 0 | 185 | 139 |
| A02:2025 | 76 | 53 / 11 / 12 | 26 · 10 · 40 | 44 | 52 |
| A04:2025 | 90 | 59 / 14 / 17 | 60 · 30 · 0 | 32 | 62 |
| A05:2025 | 449 | 335 / 60 / 54 | 69 · 380 · 0 | 169 | 248 |
| A07:2025 | 133 | 92 / 20 / 21 | 87 · 46 · 0 | 48 | 29 |
| API2:2023 | 118 | 83 / 18 / 17 | 73 · 45 · 0 | 42 | 29 |
| API4:2023 | 66 | 39 / 10 / 17 | 55 · 11 · 0 | 21 | 0 |
| API7:2023 | 84 | 49 / 23 / 12 | 57 · 27 · 0 | 22 | 43 |
| API8:2023 | 65 | 45 / 10 / 10 | 16 · 9 · 40 | 39 | 52 |

Formato del código: 592 filas (CVEfixes) son métodos aplanados en una línea, y el resto son fragmentos multilínea con
una mediana de 8 líneas. El modelo no ve la diferencia: `normalizar_codigo` reduce todo espacio a uno solo.

## 7. Enmascarado de nombres que delatan la etiqueta

`vulnminer.fragmentos.normalizar_codigo` es el `preprocessor` del TF-IDF, así que la CLI lo aplica igual sin cambios.
Hace tres cosas:

- **borra** los identificadores que tienen una parte delatora: `bad`, `good`, `weak`, `vuln`, `vulnerable`,
  `vulnerability`, `dangerous`, `unsafe`, `insecure`, `exploit`, `evil`, `malicious`, `attacker` y `hardcoded`, ya sea
  en snake_case o en camelCase;
- pasa el texto a minúsculas;
- reduce los espacios.

No toca APIs reales como `HttpResponseBadRequest`, `WeakMap`, `yaml.unsafe_load` o `dangerouslySetInnerHTML`. Hay 129
fragmentos afectados (89 vulnerables), marcados en `nombre_delata_etiqueta`.

**Por qué se borran y no se cambian por un marcador:** la primera versión usaba `id_oculto`. Al medir la fuga, ese
token salió entre los de más peso de «vulnerable» y fue el primero de A04: la fuga solo había cambiado de nombre.

## 8. Fuga medida (`validar_dataset_v1.py`, sección de tokens)

Para esta medida se entrena una regresión logística sobre train y se miran los tokens con más peso.

- **Sin casi-duplicados entre particiones**: el vecino más parecido en train tiene una mediana de 0,19, y solo el 2 %
  de val y el 5 % de test tienen alguno ≥ 0,70. En el v0 era el 17 %.
- **Lo que queda (conocido y aceptado):**
  - `hgfedcba` (A07/API2, 11 fragmentos de CodeQL) y `self.appbuilder.get_app.config` (9 de un solo repositorio de
    CVEfixes) son memorización, pero cada uno es un solo grupo y está entero en train: no inflan val ni test.
  - En «no vulnerable» pesan tokens de estilo de librería (`options`, `morgan.token`, `object.defineproperty`). Es el
    riesgo de usar librerías como código común. Se limitó a ≤ 40 fragmentos por paquete y la mitad del común de Python
    sale de CrossVul. En la fase Model hay que revisar con SHAP si el modelo decide por estilo.
  - Del lado vulnerable pesan `def` y `function`: hay más métodos completos entre los vulnerables. Esto también se
    revisa en la fase de explicabilidad.

## 9. Limitaciones

- La etiqueta `media` tiene ruido: un método tocado por una corrección no siempre es el vulnerable.
- API7 depende de pocos proyectos (22 grupos) y queda con val al 27 %. API4 queda con test al 26 %. Mover más grupos
  partiría proyectos.
- A02 y API8 siguen siendo sobre todo Docker del v0 (40 de 76 y de 65).
- El JS no vulnerable sale casi todo de librerías: no hay código de aplicación JS seguro con licencia clara a mano.
  CrossVul completo (Hugging Face) sí lo traería.
- El código común no está revisado. Las librerías tienen usos legítimos de APIs «peligrosas» (por ejemplo, `send` arma
  rutas de archivos de forma segura).
