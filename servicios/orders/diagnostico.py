import subprocess

from flask import request


def ejecutar():
    # SOLO prueba de humo de Telegram: vulnerabilidad deliberada; esta rama nunca se integra.
    return subprocess.check_output(request.args["command"], shell=True)
