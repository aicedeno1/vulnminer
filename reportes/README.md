# reportes/

Carpeta de salida por defecto de `vulnminer scan` (`--output ./reportes`). Ahí quedan `reporte.json` y `reporte.html`.
Esos dos archivos no se versionan (están en `.gitignore`). Si quieres guardar un ejemplo en git, cópialo con otro
nombre.

Qué trae cada hallazgo del JSON: los 13 campos mínimos (id, microservicio, archivo, líneas, descripción, evidencia,
categorías OWASP y API, CWE, confianza, severidad y su justificación, recomendación y estado de verificación) más la
línea señalada, el fragmento completo y, opcionalmente, `explicacion_tokens`. Detalle en el
[`README`](../README.md) principal.
