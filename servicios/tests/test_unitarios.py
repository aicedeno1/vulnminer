"""Reglas de cada servicio Python, sin levantar procesos ni depender de red."""
import secrets
import time
import unittest
from unittest.mock import patch, Mock

import jwt
import requests

from files.app import create_app as files_app
from orders.app import create_app as orders_app, catalog_product


class ServiciosPython(unittest.TestCase):
    def setUp(self):
        self.secret = secrets.token_urlsafe(48)
        self.headers = {"Authorization": "Bearer " + self.token("ana")}
        self.lookup = Mock(return_value={"id": "1", "price_cents": 350})
        self.orders = orders_app(self.secret, self.lookup).test_client()
        self.files = files_app(self.secret).test_client()

    def token(self, user):
        return jwt.encode({"sub": user, "iat": int(time.time()), "exp": int(time.time()) + 60,
                           "iss": "vulnminer-auth", "aud": "vulnminer-servicios"}, self.secret, algorithm="HS256")

    def test_pedido_calcula_precio_del_catalogo(self):
        response = self.orders.post("/orders", json={"product_id": "1", "quantity": 2}, headers=self.headers)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["total_cents"], 700)
        self.assertEqual(response.json["owner_id"], "ana")
        self.lookup.assert_called_once_with("1")

    def test_otro_usuario_no_lee_pedido(self):
        order = self.orders.post("/orders", json={"product_id": "1", "quantity": 1}, headers=self.headers).json
        response = self.orders.get("/orders/" + order["id"], headers={"Authorization": "Bearer " + self.token("bea")})
        self.assertEqual(response.status_code, 403)

    def test_rechaza_campos_adicionales_tipos_y_limites(self):
        for body in [{"product_id": "1", "quantity": True}, {"product_id": "../1", "quantity": 1},
                     {"product_id": "1", "quantity": 21}, {"product_id": "1", "quantity": 1, "owner_id": "bea"}, []]:
            with self.subTest(body=body):
                self.assertEqual(self.orders.post("/orders", json=body, headers=self.headers).status_code, 400)
        self.lookup.assert_not_called()

    def test_caida_del_catalogo_es_503_sin_traza(self):
        self.lookup.side_effect = requests.Timeout("detalle privado")
        response = self.orders.post("/orders", json={"product_id": "1", "quantity": 1}, headers=self.headers)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("privado", response.text)

    def test_cliente_catalogo_limita_tiempo_y_no_sigue_redirecciones(self):
        with patch("orders.app.requests.get") as get:
            get.return_value = Mock(status_code=302)
            with self.assertRaises(ValueError):
                catalog_product("1")
            self.assertFalse(get.call_args.kwargs["allow_redirects"])
            self.assertEqual(get.call_args.kwargs["timeout"], (1, 2))

    def test_archivos_rechazan_ruta_y_url_arbitrarias(self):
        for url in ["/download?id=../../etc/passwd", "/preview?url=http://127.0.0.1", "/download?name=guia.txt"]:
            with self.subTest(url=url):
                self.assertEqual(self.files.get(url, headers=self.headers).status_code, 404)

    def test_documento_permitido_requiere_autenticacion(self):
        self.assertEqual(self.files.get("/preview?id=guia").status_code, 401)
        response = self.files.get("/preview?id=guia", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertIn("DevSecOps", response.json["text"])
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_error_interno_no_publica_detalles(self):
        self.lookup.side_effect = RuntimeError("detalle privado")
        response = self.orders.post("/orders", json={"product_id": "1", "quantity": 1}, headers=self.headers)
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json, {"error": "Error interno"})


if __name__ == "__main__":
    unittest.main()
