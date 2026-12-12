"""Contrato JWT compartido con Express; límites y respuestas sin trazas."""
import os
import time
from collections import deque
from functools import wraps
from threading import Lock

import jwt
from flask import Flask, g, request
from werkzeug.exceptions import HTTPException


def secret_from_env():
    secret = os.environ.get("JWT_SECRET", "")
    if len(secret.encode()) < 32:
        raise ValueError("JWT_SECRET requiere al menos 32 bytes")
    return secret


def base_app(service):
    app = Flask(service)
    app.config.update(MAX_CONTENT_LENGTH=16 * 1024, DEBUG=False)
    recent = deque()
    lock = Lock()

    @app.before_request
    def limit_requests():
        if request.path == "/health":
            return None
        with lock:
            now = time.monotonic()
            while recent and recent[0] <= now - 60:
                recent.popleft()
            if len(recent) >= 100:
                return {"error": "Demasiadas solicitudes"}, 429
            recent.append(now)
        return None

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    def health():
        return {"status": "ok", "service": service}

    @app.errorhandler(Exception)
    def error_response(error):
        status = error.code if isinstance(error, HTTPException) else 500
        return {"error": "Error interno" if status == 500 else "Solicitud inválida"}, status

    return app


def authenticate(secret):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            parts = request.headers.get("Authorization", "").split()
            try:
                if len(parts) != 2 or parts[0] != "Bearer":
                    raise jwt.InvalidTokenError()
                claims = jwt.decode(parts[1], secret, algorithms=["HS256"], issuer="vulnminer-auth",
                                    audience="vulnminer-servicios", options={"require": ["exp", "iat", "sub"]})
                if (not isinstance(claims["sub"], str) or not claims["sub"]
                        or type(claims["exp"]) is not int or type(claims["iat"]) is not int):
                    raise jwt.InvalidTokenError()
            except jwt.InvalidTokenError:
                return {"error": "Autenticación requerida"}, 401
            g.identity = claims
            return view(*args, **kwargs)
        return wrapped
    return decorate
