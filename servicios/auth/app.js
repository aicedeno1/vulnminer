"use strict";
const { randomBytes, randomUUID, scrypt, timingSafeEqual } = require("node:crypto");
const { promisify } = require("node:util");
const jwt = require("jsonwebtoken");
const { rateLimit } = require("express-rate-limit");
const { createBase, authenticate, finish, start, secretFromEnv } = require("../common/http");
const derive = promisify(scrypt);

async function hashPassword(password) {
  const salt = randomBytes(16).toString("hex");
  const hash = await derive(password, salt, 64);
  return { salt, hash };
}

async function matches(password, saved) {
  const candidate = await derive(password, saved.salt, 64);
  return timingSafeEqual(candidate, saved.hash);
}

function credentials(body) {
  return body && typeof body.email === "string" && body.email.length <= 120
    && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email)
    && typeof body.password === "string" && body.password.length >= 12 && body.password.length <= 128;
}

function createApp(secret = secretFromEnv()) {
  const app = createBase("auth");
  const users = new Map();
  const dummy = hashPassword(randomBytes(24).toString("hex"));
  app.use(["/register", "/login"], rateLimit({ windowMs: 60_000, limit: 20,
    standardHeaders: "draft-8", legacyHeaders: false, message: { error: "Demasiados intentos" } }));

  app.post("/register", async (req, res) => {
    if (!credentials(req.body)) return res.status(400).json({ error: "Credenciales inválidas" });
    const email = req.body.email.toLowerCase();
    if (users.has(email)) return res.status(409).json({ error: "Cuenta existente" });
    if (users.size >= 1000) return res.status(503).json({ error: "Capacidad alcanzada" });
    const user = { id: randomUUID() };
    users.set(email, user); // Reserva antes del await para impedir altas concurrentes duplicadas.
    try { user.password = await hashPassword(req.body.password); }
    catch (error) { users.delete(email); throw error; }
    res.status(201).json({ id: user.id, email });
  });

  app.post("/login", async (req, res) => {
    if (!credentials(req.body)) return res.status(401).json({ error: "Credenciales inválidas" });
    const user = users.get(req.body.email.toLowerCase());
    const valid = await matches(req.body.password, user?.password || await dummy);
    if (!user?.password || !valid) return res.status(401).json({ error: "Credenciales inválidas" });
    const token = jwt.sign({}, secret, { algorithm: "HS256", subject: user.id, expiresIn: "15m",
      issuer: "vulnminer-auth", audience: "vulnminer-servicios" });
    res.json({ token, token_type: "Bearer", expires_in: 900 });
  });
  app.get("/me", authenticate(secret), (req, res) => res.json({ id: req.identity.sub }));
  return finish(app);
}

if (require.main === module) start(createApp(), 3001);
module.exports = { createApp, hashPassword, matches };
