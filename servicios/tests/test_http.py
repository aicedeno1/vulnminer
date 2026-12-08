"""Pruebas por HTTP real: cinco procesos, puertos libres y secretos efímeros."""
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import jwt

ROOT = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Stack:
    def __init__(self):
        self.secret = secrets.token_urlsafe(48)
        self.ports = {}
        for service in ("catalog", "auth", "users", "orders", "files"):
            port = free_port()
            while port in self.ports.values():
                port = free_port()
            self.ports[service] = port
        self.processes = []
        self.logs = []

    def start(self):
        try:
            for service, port in self.ports.items():
                command = ([shutil.which("node") or "node", f"{service}/app.js"] if service in {"auth", "users", "catalog"}
                           else [sys.executable, "-m", f"{service}.app"])
                env = {**os.environ, "JWT_SECRET": self.secret, "PORT": str(port), "HOST": "127.0.0.1",
                       "CATALOG_URL": f"http://127.0.0.1:{self.ports['catalog']}", "PYTHONPATH": str(ROOT)}
                log = tempfile.TemporaryFile(mode="w+b")
                self.logs.append(log)
                process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=log)
                self.processes.append(process)
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    if process.poll() is not None:
                        log.seek(0)
                        raise RuntimeError(f"No arrancó {service}: " + log.read().decode(errors="replace"))
                    try:
                        if self.request(service, "/health")[0] == 200:
                            break
                    except (URLError, TimeoutError, ConnectionError):
                        pass
                    time.sleep(0.05)
                else:
                    raise RuntimeError(f"Timeout esperando /health de {service}")
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        for process in reversed(self.processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        for log in self.logs:
            log.close()

    def request(self, service, path, method="GET", body=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        request = Request(f"http://127.0.0.1:{self.ports[service]}{path}", method=method, headers=headers,
                          data=json.dumps(body).encode() if body is not None else None)
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            raw = response.read().decode()
            return response.status, json.loads(raw) if "application/json" in response.headers.get("Content-Type", "") else raw

    def register(self):
        credentials = {"email": secrets.token_hex(5) + "@example.test", "password": secrets.token_urlsafe(24)}
        status, user = self.request("auth", "/register", "POST", credentials)
        if status != 201:
            raise AssertionError((status, user))
        status, session = self.request("auth", "/login", "POST", credentials)
        if status != 200:
            raise AssertionError((status, session))
        return user["id"], session["token"]


class HttpServices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = Stack().start()
        cls.addClassCleanup(cls.stack.close)
        cls.user, cls.token = cls.stack.register()
        cls.other, cls.other_token = cls.stack.register()

    def test_integracion_health_de_cinco_servicios(self):
        for service in self.stack.ports:
            with self.subTest(service=service):
                self.assertEqual(self.stack.request(service, "/health"), (200, {"status": "ok", "service": service}))

    def test_integracion_pedido_consulta_catalogo_real(self):
        status, order = self.stack.request("orders", "/orders", "POST", {"product_id": "2", "quantity": 3}, self.token)
        self.assertEqual(status, 201)
        self.assertEqual(order["total_cents"], 226)  # E09: fallo deliberado; no integrar.
        self.assertEqual(order["owner_id"], self.user)

    def test_funcional_registro_compra_lectura_documento(self):
        user, token = self.stack.register()
        status, products = self.stack.request("catalog", "/products?limit=1")
        self.assertEqual(status, 200)
        status, order = self.stack.request("orders", "/orders", "POST",
                                           {"product_id": products["products"][0]["id"], "quantity": 2}, token)
        self.assertEqual(status, 201)
        self.assertEqual(self.stack.request("orders", "/orders/" + order["id"], token=token), (200, order))
        self.assertEqual(self.stack.request("users", "/user?id=" + user, token=token)[0], 200)
        status, document = self.stack.request("files", "/download?id=guia", token=token)
        self.assertEqual(status, 200)
        self.assertIn("DevSecOps", document)

    def test_api_codigos_y_validacion(self):
        for service, path, expected in [("catalog", "/products?limit=999", 400), ("catalog", "/products/999", 404),
                                        ("files", "/preview?url=http://localhost", 404),
                                        ("files", "/download?id=..%2F..%2Fetc%2Fpasswd", 404)]:
            with self.subTest(path=path):
                self.assertEqual(self.stack.request(service, path, token=self.token)[0], expected)
        self.assertEqual(self.stack.request("orders", "/orders", "POST",
                         {"product_id": "999", "quantity": 1}, self.token)[0], 404)

    def test_autenticacion_sin_token_y_permisos_ajenos(self):
        for service, path in [("auth", "/me"), ("users", "/user?id=" + self.user),
                              ("orders", "/orders/1"), ("files", "/preview?id=guia")]:
            with self.subTest(service=service):
                self.assertEqual(self.stack.request(service, path)[0], 401)
        self.assertEqual(self.stack.request("users", "/user?id=" + self.user, token=self.other_token)[0], 403)
        status, order = self.stack.request("orders", "/orders", "POST", {"product_id": "1", "quantity": 1}, self.token)
        self.assertEqual(status, 201)
        self.assertEqual(self.stack.request("orders", "/orders/" + order["id"], token=self.other_token)[0], 403)

    def test_autenticacion_rechaza_firma_expiracion_emisor_audiencia_y_algoritmo(self):
        now = int(time.time())
        claims = {"sub": self.user, "iat": now, "exp": now + 60, "iss": "vulnminer-auth", "aud": "vulnminer-servicios"}
        bad_tokens = [jwt.encode(claims, secrets.token_urlsafe(48), algorithm="HS256"),
                      jwt.encode({**claims, "exp": now - 1}, self.stack.secret, algorithm="HS256"),
                      jwt.encode({**claims, "iss": "otro"}, self.stack.secret, algorithm="HS256"),
                      jwt.encode({**claims, "aud": "otro"}, self.stack.secret, algorithm="HS256"),
                      jwt.encode({k: v for k, v in claims.items() if k != "exp"}, self.stack.secret, algorithm="HS256"),
                      jwt.encode(claims, self.stack.secret, algorithm="HS384"), "malformado"]
        for token in bad_tokens:
            for service, path in [("auth", "/me"), ("users", "/user?id=" + self.user),
                                  ("files", "/preview?id=guia"), ("orders", "/orders/1")]:
                with self.subTest(service=service, variant=bad_tokens.index(token)):
                    self.assertEqual(self.stack.request(service, path, token=token)[0], 401)


if __name__ == "__main__":
    unittest.main()
