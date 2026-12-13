# E11 · Rechazo de push directo

Stefany · 13 de diciembre de 2026, 11:41 (UTC−5)

## Procedimiento y resultado esperado

Se verificó que las reglas efectivas de cada rama exigían un PR y checks obligatorios.
Para cada destino se creó un commit vacío con el mismo árbol y el último commit remoto como padre.
Se intentó un push normal, sin forzar. Se esperaba un rechazo del servidor por exigir PR.

## Resultado obtenido

| Rama | Respuesta | Evidencia |
|---|---|---|
| `dev` | GH013 | [Salida de Git](dev.txt) |
| `test` | GH013 | [Salida de Git](test.txt) |
| `main` | GH013 | [Salida de Git](main.txt) |

**Escenario superado.** GitHub exigió un PR y los cinco checks en las tres ramas. Ningún commit de prueba llegó al destino. El rechazo ocurrió antes de ejecutar Actions.
