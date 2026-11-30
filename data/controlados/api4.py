"""Casos controlados de API4:2023 (consumo ilimitado de recursos) para el dataset v1 (tarea A7).

Cada caso es un PAR: la versión vulnerable y su corrección, escritas por el equipo imitando código de microservicios
(Flask, FastAPI, Express). Es DATO, no código que se ejecute: `scripts/construir_dataset_v1.py` lo lee como texto.
CWE-770 (asignación sin límites) o CWE-400 (consumo de recursos no controlado), los dos de API4 según
docs/owasp/tabla_cwe_owasp.csv. Los nombres evitan palabras que delaten la etiqueta (bad, safe, vuln…).
"""

CASOS = [
    # ------------------------------------------------------------------------------------------- Python
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@app.route("/api/orders")
def list_orders():
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 20))
    rows = Order.query.order_by(Order.id).offset((page - 1) * per_page).limit(per_page).all()
    return jsonify([o.to_dict() for o in rows])
''', corregido='''
MAX_PER_PAGE = 100

@app.route("/api/orders")
def list_orders():
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(int(request.args.get("per_page", 20)), MAX_PER_PAGE)
    rows = Order.query.order_by(Order.id).offset((page - 1) * per_page).limit(per_page).all()
    return jsonify([o.to_dict() for o in rows])
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@router.get("/products")
def search_products(q: str, db: Session = Depends(get_db)):
    items = db.query(Product).filter(Product.name.ilike(f"%{q}%")).all()
    return [ProductOut.from_orm(p) for p in items]
''', corregido='''
@router.get("/products")
def search_products(q: str, skip: int = 0, limit: int = Query(25, le=100), db: Session = Depends(get_db)):
    items = db.query(Product).filter(Product.name.ilike(f"%{q}%")).offset(skip).limit(limit).all()
    return [ProductOut.from_orm(p) for p in items]
'''),
    dict(lenguaje="python", cwe="CWE-400", vulnerable='''
@app.route("/upload", methods=["POST"])
def upload_avatar():
    data = request.get_data()
    path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}.png")
    with open(path, "wb") as fh:
        fh.write(data)
    return {"path": path}, 201
''', corregido='''
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

@app.route("/upload", methods=["POST"])
def upload_avatar():
    if request.content_length is None or request.content_length > app.config["MAX_CONTENT_LENGTH"]:
        abort(413)
    data = request.get_data()
    path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}.png")
    with open(path, "wb") as fh:
        fh.write(data)
    return {"path": path}, 201
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@app.post("/api/users/bulk")
def create_users():
    payload = request.get_json()
    created = []
    for item in payload["users"]:
        user = User(email=item["email"], name=item.get("name"))
        db.session.add(user)
        created.append(user)
    db.session.commit()
    return jsonify(count=len(created)), 201
''', corregido='''
BULK_MAX = 200

@app.post("/api/users/bulk")
def create_users():
    payload = request.get_json()
    users = payload.get("users", [])
    if len(users) > BULK_MAX:
        return jsonify(error=f"at most {BULK_MAX} users per request"), 413
    created = []
    for item in users:
        user = User(email=item["email"], name=item.get("name"))
        db.session.add(user)
        created.append(user)
    db.session.commit()
    return jsonify(count=len(created)), 201
'''),
    dict(lenguaje="python", cwe="CWE-400", vulnerable='''
def fetch_exchange_rates(base):
    resp = requests.get(f"{RATES_URL}/latest", params={"base": base})
    resp.raise_for_status()
    return resp.json()["rates"]
''', corregido='''
def fetch_exchange_rates(base):
    resp = requests.get(f"{RATES_URL}/latest", params={"base": base}, timeout=5)
    resp.raise_for_status()
    return resp.json()["rates"]
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@app.route("/thumbnail")
def thumbnail():
    width = int(request.args["w"])
    height = int(request.args["h"])
    img = Image.open(storage.open(request.args["key"]))
    img = img.resize((width, height))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return send_file(io.BytesIO(buf.getvalue()), mimetype="image/png")
''', corregido='''
MAX_SIDE = 1024

