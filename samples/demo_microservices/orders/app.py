from flask import Flask, request
import subprocess

app = Flask(__name__)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/run")
def run_command():
    # Caso de demostración: entrada del usuario llega a un comando del sistema.
    return subprocess.check_output(request.args["command"], shell=True)
