# samples/demo_microservices/

Proyecto de demostración con dos microservicios. Cada carpeta es un microservicio porque tiene un marcador
(`requirements.txt` o `package.json`).

| Servicio | Archivo | Vulnerabilidad puesta a propósito |
|---|---|---|
| `orders/` (Flask) | `app.py`, función `run_command` | Inyección de comandos: un parámetro de la petición llega a `subprocess.check_output(..., shell=True)` (CWE-78 → A05:2025) |
| `users/` (Express) | `app.js`, ruta `/user` | Acceso a un objeto por `id` sin comprobar autorización (CWE-639; API1:2023, que el modelo no evalúa, o A01:2025) |

```bash
vulnminer scan samples/demo_microservices --format json,html --output ./reportes
```

Con el modelo 0.3.0 salen 2 hallazgos:

- `orders/app.py`, A05:2025 con confianza 0,73: es el acierto esperado.
- `users/app.js`, A05:2025 con confianza 0,39. La vulnerabilidad existe, pero la categoría no es la correcta. Los tokens de
  la explicación (`id`, `res`, `req.query.id`) son genéricos.

El modelo 0.2.0 daba además 3 falsos A02/API8.
