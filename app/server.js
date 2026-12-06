const express = require('express');
const multer = require('multer');
const sanitizeHtml = require('sanitize-html');
const crypto = require('crypto');
const path = require('path');

const hash = (pw, salt = crypto.randomBytes(16).toString('hex')) =>
  salt + ':' + crypto.scryptSync(pw, salt, 32).toString('hex');
const verify = (pw, stored) => {
  const [salt] = stored.split(':');
  return crypto.timingSafeEqual(Buffer.from(hash(pw, salt)), Buffer.from(stored));
};
const clean = (html) => sanitizeHtml(html, {
  allowedTags: ['p', 'br', 'b', 'i', 'u', 'strong', 'em', 'h1', 'h2', 'h3', 'ul', 'ol', 'li', 'blockquote', 'div', 'span'],
  allowedAttributes: {},
});

// DATABASE_URL: "file:data.db" locally (default) or "libsql://<db>.turso.io" (free hosted, persistent) in production.
async function createApp(url = process.env.DATABASE_URL || 'file:' + path.join(__dirname, 'data.db'), authToken = process.env.DATABASE_AUTH_TOKEN) {
  // Remote (Turso) uses the pure-JS HTTP client so serverless bundles need no native module.
  const local = url.startsWith('file:');
  const { createClient } = local ? require('@libsql/client') : require('@libsql/client/web');
  const db = createClient({ url: local ? url : url.replace(/^libsql:/, 'https:'), authToken });
  await db.batch([
    'CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, pw TEXT NOT NULL)',
    'CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL)',
    "CREATE TABLE IF NOT EXISTS docs (id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, title TEXT NOT NULL, content TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS shares (doc_id INTEGER NOT NULL, user_id INTEGER NOT NULL, role TEXT NOT NULL CHECK(role IN ('view','edit')), PRIMARY KEY(doc_id,user_id))",
  ], 'write');
  const all = async (sql, args = []) => (await db.execute({ sql, args })).rows.map((r) => ({ ...r }));
  const get = async (sql, args = []) => (await all(sql, args))[0];
  const run = (sql, args = []) => db.execute({ sql, args });

  // Demo accounts for reviewers (idempotent)
  for (const e of ['alice@example.com', 'bob@example.com']) {
    await run('INSERT OR IGNORE INTO users (email,pw) VALUES (?,?)', [e, hash('password123')]);
  }

  const app = express();
  const r = express.Router();
  // async error handling: wrap every handler
  const route = (method, p, ...fns) => r[method](p, ...fns.map((fn) => (req, res, next) =>
    Promise.resolve(fn(req, res, next)).catch((e) => { console.error(e); res.status(500).json({ error: 'Server error' }); })));

  app.use(express.json({ limit: '2mb' }));
  app.use(express.static(path.join(__dirname, 'public')));
  const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 1024 * 1024 } });
  const tokenOf = (req) => (/(?:^|; )token=([^;]+)/.exec(req.headers.cookie || '') || [])[1];

  route('use', '/', async (req, res, next) => {
    const t = tokenOf(req);
    if (t) req.user = await get('SELECT u.id, u.email FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?', [t]);
    next();
  });
  const need = (req, res, next) => req.user ? next() : res.status(401).json({ error: 'Login required' });

  const login = async (res, userId) => {
    const token = crypto.randomBytes(24).toString('hex');
    await run('INSERT INTO sessions VALUES (?,?)', [token, userId]);
    res.setHeader('Set-Cookie', `token=${token}; HttpOnly; Path=/; SameSite=Lax; Max-Age=604800`);
  };

  route('post', '/register', async (req, res) => {
    const { email, password } = req.body || {};
    if (typeof email !== 'string' || !/^\S+@\S+\.\S+$/.test(email)) return res.status(400).json({ error: 'Valid email required' });
    if (typeof password !== 'string' || password.length < 6) return res.status(400).json({ error: 'Password must be at least 6 characters' });
    const e = email.toLowerCase();
    if (await get('SELECT id FROM users WHERE email=?', [e])) return res.status(409).json({ error: 'Email already registered' });
    const result = await run('INSERT INTO users (email,pw) VALUES (?,?)', [e, hash(password)]);
    await login(res, Number(result.lastInsertRowid));
    res.json({ email: e });
  });

  route('post', '/login', async (req, res) => {
    const { email, password } = req.body || {};
    const u = typeof email === 'string' && await get('SELECT * FROM users WHERE email=?', [email.toLowerCase()]);
    if (!u || typeof password !== 'string' || !verify(password, u.pw)) return res.status(401).json({ error: 'Invalid email or password' });
    await login(res, u.id);
    res.json({ email: u.email });
  });

  route('post', '/logout', async (req, res) => {
    const t = tokenOf(req);
    if (t) await run('DELETE FROM sessions WHERE token=?', [t]);
    res.setHeader('Set-Cookie', 'token=; Path=/; Max-Age=0');
    res.json({ ok: true });
  });

  route('get', '/me', (req, res) => req.user ? res.json({ email: req.user.email }) : res.status(401).json({ error: 'Not logged in' }));

  // Resolves caller's role on a doc: owner | edit | view; unknown or no access -> 404
  const load = async (req, res, next) => {
    const d = await get('SELECT * FROM docs WHERE id=?', [Number(req.params.id) || 0]);
    let role = null;
    if (d && d.owner_id === req.user.id) role = 'owner';
    else if (d) role = (await get('SELECT role FROM shares WHERE doc_id=? AND user_id=?', [d.id, req.user.id]))?.role || null;
    if (!role) return res.status(404).json({ error: 'Document not found' });
    req.doc = d; req.role = role; next();
  };

  const createDoc = async (userId, title, content) => Number((await run(
    'INSERT INTO docs (owner_id,title,content,updated_at) VALUES (?,?,?,?)', [userId, title, content, new Date().toISOString()])).lastInsertRowid);

  route('get', '/docs', need, async (req, res) => {
    const owned = await all('SELECT id,title,updated_at FROM docs WHERE owner_id=? ORDER BY updated_at DESC', [req.user.id]);
    const shared = await all(`SELECT d.id,d.title,d.updated_at,s.role,u.email AS owner FROM shares s
      JOIN docs d ON d.id=s.doc_id JOIN users u ON u.id=d.owner_id WHERE s.user_id=? ORDER BY d.updated_at DESC`, [req.user.id]);
    res.json({ owned, shared });
  });

  route('post', '/docs', need, async (req, res) => {
    const title = String(req.body?.title || '').trim().slice(0, 200) || 'Untitled document';
    res.json({ id: await createDoc(req.user.id, title, '') });
  });

  route('get', '/docs/:id', need, load, async (req, res) => {
    const out = { id: req.doc.id, title: req.doc.title, content: req.doc.content, role: req.role };
    if (req.role === 'owner') out.shares = await all('SELECT u.email,s.role FROM shares s JOIN users u ON u.id=s.user_id WHERE s.doc_id=?', [req.doc.id]);
    res.json(out);
  });

  route('put', '/docs/:id', need, load, async (req, res) => {
    if (req.role === 'view') return res.status(403).json({ error: 'You have view-only access' });
    let { title, content } = req.body || {};
    if (title !== undefined) {
      if (req.role !== 'owner') return res.status(403).json({ error: 'Only the owner can rename' });
      title = String(title).trim().slice(0, 200);
      if (!title) return res.status(400).json({ error: 'Title cannot be empty' });
    }
    if (content !== undefined && typeof content !== 'string') return res.status(400).json({ error: 'Invalid content' });
    await run('UPDATE docs SET title=?, content=?, updated_at=? WHERE id=?', [
      title ?? req.doc.title, content !== undefined ? clean(content) : req.doc.content, new Date().toISOString(), req.doc.id]);
    res.json({ ok: true });
  });

  route('delete', '/docs/:id', need, load, async (req, res) => {
    if (req.role !== 'owner') return res.status(403).json({ error: 'Only the owner can delete' });
    await run('DELETE FROM shares WHERE doc_id=?', [req.doc.id]);
    await run('DELETE FROM docs WHERE id=?', [req.doc.id]);
    res.json({ ok: true });
  });

  route('post', '/docs/:id/share', need, load, async (req, res) => {
    if (req.role !== 'owner') return res.status(403).json({ error: 'Only the owner can share' });
    const { email, role } = req.body || {};
    if (!['view', 'edit'].includes(role)) return res.status(400).json({ error: 'Role must be view or edit' });
    const u = typeof email === 'string' && await get('SELECT id FROM users WHERE email=?', [email.trim().toLowerCase()]);
    if (!u) return res.status(404).json({ error: 'No user with that email' });
    if (u.id === req.user.id) return res.status(400).json({ error: 'You already own this document' });
    await run('INSERT INTO shares VALUES (?,?,?) ON CONFLICT(doc_id,user_id) DO UPDATE SET role=excluded.role', [req.doc.id, u.id, role]);
    res.json({ ok: true });
  });

  route('delete', '/docs/:id/share', need, load, async (req, res) => {
    if (req.role !== 'owner') return res.status(403).json({ error: 'Only the owner can change sharing' });
    const u = await get('SELECT id FROM users WHERE email=?', [String(req.body?.email || '').toLowerCase()]);
    if (u) await run('DELETE FROM shares WHERE doc_id=? AND user_id=?', [req.doc.id, u.id]);
    res.json({ ok: true });
  });

  // Upload a .txt or .md file -> becomes a new document
  route('post', '/upload', need, (req, res, next) => upload.single('file')(req, res, (err) => {
    if (err) return res.status(400).json({ error: err.code === 'LIMIT_FILE_SIZE' ? 'File too large (max 1 MB)' : 'Upload failed' });
    next();
  }), async (req, res) => {
    if (!req.file) return res.status(400).json({ error: 'No file provided' });
    const name = req.file.originalname;
    if (!/\.(txt|md)$/i.test(name)) return res.status(400).json({ error: 'Only .txt and .md files are supported' });
    const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    const html = req.file.buffer.toString('utf8').split(/\r?\n/).map((l) => `<p>${esc(l) || '<br>'}</p>`).join('');
    res.json({ id: await createDoc(req.user.id, name.replace(/\.(txt|md)$/i, '').slice(0, 200) || 'Uploaded', clean(html)) });
  });

  app.use('/api', r);
  return { app, db };
}

module.exports = { createApp };

if (require.main === module) {
  createApp().then(({ app }) => {
    const port = process.env.PORT || 3000;
    app.listen(port, () => console.log('Listening on ' + port));
  }).catch((e) => { console.error('Startup failed:', e.message); process.exit(1); });
}