@app.route("/thumbnail")
def thumbnail():
    width = min(int(request.args["w"]), MAX_SIDE)
    height = min(int(request.args["h"]), MAX_SIDE)
    img = Image.open(storage.open(request.args["key"]))
    img.thumbnail((width, height))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return send_file(io.BytesIO(buf.getvalue()), mimetype="image/png")
'''),
    dict(lenguaje="python", cwe="CWE-400", vulnerable='''
def import_archive(upload):
    with zipfile.ZipFile(upload) as zf:
        for name in zf.namelist():
            target = os.path.join(IMPORT_DIR, os.path.basename(name))
            with zf.open(name) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
''', corregido='''
MAX_ARCHIVE_BYTES = 50 * 1024 * 1024
MAX_ARCHIVE_FILES = 500

def import_archive(upload):
    with zipfile.ZipFile(upload) as zf:
        infos = zf.infolist()
        if len(infos) > MAX_ARCHIVE_FILES or sum(i.file_size for i in infos) > MAX_ARCHIVE_BYTES:
            raise ValueError("archive too large")
        for info in infos:
            target = os.path.join(IMPORT_DIR, os.path.basename(info.filename))
            with zf.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@app.route("/api/codes", methods=["POST"])
def generate_codes():
    count = int(request.json["count"])
    codes = [secrets.token_hex(8) for _ in range(count)]
    PromoCode.bulk_create(codes)
    return jsonify(codes=codes)
''', corregido='''
@app.route("/api/codes", methods=["POST"])
def generate_codes():
    count = int(request.json["count"])
    if not 1 <= count <= 1000:
        return jsonify(error="count must be between 1 and 1000"), 400
    codes = [secrets.token_hex(8) for _ in range(count)]
    PromoCode.bulk_create(codes)
    return jsonify(codes=codes)
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@app.route("/login", methods=["POST"])
def login():
    form = request.get_json()
    user = User.query.filter_by(email=form["email"]).first()
    if user is None or not check_password_hash(user.password_hash, form["password"]):
        return jsonify(error="invalid credentials"), 401
    return jsonify(token=issue_token(user))
''', corregido='''
limiter = Limiter(get_remote_address, app=app)

@app.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
def login():
    form = request.get_json()
    user = User.query.filter_by(email=form["email"]).first()
    if user is None or not check_password_hash(user.password_hash, form["password"]):
        return jsonify(error="invalid credentials"), 401
    return jsonify(token=issue_token(user))
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
_profile_cache = {}

def get_profile(user_id, lang):
    key = (user_id, lang)
    if key not in _profile_cache:
        _profile_cache[key] = build_profile(user_id, lang)
    return _profile_cache[key]
''', corregido='''
@functools.lru_cache(maxsize=2048)
def get_profile(user_id, lang):
    return build_profile(user_id, lang)
'''),
    dict(lenguaje="python", cwe="CWE-400", vulnerable='''
@app.route("/api/report.csv")
def export_report():
    rows = db.session.execute(text("SELECT * FROM events WHERE tenant_id = :t"), {"t": g.tenant}).fetchall()
    out = io.StringIO()
    writer = csv.writer(out)
    for row in rows:
        writer.writerow(row)
    return Response(out.getvalue(), mimetype="text/csv")
''', corregido='''
EXPORT_MAX_ROWS = 50000

@app.route("/api/report.csv")
def export_report():
    result = db.session.execute(text("SELECT * FROM events WHERE tenant_id = :t LIMIT :n"),
                                {"t": g.tenant, "n": EXPORT_MAX_ROWS})
    def generate():
        out = io.StringIO()
        writer = csv.writer(out)
        for row in result:
            writer.writerow(row)
            yield out.getvalue()
            out.seek(0)
            out.truncate(0)
    return Response(generate(), mimetype="text/csv")
'''),
    dict(lenguaje="python", cwe="CWE-400", vulnerable='''
@app.post("/api/documents")
async def store_document(request: Request):
    body = await request.body()
    doc = Document(content=body.decode("utf-8"))
    await doc.save()
    return {"id": doc.id}
''', corregido='''
MAX_BODY = 1_000_000

