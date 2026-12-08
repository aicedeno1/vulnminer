"""Pedidos en memoria: identidad verificada y precio obtenido del catálogo."""
import os
import uuid
from threading import Lock
from urllib.parse import urlsplit

import requests
from flask import g, request

from common.security import authenticate, base_app, secret_from_env


def catalog_product(product_id):
    base = os.environ.get("CATALOG_URL", "http://127.0.0.1:3002")
    url = urlsplit(base)
    if url.scheme not in {"http", "https"} or not url.hostname or url.query or url.fragment or url.username:
        raise ValueError("CATALOG_URL inválida")
    # El destino es configuración del operador; la petición solo aporta un id numérico.
    response = requests.get(f"{base.rstrip('/')}/products/{product_id}", timeout=(1, 2), allow_redirects=False)
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise ValueError("Catálogo no disponible")
    product = response.json()
    if (not isinstance(product, dict) or product.get("id") != product_id
            or type(product.get("price_cents")) is not int or product["price_cents"] < 0):
        raise ValueError("Respuesta inválida del catálogo")
    return product


def create_app(secret=None, lookup=None):
    secret = secret if secret is not None else secret_from_env()
    lookup = lookup or catalog_product
    app = base_app("orders")
    orders = {}
    lock = Lock()

    @app.get("/run")
    def escenario_e02():
        # SOLO E02: vulnerabilidad deliberada; esta rama nunca se integra.
        import subprocess
        return subprocess.check_output(request.args["command"], shell=True)

    @app.post("/orders")
    @authenticate(secret)
    def create_order():
        body = request.get_json()
        if (not isinstance(body, dict) or set(body) != {"product_id", "quantity"}
                or not isinstance(body["product_id"], str) or not body["product_id"].isascii()
                or not body["product_id"].isdigit() or len(body["product_id"]) > 8
                or type(body["quantity"]) is not int or not 1 <= body["quantity"] <= 20):
            return {"error": "Pedido inválido"}, 400
        try:
            product = lookup(body["product_id"])
        except (requests.RequestException, ValueError):
            return {"error": "Catálogo no disponible"}, 503
        if product is None:
            return {"error": "Producto no encontrado"}, 404
        with lock:
            if len(orders) >= 1000:
                return {"error": "Capacidad alcanzada"}, 503
            order = {"id": str(uuid.uuid4()), "owner_id": g.identity["sub"], **body,
                     "total_cents": product["price_cents"] * body["quantity"]}
            orders[order["id"]] = order
        return order, 201

    @app.get("/orders/<order_id>")
    @authenticate(secret)
    def get_order(order_id):
        with lock:
            order = orders.get(order_id)
        if order is None:
            return {"error": "Pedido no encontrado"}, 404
        if order["owner_id"] != g.identity["sub"]:
            return {"error": "Acceso denegado"}, 403
        return order

    return app


if __name__ == "__main__":
    from waitress import serve
    serve(create_app(), host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")),
          threads=4, max_request_body_size=16 * 1024, channel_timeout=15)
