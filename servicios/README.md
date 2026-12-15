# F4 · Microservicios y pruebas de Stefany

Base académica para el integrador: cinco procesos Flask/Express con datos en memoria.
El reinicio borra cuentas y pedidos. No es un despliegue de producción: no incluye persistencia,
revocación de sesiones ni TLS; los puertos publicados están limitados a localhost.
El demo vulnerable sigue en `samples/demo_microservices/` para los escenarios negativos.

## Ejecutar las pruebas

Requiere Python 3.11+ y Node 22+ con npm. Desde la raíz del repositorio:

```bash
python -m venv .venv-servicios
# Linux/macOS:
source .venv-servicios/bin/activate
# Windows PowerShell: .venv-servicios\Scripts\Activate.ps1
python -m pip install -r servicios/requirements.txt
python scripts/ci/pruebas.py --etapa dev
python scripts/ci/pruebas.py --etapa test
python scripts/ci/pruebas.py --etapa main
```

El comando instala Node con `npm ci --ignore-scripts`, comprueba la sintaxis de todos los servicios,
ejecuta unitarias y levanta cinco procesos con puertos libres y secretos aleatorios para probar HTTP.
Limpia sus procesos incluso si falla una prueba. `--sin-instalar` permite repetir localmente usando
el `node_modules` ya instalado; en CI debe omitirse para verificar el lockfile.
No usa Docker ni el modelo para estas pruebas y no necesita un `.env`.

| Etapa | Controles de F4 |
|---|---|
| `dev` | Instalación reproducible de Node, compilación/sintaxis, unitarias y comunicación real |
| `test` | Lo anterior + recorrido funcional, contrato HTTP, autenticación y autorización |
| `main` | Todas las pruebas anteriores; F1/F3 deben añadir origen `test` y escaneo completo |

El código 0 significa que pasaron **estos controles**; 1 indica fallo de instalación, sintaxis,
arranque o pruebas. No representa el resultado del modelo. Sus 90 pruebas originales se ejecutan
aparte con `python -m unittest discover -s tests -v` en el entorno del modelo.

## Levantar los servicios con Docker

Crear `servicios/.env` a partir de `.env.example` y completar `JWT_SECRET` con la salida de:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose -f servicios/docker-compose.yml up --build -d
docker compose -f servicios/docker-compose.yml ps
docker compose -f servicios/docker-compose.yml down
```

No publicar el secreto ni incluirlo en evidencias. Compose exige que esté presente y los servicios
autenticados rechazan claves menores a 32 bytes. Los contenedores usan usuario sin privilegios,
sistema de archivos de solo lectura, límites de recursos y carecen de acceso al socket Docker.
Las imágenes fijan una versión mayor; para producción conviene fijar también su digest.

## Contrato de endpoints

Todos ofrecen `GET /health` → `200 {status: "ok", service: "..."}`.
Las rutas privadas reciben `Authorization: Bearer <token>`.

| Servicio / puerto | Endpoint | Resultado |
|---|---|---|
| `auth` / 3001 | `POST /register` con `email`, `password` (12–128 caracteres) | 201, id y email; no devuelve hash |
| `auth` / 3001 | `POST /login` con credenciales registradas | 200, JWT con duración de 15 minutos; error 401 |
| `auth` / 3001 | `GET /me` | Identidad verificada; sin token válido 401 |
| `users` / 3000 | `GET /user?id=<id>` | Identidad propia 200; ajena 403 |
| `catalog` / 3002 | `GET /products?limit=20` | Lista pública, límite entero 1–50 |
| `catalog` / 3002 | `GET /products/1` | Producto con `price_cents`; inexistente 404 |
| `orders` / 5000 | `POST /orders` con `product_id` string y `quantity` entero 1–20 | 201; precio consultado por HTTP al catálogo |
| `orders` / 5000 | `GET /orders/<id>` | Solo su dueño puede leerlo; otro usuario 403 |
| `files` / 5001 | `GET /preview?id=guia` o `GET /download?id=guia` | Documento público para usuarios autenticados |

Se rechazan campos extra en pedidos para impedir que el cliente elija dueño o precio.
Los importes se expresan en centavos enteros. El catálogo usa dos productos de demostración,
sin base de datos externa. Archivos usa una lista explícita de documentos, sin construir rutas
con la petición ni descargar URLs del usuario. Las rutas peligrosas `/run` y `/reset` del demo
no forman parte de este contrato.

La clave compartida firma/verifica exclusivamente HS256, con `iss`, `aud`, `sub`, `iat` y `exp`.
Las contraseñas usan `scrypt` asíncrono con sal aleatoria; el login tiene límite de intentos.
Los límites en memoria no son cuotas distribuidas: Express permite 100 peticiones por minuto
por IP (20 intentos por minuto por IP en registro/login), mientras Flask permite 100 por minuto
en total por proceso. Se conserva esta diferencia como límite del laboratorio: en Flask un
cliente puede agotar temporalmente la cuota de los demás. No se presenta como aislamiento por
usuario ni protección distribuida. Cambiarlo requiere acordar una política común y almacenamiento
compartido si se usan varias réplicas. `/health` queda fuera de ambas cuotas para evitar que los
healthchecks consuman el cupo; los cinco servicios tienen healthcheck en Compose.
Las peticiones admiten como máximo 16 KiB y los errores no publican trazas.

Los puertos de la tabla son los que publica `docker-compose.yml`, solo en `127.0.0.1`; las pruebas automatizadas usan puertos libres para no chocar con ellos.

## Entrega a Zaith y Andrés

- F3 instala Python, Node y `servicios/requirements.txt`, y llama al comando C3 por etapa.
- F1 ejecuta `vulnminer scan servicios` con el modelo elegido y revisa hallazgos antes de aceptar S1/M6.
- El escáner actual no atribuye `common/`, pruebas ni Dockerfiles con sufijo a los cinco servicios;
  estos archivos sí se compilan/prueban. F1 debe decidir cómo cubrir el código compartido en CI.
- Un escaneo sin hallazgos no sustituye estas pruebas; el código 0 del escáner actual tampoco
  significa ausencia de vulnerabilidades. La política de bloqueo sigue siendo responsabilidad de F1.

Referencias: [seguridad en Express](https://expressjs.com/en/advanced/best-practice-security/),
[validación JWT](https://pyjwt.readthedocs.io/en/stable/api.html).