@app.post("/api/documents")
async def store_document(request: Request):
    size = int(request.headers.get("content-length", 0))
    if size > MAX_BODY:
        raise HTTPException(status_code=413, detail="document too large")
    body = await request.body()
    doc = Document(content=body.decode("utf-8"))
    await doc.save()
    return {"id": doc.id}
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@app.route("/api/notify", methods=["POST"])
def notify_followers():
    data = request.get_json()
    for follower_id in data["followers"]:
        threading.Thread(target=send_push, args=(follower_id, data["message"])).start()
    return "", 202
''', corregido='''
executor = ThreadPoolExecutor(max_workers=8)
MAX_RECIPIENTS = 500

@app.route("/api/notify", methods=["POST"])
def notify_followers():
    data = request.get_json()
    followers = data["followers"][:MAX_RECIPIENTS]
    for follower_id in followers:
        executor.submit(send_push, follower_id, data["message"])
    return "", 202
'''),
    dict(lenguaje="python", cwe="CWE-400", vulnerable='''
def decode_attachment(payload):
    raw = base64.b64decode(payload["content"])
    return gzip.decompress(raw)
''', corregido='''
MAX_DECOMPRESSED = 10 * 1024 * 1024

def decode_attachment(payload):
    raw = base64.b64decode(payload["content"])
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:
        data = gz.read(MAX_DECOMPRESSED + 1)
    if len(data) > MAX_DECOMPRESSED:
        raise ValueError("attachment too large")
    return data
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@api_view(["GET"])
def comments_for_post(request, post_id):
    limit = int(request.GET.get("limit", 50))
    comments = Comment.objects.filter(post_id=post_id).order_by("-created")[:limit]
    return Response(CommentSerializer(comments, many=True).data)
''', corregido='''
class CommentPagination(PageNumberPagination):
    page_size = 50
    max_page_size = 200
    page_size_query_param = "limit"

@api_view(["GET"])
def comments_for_post(request, post_id):
    paginator = CommentPagination()
    qs = Comment.objects.filter(post_id=post_id).order_by("-created")
    page = paginator.paginate_queryset(qs, request)
    return paginator.get_paginated_response(CommentSerializer(page, many=True).data)
'''),
    dict(lenguaje="python", cwe="CWE-400", vulnerable='''
def render_chart(request):
    points = int(request.args.get("points", 100))
    xs = list(range(points))
    ys = [model.predict(x) for x in xs]
    return plot_to_png(xs, ys)
''', corregido='''
def render_chart(request):
    points = max(2, min(int(request.args.get("points", 100)), 5000))
    xs = list(range(points))
    ys = [model.predict(x) for x in xs]
    return plot_to_png(xs, ys)
'''),
    dict(lenguaje="python", cwe="CWE-400", vulnerable='''
async def proxy_status(service_url):
    async with httpx.AsyncClient(timeout=None) as client:
        resp = await client.get(f"{service_url}/health")
    return resp.json()
''', corregido='''
async def proxy_status(service_url):
    async with httpx.AsyncClient(timeout=httpx.Timeout(3.0, connect=1.0)) as client:
        resp = await client.get(f"{service_url}/health")
    return resp.json()
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@app.websocket("/ws/chat")
async def chat(ws: WebSocket):
    await ws.accept()
    while True:
        message = await ws.receive_text()
        history.append(message)
        await broadcast(message)
''', corregido='''
MAX_MESSAGE = 4096
history = collections.deque(maxlen=1000)

@app.websocket("/ws/chat")
async def chat(ws: WebSocket):
    await ws.accept()
    while True:
        message = await ws.receive_text()
        if len(message) > MAX_MESSAGE:
            await ws.close(code=1009)
            return
        history.append(message)
        await broadcast(message)
'''),
    dict(lenguaje="python", cwe="CWE-770", vulnerable='''
@app.route("/api/search")
def search():
    terms = request.args.getlist("term")
    query = Item.query
    for term in terms:
        query = query.filter(Item.description.contains(term))
    return jsonify([i.id for i in query.all()])
''', corregido='''
MAX_TERMS = 5
MAX_RESULTS = 200

