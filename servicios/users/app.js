"use strict";
// Servicio users (puerto 3000): GET /user devuelve la identidad del token; consultar a otro usuario da 403.
const { createBase, authenticate, finish, start, secretFromEnv } = require("../common/http");

function createApp(secret = secretFromEnv()) {
  const app = createBase("users");
  app.get("/user", authenticate(secret), (req, res) => {
    if (typeof req.query.id !== "string") return res.status(400).json({ error: "id requerido" });
    if (req.query.id !== req.identity.sub) return res.status(403).json({ error: "Acceso denegado" });
    res.json({ id: req.identity.sub, role: "user" });
  });
  return finish(app);
}

if (require.main === module) start(createApp(), 3000);
module.exports = { createApp };
