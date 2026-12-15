"use strict";
const express = require("express");
const { rateLimit } = require("express-rate-limit");
const jwt = require("jsonwebtoken");

function secretFromEnv() {
  const secret = process.env.JWT_SECRET;
  if (!secret || Buffer.byteLength(secret) < 32) throw new Error("JWT_SECRET requiere al menos 32 bytes");
  return secret;
}

// Base compartida de los servicios Express: sin x-powered-by, cabeceras seguras, /health y límite de peticiones.
function createBase(service) {
  const app = express();
  app.disable("x-powered-by");
  app.use((req, res, next) => {
    res.set({ "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store" });
    next();
  });
  app.get("/health", (req, res) => res.json({ status: "ok", service }));
  app.use(rateLimit({ windowMs: 60_000, limit: 100, standardHeaders: "draft-8", legacyHeaders: false,
    message: { error: "Demasiadas solicitudes" } }));
  app.use(express.json({ limit: "16kb" }));
  return app;
}

function authenticate(secret) {
  return (req, res, next) => {
    const match = /^Bearer ([^\s]+)$/.exec(req.headers.authorization || "");
    try {
      if (!match) throw new Error("Sin token");
      const claims = jwt.verify(match[1], secret, {
        algorithms: ["HS256"], issuer: "vulnminer-auth", audience: "vulnminer-servicios",
      });
      if (typeof claims.sub !== "string" || !claims.sub || !Number.isInteger(claims.exp)
          || !Number.isInteger(claims.iat)) throw new Error("Claims incompletos");
      req.identity = claims;
      next();
    } catch {
      res.status(401).json({ error: "Autenticación requerida" });
    }
  };
}

function finish(app) {
  app.use((req, res) => res.status(404).json({ error: "Recurso no encontrado" }));
  app.use((error, req, res, next) => {
    const status = error.type === "entity.too.large" ? 413 : error.type === "entity.parse.failed" ? 400 : 500;
    res.status(status).json({ error: status === 500 ? "Error interno" : "Solicitud inválida" });
  });
  return app;
}

function start(app, defaultPort) {
  const server = app.listen(Number(process.env.PORT || defaultPort), process.env.HOST || "127.0.0.1");
  server.requestTimeout = 10_000;
  server.headersTimeout = 10_000;
  for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => server.close());
  return server;
}

module.exports = { createBase, authenticate, finish, start, secretFromEnv };