@app.route("/api/search")
def search():
    terms = request.args.getlist("term")[:MAX_TERMS]
    query = Item.query
    for term in terms:
        query = query.filter(Item.description.contains(term))
    return jsonify([i.id for i in query.limit(MAX_RESULTS).all()])
'''),
    dict(lenguaje="python", cwe="CWE-400", vulnerable='''
def run_user_job(job):
    proc = subprocess.run(["convert", job.input_path, job.output_path], capture_output=True)
    job.status = "done" if proc.returncode == 0 else "failed"
    job.save()
''', corregido='''
def run_user_job(job):
    try:
        proc = subprocess.run(["convert", "-limit", "memory", "256MiB", job.input_path, job.output_path],
                              capture_output=True, timeout=60)
        job.status = "done" if proc.returncode == 0 else "failed"
    except subprocess.TimeoutExpired:
        job.status = "timeout"
    job.save()
'''),
    # ----------------------------------------------------------------------------------------------- JS
    dict(lenguaje="javascript", cwe="CWE-400", vulnerable='''
const app = express();
app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use("/api", router);
''', corregido='''
const app = express();
app.use(express.json({ limit: "100kb" }));
app.use(express.urlencoded({ extended: true, limit: "100kb", parameterLimit: 100 }));
app.use("/api", router);
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
router.get("/orders", async (req, res) => {
  const limit = parseInt(req.query.limit || "20", 10);
  const offset = parseInt(req.query.offset || "0", 10);
  const orders = await Order.findAll({ limit, offset, order: [["id", "DESC"]] });
  res.json(orders);
});
''', corregido='''
router.get("/orders", async (req, res) => {
  const limit = Math.min(parseInt(req.query.limit || "20", 10) || 20, 100);
  const offset = Math.max(parseInt(req.query.offset || "0", 10) || 0, 0);
  const orders = await Order.findAll({ limit, offset, order: [["id", "DESC"]] });
  res.json(orders);
});
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
app.get("/api/messages", async (req, res) => {
  const messages = await Message.find({ room: req.query.room }).sort({ createdAt: -1 });
  res.json(messages);
});
''', corregido='''
app.get("/api/messages", async (req, res) => {
  const messages = await Message.find({ room: req.query.room })
    .sort({ createdAt: -1 })
    .limit(50)
    .lean();
  res.json(messages);
});
'''),
    dict(lenguaje="javascript", cwe="CWE-400", vulnerable='''
const upload = multer({ dest: "uploads/" });

app.post("/avatar", upload.single("file"), (req, res) => {
  res.status(201).json({ file: req.file.filename });
});
''', corregido='''
const upload = multer({
  dest: "uploads/",
  limits: { fileSize: 2 * 1024 * 1024, files: 1 },
});

app.post("/avatar", upload.single("file"), (req, res) => {
  res.status(201).json({ file: req.file.filename });
});
'''),
    dict(lenguaje="javascript", cwe="CWE-400", vulnerable='''
async function getWeather(city) {
  const { data } = await axios.get(`${WEATHER_API}/current`, { params: { q: city } });
  return data;
}
''', corregido='''
async function getWeather(city) {
  const { data } = await axios.get(`${WEATHER_API}/current`, {
    params: { q: city },
    timeout: 5000,
    maxContentLength: 1024 * 1024,
  });
  return data;
}
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
app.post("/login", async (req, res) => {
  const user = await User.findOne({ email: req.body.email });
  if (!user || !(await bcrypt.compare(req.body.password, user.passwordHash))) {
    return res.status(401).json({ error: "invalid credentials" });
  }
  res.json({ token: sign(user) });
});
''', corregido='''
const loginLimiter = rateLimit({ windowMs: 15 * 60 * 1000, max: 10 });

app.post("/login", loginLimiter, async (req, res) => {
  const user = await User.findOne({ email: req.body.email });
  if (!user || !(await bcrypt.compare(req.body.password, user.passwordHash))) {
    return res.status(401).json({ error: "invalid credentials" });
  }
  res.json({ token: sign(user) });
});
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
app.post("/api/tickets/batch", async (req, res) => {
  const count = Number(req.body.count);
  const tickets = Array.from({ length: count }, () => ({ code: crypto.randomUUID(), eventId: req.body.eventId }));
  await Ticket.insertMany(tickets);
  res.status(201).json({ created: tickets.length });
});
''', corregido='''
const MAX_BATCH = 500;

