const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../server');
const os = require('os');
const path = require('path');

let server, base;
test.before(async () => {
  const file = path.join(os.tmpdir(), `docs-test-${process.pid}-${Date.now()}.db`);
  const { app } = await createApp('file:' + file);
  await new Promise((r) => { server = app.listen(0, r); });
  base = `http://localhost:${server.address().port}`;
});
test.after(() => server.close());

async function call(method, url, body, cookie) {
  const r = await fetch(base + url, {
    method, headers: { 'Content-Type': 'application/json', ...(cookie ? { cookie } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  return { status: r.status, json: await r.json(), cookie: (r.headers.get('set-cookie') || '').split(';')[0] };
}

test('full flow: create, edit, share, access control, upload', async () => {
  const a = await call('POST', '/api/register', { email: 'a@x.com', password: 'secret1' });
  const b = await call('POST', '/api/register', { email: 'b@x.com', password: 'secret1' });
  const c = await call('POST', '/api/register', { email: 'c@x.com', password: 'secret1' });
  assert.equal(a.status, 200);
  // seeded demo account works
  assert.equal((await call('POST', '/api/login', { email: 'alice@example.com', password: 'password123' })).status, 200);

  assert.equal((await call('POST', '/api/register', { email: 'a@x.com', password: 'secret1' })).status, 409);
  assert.equal((await call('POST', '/api/login', { email: 'a@x.com', password: 'wrong' })).status, 401);
  assert.equal((await call('GET', '/api/docs')).status, 401);

  const { json: { id } } = await call('POST', '/api/docs', { title: 'Doc' }, a.cookie);
  await call('PUT', `/api/docs/${id}`, { title: 'Renamed', content: '<p><b>hi</b><script>alert(1)</script></p>' }, a.cookie);
  const got = (await call('GET', `/api/docs/${id}`, null, a.cookie)).json;
  assert.equal(got.title, 'Renamed');
  assert.equal(got.content.includes('<script'), false);
  assert.ok(got.content.includes('<b>hi</b>'));

  // no access before sharing
  assert.equal((await call('GET', `/api/docs/${id}`, null, b.cookie)).status, 404);
  // share view-only
  assert.equal((await call('POST', `/api/docs/${id}/share`, { email: 'b@x.com', role: 'view' }, a.cookie)).status, 200);
  assert.equal((await call('GET', `/api/docs/${id}`, null, b.cookie)).json.role, 'view');
  assert.equal((await call('PUT', `/api/docs/${id}`, { content: '<p>x</p>' }, b.cookie)).status, 403);
  // upgrade to edit; editor can edit content but not rename/share/delete
  await call('POST', `/api/docs/${id}/share`, { email: 'b@x.com', role: 'edit' }, a.cookie);
  assert.equal((await call('PUT', `/api/docs/${id}`, { content: '<p>by b</p>' }, b.cookie)).status, 200);
  assert.equal((await call('PUT', `/api/docs/${id}`, { title: 'X' }, b.cookie)).status, 403);
  assert.equal((await call('DELETE', `/api/docs/${id}`, null, b.cookie)).status, 403);
  // unrelated user still blocked
  assert.equal((await call('GET', `/api/docs/${id}`, null, c.cookie)).status, 404);
  assert.equal((await call('GET', '/api/docs', null, b.cookie)).json.shared.length, 1);

  // upload
  const fd = new FormData();
  fd.append('file', new Blob(['line1\nline <2>']), 'notes.txt');
  const up = await fetch(base + '/api/upload', { method: 'POST', body: fd, headers: { cookie: a.cookie } });
  assert.equal(up.status, 200);
  const upId = (await up.json()).id;
  const upDoc = (await call('GET', `/api/docs/${upId}`, null, a.cookie)).json;
  assert.equal(upDoc.title, 'notes');
  assert.ok(upDoc.content.includes('&lt;2&gt;'));
  const bad = new FormData(); bad.append('file', new Blob(['x']), 'a.exe');
  assert.equal((await fetch(base + '/api/upload', { method: 'POST', body: bad, headers: { cookie: a.cookie } })).status, 400);
});
