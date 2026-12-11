# F4 · Validación local del 11-dic-2026

Esta evidencia corresponde a pruebas locales de F4, no a los escenarios E01–E12 en Actions.
Código probado: `c9b04e1` de `feature/st-f4-microservicios-pruebas` (idéntico en `servicios/`
a la preintegración utilizada). Modelo para el integrador: baseline 0.3.0.

## Pruebas por etapa

```bash
.venv-servicios/bin/python scripts/ci/pruebas.py --etapa main --sin-instalar
```

Resultado: 5 pruebas Node y 14 Python correctas. Compilación/sintaxis, pruebas unitarias,
cinco servidores HTTP reales, comunicación pedidos–catálogo, recorrido funcional, validación
de entradas, firma/caducidad/emisor/audiencia/algoritmo JWT y autorización por propietario.
`--sin-instalar` reutiliza las dependencias locales; CI debe ejecutar `npm ci` mediante el
comando sin esa opción.

## Contenedores

Se construyeron correctamente las dos imágenes desde `servicios/Dockerfile.node` y
`servicios/Dockerfile.python`. Se levantaron los cinco servicios mediante el Compose de F4
con una sobreescritura temporal que asignó puertos efímeros exclusivamente a `127.0.0.1`.
La clave JWT se generó en memoria para esta ejecución y no se guardó en el repositorio.

Comprobaciones correctas sobre los contenedores:

- `/health` devuelve 200 con el nombre esperado en auth, users, catalog, orders y files.
- Registro y login de dos usuarios; los tokens se usan sin imprimirlos.
- Un pedido del producto 2 con cantidad 3 devuelve 201, total 225 centavos y dueño correcto.
- El dueño lee el pedido; el segundo usuario recibe 403 al consultar pedido o perfil ajeno.
- La vista previa sin token devuelve 401; con token y documento permitido devuelve 200.
- La solicitud de una ruta arbitraria de archivo devuelve 404.

Los contenedores y la red temporal se retiraron al terminar. Las imágenes de prueba quedaron
en el caché local (`vulnminer-st-check-node:local`, `vulnminer-st-check-python:local`).
No se publicó ningún puerto fuera de localhost ni se modificaron otros despliegues.

Para repetir con los puertos del proyecto y una clave local propia, seguir
`servicios/README.md`: crear `.env` ignorado por Git, `docker compose -f
servicios/docker-compose.yml up --build -d`, probar el contrato HTTP y cerrar con `down`.

## Qué aún no demuestra

No prueba el bloqueo del merge, el pipeline ni el envío a Telegram. S1/M6 requiere la
evaluación de Andrés con la CLI y política nuevas: cobertura de `common/`, falso positivo
`token_type: "Bearer"` y cualquier otro hallazgo. No se afirma cero bloqueantes.