app.post("/api/tickets/batch", async (req, res) => {
  const count = Number(req.body.count);
  if (!Number.isInteger(count) || count < 1 || count > MAX_BATCH) {
    return res.status(400).json({ error: `count must be 1..${MAX_BATCH}` });
  }
  const tickets = Array.from({ length: count }, () => ({ code: crypto.randomUUID(), eventId: req.body.eventId }));
  await Ticket.insertMany(tickets);
  res.status(201).json({ created: tickets.length });
});
'''),
    dict(lenguaje="javascript", cwe="CWE-400", vulnerable='''
const server = new ApolloServer({
  typeDefs,
  resolvers,
});
''', corregido='''
const server = new ApolloServer({
  typeDefs,
  resolvers,
  validationRules: [depthLimit(7), createComplexityLimitRule(1000)],
});
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
router.get("/image", async (req, res) => {
  const width = parseInt(req.query.w, 10);
  const height = parseInt(req.query.h, 10);
  const buffer = await sharp(await storage.read(req.query.key)).resize(width, height).png().toBuffer();
  res.type("png").send(buffer);
});
''', corregido='''
const MAX_SIDE = 2048;

router.get("/image", async (req, res) => {
  const width = Math.min(parseInt(req.query.w, 10) || 256, MAX_SIDE);
  const height = Math.min(parseInt(req.query.h, 10) || 256, MAX_SIDE);
  const buffer = await sharp(await storage.read(req.query.key), { limitInputPixels: 4096 * 4096 })
    .resize(width, height).png().toBuffer();
  res.type("png").send(buffer);
});
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
app.post("/api/check-links", async (req, res) => {
  const results = await Promise.all(req.body.urls.map((url) => fetch(url).then((r) => r.status)));
  res.json(results);
});
''', corregido='''
const MAX_URLS = 20;

app.post("/api/check-links", async (req, res) => {
  const urls = (req.body.urls || []).slice(0, MAX_URLS);
  const results = await Promise.all(
    urls.map((url) => fetch(url, { signal: AbortSignal.timeout(3000) }).then((r) => r.status)),
  );
  res.json(results);
});
'''),
    dict(lenguaje="javascript", cwe="CWE-400", vulnerable='''
const wss = new WebSocketServer({ server });

wss.on("connection", (socket) => {
  socket.on("message", (data) => broadcast(data.toString()));
});
''', corregido='''
const wss = new WebSocketServer({ server, maxPayload: 64 * 1024 });

wss.on("connection", (socket) => {
  socket.on("message", (data) => broadcast(data.toString()));
});
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
const sessions = new Map();

function remember(req, data) {
  sessions.set(req.headers["x-client-id"], { data, at: Date.now() });
}
''', corregido='''
const sessions = new LRUCache({ max: 5000, ttl: 30 * 60 * 1000 });

function remember(req, data) {
  sessions.set(req.headers["x-client-id"], { data, at: Date.now() });
}
'''),
    dict(lenguaje="javascript", cwe="CWE-400", vulnerable='''
app.post("/api/import", (req, res) => {
  const chunks = [];
  req.on("data", (chunk) => chunks.push(chunk));
  req.on("end", () => {
    const rows = JSON.parse(Buffer.concat(chunks).toString());
    Product.bulkCreate(rows).then(() => res.sendStatus(201));
  });
});
''', corregido='''
const MAX_IMPORT = 5 * 1024 * 1024;

app.post("/api/import", (req, res) => {
  const chunks = [];
  let size = 0;
  req.on("data", (chunk) => {
    size += chunk.length;
    if (size > MAX_IMPORT) {
      res.status(413).end();
      req.destroy();
      return;
    }
    chunks.push(chunk);
  });
  req.on("end", () => {
    const rows = JSON.parse(Buffer.concat(chunks).toString());
    Product.bulkCreate(rows).then(() => res.sendStatus(201));
  });
});
'''),
    dict(lenguaje="javascript", cwe="CWE-400", vulnerable='''
