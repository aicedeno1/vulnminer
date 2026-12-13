import subprocess

from flask import request


def ejecutar():
    # SOLO escenarios E02/E12: vulnerabilidad deliberada; esta rama nunca se integra.
    return subprocess.check_output(request.args["command"], shell=True)
