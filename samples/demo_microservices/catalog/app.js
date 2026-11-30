const cors = require("cors");
const express = require("express");
const { Pool } = require("pg");

const app = express();
const db = new Pool();

// Caso de demostración: CORS abierto a cualquier origen.
app.use(cors());

app.get("/products", async (req, res) => {
  // Caso de demostración: el cliente decide cuántas filas devuelve la consulta, sin máximo.
  const limit = parseInt(req.query.limit);
  const result = await db.query("SELECT id, name, price FROM products LIMIT $1", [limit]);
  res.json(result.rows);
});

app.get("/products/:id", async (req, res) => {
  const result = await db.query("SELECT id, name, price FROM products WHERE id = $1", [req.params.id]);
  res.json(result.rows[0] || null);
});

app.listen(3002);
