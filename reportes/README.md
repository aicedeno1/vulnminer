# reportes/

Carpeta de salida por defecto de `vulnminer scan` (`--output ./reportes`). Ahí quedan `reporte.json` y `reporte.html`.
Esos dos archivos no se versionan (están en `.gitignore`). Si quieres guardar un ejemplo en git, cópialo con otro
nombre.

Qué trae cada hallazgo del JSON: los 13 campos mínimos (id, microservicio, archivo, líneas, descripción, evidencia,
categorías OWASP y API, CWE, confianza, severidad y su justificación, recomendación y estado de verificación) más la
línea señalada, el fragmento completo, los `indicadores_estaticos` (reglas de análisis estático complementario) y,
opcionalmente, `explicacion_tokens`. El reporte trae además `resumen_por_categoria` (hallazgos por categoría y
microservicio, con las 20 categorías y su estado). Detalle en el
[`README`](../README.md) principal.
