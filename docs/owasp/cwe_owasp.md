# Tabla de correspondencias CWE–OWASP (tarea A5 · fase Sample)

Fecha: 23-nov-2026. Une las debilidades CWE con las 20 categorías del PDF (OWASP Top 10:2025 y API Security Top 10:2023) y contrasta esa relación con las etiquetas que ya llevan los fragmentos del dataset.

```powershell
python scripts/construir_tabla_cwe_owasp.py   # regenera los tres CSV de docs/ y vuelve a comprobar los totales
```

| Archivo | Filas | Contenido |
|---|---|---|
| `docs/owasp/tabla_cwe_owasp.csv` | 272 | Una fila por (categoría, CWE): 249 del Top 10 y 22 referencias de API, más una fila marcador para API6, que no cita ningún CWE (así las 20 categorías aparecen). Columnas: `estandar`, `categoria`, nombres EN y ES, `estado_equipo`, `cwe`, `cwe_nombre`, `tipo_relacion`, `tambien_en`, `fuente_url`, `nota`. |
| `docs/owasp/tabla_temas_cwe_owasp.csv` | 15 | Cada tema del dataset con su CWE y sus categorías, contrastado con la tabla. |
| `docs/owasp/candidatos_codeql_por_cwe.csv` | 46 | Carpetas de CodeQL aún sin usar que la tabla respalda para categorías evaluadas. |

## 1. De dónde sale y qué significa cada estándar

- **Top 10:2025** (`top10.owasp.org/2025/…`): cada página trae una lista formal («List of Mapped CWEs»). Se copiaron las 10 listas y el script comprueba que cada una tenga el total que dice su página: A01 40 · A02 16 · A03 6 · A04 32 · A05 37 · A06 39 · A07 36 · A08 14 · A09 5 · A10 24 = **249 CWE, y ninguno aparece en dos categorías**. Por eso, para el Top 10, «CWE → categoría» es una función: cada CWE tiene como máximo una.
- **API Top 10 2023** (`api-security.owasp.org/editions/2023/en/…`): **no tiene una lista de mapeo formal.** Solo hay referencias externas que citan algún CWE: 22 en total. API6 no cita ninguno y API9 solo cita CWE-1059, que no está en el Top 10. Para las API, la tabla da apoyo parcial; el resto de etiquetas es criterio del equipo.
- **Puente entre los dos estándares** (CWE que aparece en una categoría del Top 10 y en una referencia de API):

| CWE | Top 10:2025 | API 2023 |
|---|---|---|
| 918 SSRF | A01 | API7 |
| 942 Permissive Cross-domain Policy | A02 | API8 |
| 915 Improperly Controlled Modification of Dynamically-Determined Object Attributes | A08 | API3 |
| 307 Excessive Authentication Attempts | A07 | API2 |
| 285 Improper Authorization | A01 | API1, API5 |
| 639 Authorization Bypass Through User-Controlled Key | A01 | API1 |
| 200 Exposure of Sensitive Information | A01 | API10 |
| 319 Cleartext Transmission | A04 | API8, API10 |
| 209 Error Message Containing Sensitive Information | A10 | API8 |
| 16 Configuration (ver aviso abajo) | A02 | API8 |
| 20 Improper Input Validation | A05 | API10 |
| 444 HTTP Request Smuggling | A06 | API8 |
| 799 Improper Control of Interaction Frequency | A06 | API4 |

### Erratas y avisos que traen las propias fuentes (anotados en la columna `nota`)
- **A03:** la lista de OWASP dice «CWE-447» con el nombre «Use of Obsolete Function», pero su texto cita CWE-477. MITRE confirma que 477 es «Use of Obsolete Function» y 447 es «Unimplemented or Unsupported Feature in UI». La tabla registra **477**.
- **A07:** la página repite el nombre de CWE-297 en 297, 298 y 299. Según MITRE, 298 es «Improper Validation of Certificate Expiration» y 299 es «Improper Check for Certificate Revocation».
- **Cuentas de la introducción desfasadas:** dice 5 CWE para A03 y 38 para A05 (las páginas listan 6 y 37), y 248 en total (suman 249).
- **CWE-16 («Configuration») está PROHIBIDO por MITRE** para mapear vulnerabilidades reales, aunque OWASP lo lista en A02 y API8. **CWE-320** trae «(Prohibited)» en su propio nombre. No usarlos como etiqueta de un fragmento.

## 2. Contraste con las etiquetas del dataset

Resultado de `tabla_temas_cwe_owasp.csv`: ¿la categoría que el equipo asignó al tema está respaldada por algún CWE de la tabla?

