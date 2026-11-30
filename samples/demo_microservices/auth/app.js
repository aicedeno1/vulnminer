const crypto = require("crypto");
const express = require("express");
const jwt = require("jsonwebtoken");

const app = express();
app.use(express.json());

// Caso de demostración: secreto de firma escrito en el código.
const JWT_SECRET = "s3cr3t-signing-key-2024";

// Caso de demostración: contraseñas guardadas con MD5.
function hashPassword(password) {
  return crypto.createHash("md5").update(password).digest("hex");
}

// Caso de demostración: token de recuperación generado con Math.random.
function newResetToken() {
  return Math.random().toString(36).substring(2);
}

app.post("/register", (req, res) => {
  res.status(201).json({ user: req.body.email, hash: hashPassword(req.body.password) });
});

app.post("/reset", (req, res) => {
  res.json({ email: req.body.email, resetToken: newResetToken() });
});

app.get("/me", (req, res) => {
  // Caso de demostración: el token se decodifica pero nunca se verifica la firma.
  const token = req.headers.authorization.split(" ")[1];
  const payload = jwt.decode(token);
  res.json({ user: payload.sub, admin: payload.admin });
});

app.post("/login", (req, res) => {
  const token = jwt.sign({ sub: req.body.email }, JWT_SECRET, { expiresIn: "1h" });
  res.json({ token });
});

app.listen(3001);
