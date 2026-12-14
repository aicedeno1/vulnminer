"""Contrato C3 de F4: build, unitarias e integración; test/main suman pruebas HTTP completas."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
SERVICES = ROOT / "servicios"


def run(command):
    print("+ " + " ".join(map(str, command)), flush=True)
    subprocess.run(command, cwd=SERVICES, check=True, timeout=180)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--etapa", required=True, choices=("dev", "test", "main"))
    parser.add_argument("--sin-instalar", action="store_true", help="reutilizar node_modules local; CI debe omitirlo")
    args = parser.parse_args(argv)
    try:
        node, npm = shutil.which("node"), shutil.which("npm")
        if not node or not npm:
            raise RuntimeError("Se requiere Node >=22 y npm")
        if not args.sin_instalar:
            run([npm, "ci", "--ignore-scripts", "--no-fund"])
        run([sys.executable, "-m", "compileall", "-q", "common", "orders", "files", "tests"])
        for directory in ("common", "auth", "users", "catalog", "tests"):
            for file in sorted((SERVICES / directory).glob("*.js")):
                run([node, "--check", str(file)])
        run([node, "--test", str(SERVICES / "tests" / "servicios.test.js")])
        # La ruta es explícita para que funcione desde cualquier directorio y en Windows/Linux.
        sys.path[:0] = [str(SERVICES), str(SERVICES / "tests")]
        from test_http import HttpServices
        loader = unittest.TestLoader()
        suite = loader.discover(str(SERVICES / "tests"), pattern="test_unitarios.py")
        for name in loader.getTestCaseNames(HttpServices):
            if args.etapa != "dev" or name.startswith("test_integracion_"):
                suite.addTest(HttpServices(name))
        print(f"Etapa {args.etapa}: {suite.countTestCases()} pruebas Python", flush=True)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    except (OSError, RuntimeError, subprocess.SubprocessError, ImportError) as error:
        print(f"F4: no se pudieron completar los controles: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