| Tema | CWE | Lo que dice la tabla | Equipo asignó | Veredicto |
|---|---|---|---|---|
| path traversal | 22 | A01 | A01 | respaldado |
| SSRF | 918 | A01 · API7 | A01 · API7 | respaldado |
| CORS abierto | 942 | A02 · API8 | A02 · API8 | respaldado |
| inyección SQL / comandos / código · XSS | 89 · 78 · 94 · 79 | A05 | A05 | respaldado |
| cripto débil · aleatoriedad | 326/327 · 338 | A04 | A04 | respaldado |
| credenciales en el código | 798 | A07 (API2 no lo cita) | A07 · API2 | A07 respaldado; **API2 es criterio del equipo** |
| enumeración de usuarios | 204 | API2 (A07 no lo lista) | A07 · API2 | API2 respaldado; **A07 es criterio del equipo** |
| asignación masiva | 915 | API3 · **A08** | API3 | respaldado (A08 queda fuera por no evaluada) |
| debug activo | 215 y 489 | **215 → A10**, **489 → A02**; API8 no lo cita | A02 · API8 | A02 respaldado solo vía CWE-489; **API8 es criterio del equipo** |
| **JWT sin verificar** | 347 | **A04** | A07 · API2 | **no respaldado**: el CWE apunta a A04 |
| **contenedor inseguro** (Docker) | 250, 284, 400, 440, 668, 710 | 284 y 668 → A01; 400 → API4; **250, 440 y 710 no están en ninguna lista** | A02 · API8 | **sin respaldo por CWE** |

### Decisiones que le tocan al equipo
1. **JWT sin verificar.** El CWE-347 (que es el que cita CodeQL para `js/jwt-missing-verification`) es de A04 en la lista oficial. Propuesta: **añadir A04:2025** a esos fragmentos y conservar A07/API2 (ataque de autenticación), anotándolas como criterio del equipo. Hoy hay un solo fragmento de JWT, así que casi no cambia el dataset, pero sí lo que Zaith debe esperar en Z5.
2. **Docker y docker-compose.** Esas etiquetas A02/API8 no salen de un CWE: el único CWE de A02 y API8 que describiría «configuración» es el CWE-16, que MITRE prohíbe. Propuesta: **mantener A02 + API8 como criterio del equipo (documentado aquí)** y valorar añadir A01 en las consultas cuyo CWE es el 284 o el 668 (`docker_socket_mounted_in_container`, `volume_has_sensitive_host_directory`, `shared_host_network_namespace`, `shared_host_ipc_namespace`).
3. **Debug activo.** CodeQL cita CWE-215 **y** CWE-489 para el modo debug de Flask. El 489 («Active Debug Code») es el que lleva a A02; el 215 lleva a A10 (no evaluada). Ya está aplicado en el dataset: `cwe = CWE-215;CWE-489`.
4. **API2 y API8** para credenciales y debug quedan como criterio del equipo: las páginas de API no citan CWE-798 ni CWE-489.
5. **A08 gratis.** CWE-915 lleva a A08 y a API3. Si el equipo cambia A08 por una de las evaluadas (el Excel lo deja como «reemplazo»), los fragmentos de asignación masiva ya cuentan para esa categoría.

## 3. Datos extra que respalda la tabla (para A7)

El script cruza cada carpeta de pruebas de CodeQL con la tabla y lista las que **todavía no usamos** y que corresponden a categorías evaluadas: 46 carpetas. Resumen (archivos y «marcas de alerta», que son una cota superior):

| Categoría | JavaScript | Python | Ejemplos |
|---|---|---|---|
| A01 | 7 carpetas · 58 archivos · 164 marcas | 5 · 6 · 24 | open redirect (CWE-601), CSRF (352), exposición de datos (200/201), cookie SameSite (1275) |
| A02 | 4 · 20 · 50 | 4 · 4 · 8 | XXE (611), XML bomb (776), cookie sin `Secure` / sin `HttpOnly` (614/1004) |
| A07 | 5 · 6 · 18 | 2 · 2 · 13 | certificados no validados (CWE-295: `verify=False`, host key) |
| API8 | 1 · 2 · 3 | 1 · 3 · 10 | trazas de error expuestas (CWE-209) |
| API3 | 1 · 16 · 64 | – | **contaminación de prototipos (CWE-915)**: respaldada por CWE, pero no es lo mismo que asignación masiva |
| A04 | 1 · 1 · 3 | – | |
| A05 | 3 · 24 · 312 | 12 · 22 · 71 | incluye CWE-20 y CWE-116, muy genéricos |

**Cuidado:** que la tabla respalde un CWE no basta, hay que mirar el tema. Ya vimos que el CWE-862 de JS es «contraseña vacía» y el CWE-915 de JS es contaminación de prototipos. CWE-20 («validación de entrada») es demasiado amplio para llamarlo inyección. Esto tapa parte del hueco de A02 y A07 en Python y JS, pero **no** el de API3 por asignación masiva ni el de JWT en Python: esos siguen necesitando casos controlados.

## 4. Cómo usarla en el modelo (Z5) y en la CLI

- Regla propuesta: `categorías(CWE) = todas las filas de la tabla con ese CWE`. Si un CWE no aparece en la tabla, el hallazgo queda **«pendiente de revisión»**, como pide el PDF.
- Para el Top 10 la relación es de uno a uno (un CWE, una categoría). Para API, la tabla solo cubre 22 referencias: el resto de las etiquetas de API sale del modelo.
- `tambien_en` ya trae, para cada fila, las otras categorías que citan el mismo CWE.

## 5. Cambios en el dataset v0

`cwe` ya no está vacío: viene de la fuente (CodeQL, KICS) o, para Bandit y VAmPI, de la propuesta de este documento. La columna nueva `cwe_origen` distingue `fuente` de `propuesto_a5`. No se cambió ninguna etiqueta de categoría: las decisiones de la sección 2 son del equipo.
