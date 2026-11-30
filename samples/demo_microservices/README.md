# samples/demo_microservices/

Proyecto de demostración con cinco microservicios (Python/Flask y JavaScript/Express) y un `docker-compose.yml` en la
raíz, con la forma del escenario del enunciado (sección 8.1). Lo escribió el equipo y **no se usó para entrenar**. Cada
servicio es un microservicio porque tiene un marcador (`requirements.txt` o `package.json`) y porque el compose lo
construye.

```bash
vulnminer scan samples/demo_microservices --format json,html --output ./reportes
```

## Vulnerabilidades puestas a propósito y qué detecta el modelo 0.3.0

Cada caso lleva un comentario «Caso de demostración». La columna «Indicador estático» es la regla de `reglas.py` que
aparece en el fragmento y coincide con la categoría del modelo.

| Servicio | Archivo y línea | Vulnerabilidad | Categoría esperada | Modelo 0.3.0 | Indicador estático |
|---|---|---|---|---|---|
| `orders` | `app.py:15` | `subprocess.check_output(..., shell=True)` con un parámetro de la petición (CWE-78) | A05 | A05 · 0,73 · CWE-78 | `ejecucion_de_comandos` |
| `files` | `app.py:17` | Ruta de archivo concatenada con `request.args` (CWE-22) | A01 | A01 · 0,85 · CWE-22 | `ruta_desde_la_peticion` |
| `files` | `app.py:23` | `requests.get(request.args["url"])` (SSRF, CWE-918) | A01, API7 | A01 + API7 · 0,71 · CWE-918 | `peticion_a_url_del_usuario` |
| `auth` | `app.js:13` | Contraseñas con MD5 (CWE-327) | A04 | A04 · 0,73 · CWE-327 | `cripto_debil` |
| `auth` | `app.js:18` | Token de recuperación con `Math.random` (CWE-338) | A04 | A04 · 0,73 · CWE-338 | `aleatorio_inseguro` |
| `auth` | `app.js:32` | `jwt.decode` sin verificar la firma (CWE-347) | A07, API2 | A07 + API2 (+ API4) · 0,60 · CWE-347 | `jwt_sin_verificar` |
| `catalog` | `app.js:9` | `app.use(cors())`: CORS abierto (CWE-942) | A02, API8 | A02 + API8 · 0,71 · CWE-942 | `cors_abierto` |
| `catalog` | `app.js:13` | `LIMIT` que decide el cliente, sin máximo (CWE-770) | API4 | API4 (+ A05) · 0,46 · CWE-770 | `limite_desde_la_peticion` |
| `(raíz)` | `docker-compose.yml:9-11` | Contenedor `privileged` con el socket de Docker montado (CWE-250) | A02, API8 | A02 + API8 · 0,91 · CWE-250 | `contenedor_privilegiado` |
| `users` | `app.js:4-7` | Objeto por `id` sin comprobar autorización (CWE-639) | API1 (no evaluada) o A01 | A05 · 0,39: categoría equivocada | — |
| `files` | `Dockerfile` | Sin instrucción `USER`: el contenedor corre como root (CWE-250) | A02, API8 | **no lo detecta** | — |
| `auth` | `app.js:9` | Secreto de firma JWT escrito en el código (CWE-798) | A07, API2 | **no lo detecta** en esa línea | — |

Con esto, las **9 categorías evaluadas** tienen al menos un hallazgo (A01, A02, A04, A05, A07, API2, API4, API7 y
API8), que es la evidencia de cobertura que pide el enunciado para la demo. `tests/test_cli.py` lo comprueba.

## Falsos positivos (también salen en el reporte)

El escaneo da 16 hallazgos; además de los de la tabla, salen estos:

- `auth/app.js` líneas 6, 22, 26 y 37: API4. Son rutas Express que leen `req.body`. El modelo aprendió ese estilo de los
  40 casos controlados de API4 (ver `notebooks/05_explicabilidad.ipynb`). La ruta `/login` (línea 37) usa el secreto
  escrito en el código y sale también como A07/API2.
- `catalog/app.js:19`: A05 en una consulta **parametrizada**, que es segura.
- `files/app.py:2`: A01 en las líneas `import`.

Ninguno de esos falsos positivos tiene un indicador estático que coincida: es la señal para descartarlos primero al
revisar.

**Estado de verificación.** Con la regla de `pendiente de revisión` (el modelo duda y ninguna regla estática lo
confirma), quedan pendientes `files/app.py:2` (los `import`) y el hallazgo de `users`, que sale con la categoría
equivocada. Los 9 aciertos y los otros 5 hallazgos salen como `potencial (requiere verificación)`. Los 4 falsos
positivos API4 de `auth` no quedan pendientes, porque el modelo los da con mucha seguridad.
