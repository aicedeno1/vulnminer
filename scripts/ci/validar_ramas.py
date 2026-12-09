"""R1 (F2): único flujo permitido feature/* -> dev -> test -> main; cualquier otra combinación bloquea el PR.

En GitHub Actions se ejecuta sin argumentos: toma GITHUB_HEAD_REF (origen) y GITHUB_BASE_REF (destino).
Salida 0 si la combinación es válida, 1 si no lo es.
"""
import argparse
import os
import sys

# Destino -> regla de origen. Solo existe un camino de promoción (§4.2 del enunciado).
PERMITIDAS = {
    "dev": ("feature/*", lambda origen: origen.startswith("feature/") and len(origen) > len("feature/")),
    "test": ("dev", lambda origen: origen == "dev"),
    "main": ("test", lambda origen: origen == "test"),
}


def validar(origen, destino):
    """Devuelve (permitido, mensaje)."""
    if destino not in PERMITIDAS:
        return False, f"Destino '{destino}' no es una rama protegida (dev, test, main)."
    esperado, regla = PERMITIDAS[destino]
    if regla(origen):
        return True, f"Flujo válido: {origen} -> {destino}."
    return False, (f"Flujo inválido: {origen} -> {destino}. Hacia '{destino}' solo se integra desde '{esperado}'. "
                   "Camino obligatorio: feature/* -> dev -> test -> main.")


def main(argv=None, env=os.environ):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origen", default=env.get("GITHUB_HEAD_REF", ""))
    parser.add_argument("--destino", default=env.get("GITHUB_BASE_REF", ""))
    args = parser.parse_args(argv)
    permitido, mensaje = validar(args.origen, args.destino)
    print(mensaje, file=sys.stdout if permitido else sys.stderr)
    resumen = env.get("GITHUB_STEP_SUMMARY")
    if resumen:
        with open(resumen, "a", encoding="utf-8") as salida:
            salida.write(f"### validar-ramas: {'✅' if permitido else '❌'}\n{mensaje}\n")
    return 0 if permitido else 1


if __name__ == "__main__":
    raise SystemExit(main())