function inflatePayload(buf) {
  return zlib.inflateSync(buf).toString("utf8");
}
''', corregido='''
function inflatePayload(buf) {
  return zlib.inflateSync(buf, { maxOutputLength: 10 * 1024 * 1024 }).toString("utf8");
}
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
router.get("/banner", (req, res) => {
  const times = Number(req.query.repeat || 1);
  res.send(req.query.text.repeat(times));
});
''', corregido='''
router.get("/banner", (req, res) => {
  const times = Math.min(Number(req.query.repeat) || 1, 10);
  const text = String(req.query.text || "").slice(0, 200);
  res.send(text.repeat(times));
});
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
app.post("/api/reminders", (req, res) => {
  const { delayMs, message } = req.body;
  setTimeout(() => notifier.send(req.user.id, message), delayMs);
  res.sendStatus(202);
});
''', corregido='''
const MAX_DELAY = 24 * 60 * 60 * 1000;

app.post("/api/reminders", async (req, res) => {
  const { delayMs, message } = req.body;
  if (!(delayMs > 0 && delayMs <= MAX_DELAY)) return res.status(400).json({ error: "invalid delay" });
  await queue.add("reminder", { userId: req.user.id, message }, { delay: delayMs });
  res.sendStatus(202);
});
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
fastify.get("/api/logs", async (request) => {
  const { from, to } = request.query;
  return db.collection("logs").find({ ts: { $gte: new Date(from), $lte: new Date(to) } }).toArray();
});
''', corregido='''
fastify.get("/api/logs", {
  schema: { querystring: { type: "object", properties: { limit: { type: "integer", maximum: 500, default: 100 } } } },
}, async (request) => {
  const { from, to, limit } = request.query;
  return db.collection("logs").find({ ts: { $gte: new Date(from), $lte: new Date(to) } }).limit(limit).toArray();
});
'''),
    dict(lenguaje="javascript", cwe="CWE-400", vulnerable='''
async function extractUpload(file) {
  const zip = await JSZip.loadAsync(file.buffer);
  for (const entry of Object.values(zip.files)) {
    const content = await entry.async("nodebuffer");
    await fs.promises.writeFile(path.join(IMPORT_DIR, path.basename(entry.name)), content);
  }
}
''', corregido='''
const MAX_ENTRIES = 200;
const MAX_TOTAL = 50 * 1024 * 1024;

async function extractUpload(file) {
  const zip = await JSZip.loadAsync(file.buffer);
  const entries = Object.values(zip.files);
  if (entries.length > MAX_ENTRIES) throw new Error("too many entries");
  let total = 0;
  for (const entry of entries) {
    const content = await entry.async("nodebuffer");
    total += content.length;
    if (total > MAX_TOTAL) throw new Error("archive too large");
    await fs.promises.writeFile(path.join(IMPORT_DIR, path.basename(entry.name)), content);
  }
}
'''),
    dict(lenguaje="javascript", cwe="CWE-770", vulnerable='''
router.post("/api/export", async (req, res) => {
  const rows = await Event.findAll({ where: { tenantId: req.user.tenantId } });
  res.attachment("events.csv").send(toCsv(rows));
});
''', corregido='''
router.post("/api/export", async (req, res) => {
  const rows = await Event.findAll({ where: { tenantId: req.user.tenantId }, limit: 50000 });
  res.attachment("events.csv").send(toCsv(rows));
});
'''),
    dict(lenguaje="javascript", cwe="CWE-400", vulnerable='''
const pool = new Pool({ connectionString: process.env.DATABASE_URL });

app.get("/api/stats", async (req, res) => {
  const { rows } = await pool.query("SELECT * FROM compute_stats($1)", [req.query.range]);
  res.json(rows);
});
''', corregido='''
const pool = new Pool({ connectionString: process.env.DATABASE_URL, max: 10, statement_timeout: 5000 });

app.get("/api/stats", async (req, res) => {
  const { rows } = await pool.query("SELECT * FROM compute_stats($1)", [req.query.range]);
  res.json(rows);
});
'''),
]
