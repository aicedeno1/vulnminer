const express = require("express");
const app = express();

app.get("/user", (req, res) => {
  // Caso de demostración: el objeto se obtiene sin comprobar autorización.
  res.json({ id: req.query.id, role: "user" });
});

app.listen(3000);
