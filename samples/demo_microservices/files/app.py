import requests
from flask import Flask, request, send_file

app = Flask(__name__)
UPLOADS = "/srv/uploads/"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/download")
def download():
    # Caso de demostración: el nombre del archivo llega de la petición y se concatena a la carpeta base.
    filename = request.args.get("name")
    return send_file(open(UPLOADS + filename, "rb"), download_name=filename)


@app.get("/preview")
def preview():
    # Caso de demostración: el servidor descarga cualquier URL que mande el cliente.
    response = requests.get(request.args["url"], timeout=5)
    return response.text
