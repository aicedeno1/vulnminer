"use strict";
const { createBase, finish, start } = require("../common/http");
// Catálogo de ejemplo en memoria: solo lectura, sin estado compartido.
const PRODUCTS = Object.freeze([
  Object.freeze({ id: "1", name: "Cuaderno", price_cents: 350 }),
  Object.freeze({ id: "2", name: "Lápiz", price_cents: 75 }),
]);

function createApp() {
  const app = createBase("catalog");
  app.get("/products", (req, res) => {
    const raw = req.query.limit === undefined ? "20" : req.query.limit;
    if (typeof raw !== "string" || !/^[1-9]\d?$/.test(raw) || Number(raw) > 50)
      return res.status(400).json({ error: "limit debe estar entre 1 y 50" });
    res.json({ products: PRODUCTS.slice(0, Number(raw)) });
  });
  app.get("/products/:id", (req, res) => {
    const product = PRODUCTS.find(item => item.id === req.params.id);
    if (!product) return res.status(404).json({ error: "Producto no encontrado" });
    res.json(product);
  });
  return finish(app);
}

if (require.main === module) start(createApp(), 3002);
module.exports = { createApp };
// Comentario inofensivo para la demostracion.
