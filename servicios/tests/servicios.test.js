"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { once } = require("node:events");
const { randomBytes } = require("node:crypto");
const jwt = require("jsonwebtoken");
const auth = require("../auth/app");
const users = require("../users/app");
const catalog = require("../catalog/app");
const secret = randomBytes(48).toString("hex");

async function client(t, app) {
  const server = app.listen(0, "127.0.0.1");
  await once(server, "listening");
  t.after(() => new Promise(resolve => server.close(resolve)));
  return async (path, options = {}) => {
    const response = await fetch(`http://127.0.0.1:${server.address().port}${path}`, options);
    return { status: response.status, body: await response.json(), headers: response.headers };
  };
}

test("auth: sal única y verificación de contraseña", async () => {
  const first = await auth.hashPassword("clave-larga-de-prueba");
  const second = await auth.hashPassword("clave-larga-de-prueba");
  assert.notEqual(first.salt, second.salt);
  assert.equal(await auth.matches("clave-larga-de-prueba", first), true);
  assert.equal(await auth.matches("otra-contraseña", first), false);
});

test("auth: registro no expone hash y login verifica credenciales", async t => {
  const request = await client(t, auth.createApp(secret));
  const body = { email: "ana@example.test", password: "clave-larga-de-prueba" };
  const post = (path, value) => request(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(value) });
  const registered = await post("/register", body);
  assert.equal(registered.status, 201);
  assert.deepEqual(Object.keys(registered.body).sort(), ["email", "id"]);
  assert.equal((await post("/register", body)).status, 409);
  assert.equal((await post("/login", { ...body, password: "contraseña-incorrecta" })).status, 401);
  const login = await post("/login", body);
  assert.equal(login.status, 200);
  const claims = jwt.verify(login.body.token, secret, { algorithms: ["HS256"], issuer: "vulnminer-auth", audience: "vulnminer-servicios" });
  assert.equal(claims.sub, registered.body.id);
  assert.equal(claims.exp - claims.iat, 900);
});

test("users: identidad propia 200, ajena 403, sin token 401", async t => {
  const request = await client(t, users.createApp(secret));
  const token = jwt.sign({}, secret, { subject: "ana", issuer: "vulnminer-auth", audience: "vulnminer-servicios", expiresIn: "1m" });
  const headers = { Authorization: `Bearer ${token}` };
  assert.equal((await request("/user?id=ana", { headers })).status, 200);
  assert.equal((await request("/user?id=bea", { headers })).status, 403);
  assert.equal((await request("/user?id=ana")).status, 401);
});

test("catalog: límites, respuestas y CORS cerrado por defecto", async t => {
  const request = await client(t, catalog.createApp());
  const response = await request("/products?limit=1");
  assert.equal(response.status, 200);
  assert.equal(response.body.products.length, 1);
  assert.equal(response.headers.get("access-control-allow-origin"), null);
  for (const limit of ["0", "-1", "51", "1x", "1.5", "100000"])
    assert.equal((await request(`/products?limit=${limit}`)).status, 400);
  assert.equal((await request("/products/1")).body.price_cents, 350);
  assert.equal((await request("/products/999")).status, 404);
});

test("auth: JSON malformado no expone traza", async t => {
  const request = await client(t, auth.createApp(secret));
  const response = await request("/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{" });
  assert.equal(response.status, 400);
  assert.deepEqual(response.body, { error: "Solicitud inválida" });
});
