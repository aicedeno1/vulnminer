"""Documentos permitidos por identificador: no recibe rutas ni URLs arbitrarias."""
import os
from pathlib import Path

from flask import request, send_file

from common.security import authenticate, base_app, secret_from_env

DOCUMENTS = {"guia": Path(__file__).resolve().parent / "documents" / "guia.txt"}


def create_app(secret=None):
    secret = secret if secret is not None else secret_from_env()
    app = base_app("files")

    @app.get("/download")
    @authenticate(secret)
    def download():
        document = DOCUMENTS.get(request.args.get("id"))
        if document is None:
            return {"error": "Documento no encontrado"}, 404
        return send_file(document, as_attachment=True, download_name=document.name)

    @app.get("/preview")
    @authenticate(secret)
    def preview():
        document = DOCUMENTS.get(request.args.get("id"))
        if document is None:
            return {"error": "Documento no encontrado"}, 404
        return {"id": request.args["id"], "text": document.read_text(encoding="utf-8")}

    return app


if __name__ == "__main__":
    from waitress import serve
    serve(create_app(), host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5001")),
          threads=4, max_request_body_size=16 * 1024, channel_timeout=15)
