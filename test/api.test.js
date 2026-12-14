// Tabel uji API dan keamanan. Jalankan: npm test
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'cbtest-'));
process.env.DATA_DIR = dir;
const { default: app } = await import('../src/server.js');
const { setAdminPassword } = await import('../src/auth.js');
const O = await import('../src/objek.js');
const { parseLokasi } = await import('../src/geo.js');
const { parseKML } = await import('../src/kml.js');

let srv, base, cookie = '';
const PW = 'sandi-uji-panjang-123';
const req = async (p, opt = {}) => {
  const h = { ...(opt.headers || {}) };
  if (opt.json !== undefined) { h['content-type'] = 'application/json'; opt.body = JSON.stringify(opt.json); }
  if (opt.auth) { h.cookie = cookie; }
  if (opt.xrw !== false) h['x-requested-with'] = 'fetch';
  const r = await fetch(base + p, { method: opt.method || 'GET', headers: h, body: opt.body, redirect: 'manual' });
  let body = null; const t = await r.text(); try { body = JSON.parse(t); } catch { body = t; }
  return { s: r.status, b: body, h: r.headers };
};

before(async () => {
  setAdminPassword(PW);
  O.create({ nama: 'Objek Terbit', status: 'CB', kategori: 'bangunan', lat: 3.891568, lon: 98.423989, terbit: 1, catatan_internal: 'RAHASIA' });
  O.create({ nama: 'Objek Draf', status: 'ODCB', terbit: 0 });
  srv = app.listen(0); await new Promise(r => srv.once('listening', r));
  base = `http://127.0.0.1:${srv.address().port}`;
});
after(() => { srv.close(); fs.rmSync(dir, { recursive: true, force: true }); });

test('publik hanya melihat objek terbit, tanpa catatan internal', async () => {
  const r = await req('/api/objek');
  assert.equal(r.s, 200);
  assert.deepEqual(r.b.map(o => o.nama), ['Objek Terbit']);
  assert.equal(r.b[0].catatan_internal, undefined);
  assert.equal(r.b[0].kecamatan, 'Tanjung Pura', 'kecamatan otomatis dari koordinat');
});
test('draf tidak dapat dibuka publik lewat slug', async () => { assert.equal((await req('/api/objek/objek-draf')).s, 404); });
test('tulis tanpa login ditolak 401', async () => {
  assert.equal((await req('/api/objek', { method: 'POST', json: { nama: 'x' } })).s, 401);
  assert.equal((await req('/api/objek/1', { method: 'PUT', json: { nama: 'x' } })).s, 401);
  assert.equal((await req('/api/objek/1', { method: 'DELETE' })).s, 401);
});
test('login tanpa header X-Requested-With ditolak 403', async () => {
  assert.equal((await req('/api/login', { method: 'POST', json: { username: 'admin', password: PW }, xrw: false })).s, 403);
});
test('sandi salah 401', async () => { assert.equal((await req('/api/login', { method: 'POST', json: { username: 'admin', password: 'salah' } })).s, 401); });
test('login benar: cookie HttpOnly, SameSite=Strict, Secure', async () => {
  const r = await req('/api/login', { method: 'POST', json: { username: 'admin', password: PW } });
  assert.equal(r.s, 200);
  const c = r.h.get('set-cookie');
  assert.match(c, /HttpOnly/); assert.match(c, /SameSite=Strict/); assert.match(c, /Secure/);
  cookie = c.split(';')[0];
});
test('admin tanpa X-Requested-With pada perubahan data ditolak 403 (CSRF)', async () => {
  assert.equal((await req('/api/objek', { method: 'POST', json: { nama: 'x' }, auth: true, xrw: false })).s, 403);
});
test('mass assignment: kode, slug, id, sk_file diabaikan', async () => {
  const r = await req('/api/objek', { method: 'POST', auth: true, json: { nama: 'Uji Massal', id: 999, kode: 'PALSU', slug: 'palsu', sk_file: '../../etc/passwd' } });
  assert.equal(r.s, 201);
  assert.notEqual(r.b.id, 999); assert.notEqual(r.b.kode, 'PALSU'); assert.notEqual(r.b.slug, 'palsu'); assert.equal(r.b.sk_url, '');
});
test('validasi: kategori tidak dikenal 400 dengan rincian', async () => {
  const r = await req('/api/objek', { method: 'POST', auth: true, json: { nama: 'x', kategori: 'istana' } });
  assert.equal(r.s, 400); assert.ok(r.b.detail.kategori);
});
test('validasi: koordinat di luar Langkat 400', async () => {
  const r = await req('/api/objek', { method: 'POST', auth: true, json: { nama: 'Monas', lat: -6.1754, lon: 106.8272 } });
  assert.equal(r.s, 400); assert.ok(r.b.detail.lat);
});
test('validasi: terbit tanpa kategori/koordinat 400', async () => {
  const r = await req('/api/objek', { method: 'POST', auth: true, json: { nama: 'x', terbit: true } });
  assert.equal(r.s, 400); assert.ok(r.b.detail.kategori); assert.ok(r.b.detail.lat);
});
test('unggah gambar palsu ditolak, tidak ada berkas tertinggal', async () => {
  const before = fs.readdirSync(path.join(dir, 'uploads/foto')).length;
  const fd = new FormData(); fd.append('foto', new Blob(['<script>alert(1)</script>'], { type: 'image/jpeg' }), 'x.jpg');
  const r = await fetch(base + '/api/objek/1/foto', { method: 'POST', body: fd, headers: { cookie, 'x-requested-with': 'fetch' } });
  assert.equal(r.status, 400);
  assert.equal(fs.readdirSync(path.join(dir, 'uploads/foto')).length, before);
});
test('unggah SK bukan PDF ditolak', async () => {
  const fd = new FormData(); fd.append('sk', new Blob(['MZ bukan pdf']), 'sk.pdf');
  const r = await fetch(base + '/api/objek/1/sk', { method: 'POST', body: fd, headers: { cookie, 'x-requested-with': 'fetch' } });
  assert.equal(r.status, 400);
});
test('path traversal di /uploads ditolak 404', async () => {
  for (const p of ['/uploads/../cagarbudaya.db', '/uploads/%2e%2e/cagarbudaya.db', '/uploads/foto/..%2f..%2fcagarbudaya.db', '/uploads/sk/x.pdf']) {
    assert.equal((await req(p)).s, 404, p);
  }
});
test('ekspor KML meng-escape isian berbahaya', async () => {
  await req('/api/objek/1', { method: 'PUT', auth: true, json: { nama: 'A <script>x</script> & "B"' } });
  const r = await fetch(base + '/api/ekspor.kml'); const t = await r.text();
  assert.ok(!t.includes('<script>x</script>')); assert.match(t, /&lt;script&gt;/);
});
test('KML dengan DOCTYPE/ENTITY (XXE) ditolak', () => {
  assert.throws(() => parseKML(Buffer.from('<?xml version="1.0"?><!DOCTYPE k [<!ENTITY x SYSTEM "file:///etc/passwd">]><kml><Placemark><name>&x;</name><Point><coordinates>98.4,3.8</coordinates></Point></Placemark></kml>')));
});
test('header keamanan terpasang', async () => {
  const r = await fetch(base + '/');
  assert.match(r.headers.get('content-security-policy'), /script-src 'self'/);
  assert.equal(r.headers.get('x-content-type-options'), 'nosniff');
  assert.equal(r.headers.get('x-frame-options'), 'DENY');
  assert.equal(r.headers.get('x-powered-by'), null);
});
test('pembatas percobaan login: percobaan ke-9 ditolak 429', async () => {
  let last;
  for (let i = 0; i < 9; i++) last = await req('/api/login', { method: 'POST', json: { username: 'admin', password: 'salah' + i } });
  assert.equal(last.s, 429);
});

const KASUS = [
  ['https://www.google.com/maps/place/Masjid+Azizi/@3.8917,98.4237,17z/data=!3m1!4b1!4m6!3m5!1s0x0:0x0!8m2!3d3.891568!4d98.423989!16s', 3.891568, 98.423989],
  ['https://www.google.com/maps/@3.8917123,98.4237456,18z', 3.891712, 98.423746],
  ['https://www.google.com/maps?q=3.891568,98.423989', 3.891568, 98.423989],
  ['https://maps.google.com/?ll=3.891568,98.423989&z=17', 3.891568, 98.423989],
  ['https://www.google.com/maps/search/?api=1&query=3.891568%2C98.423989', 3.891568, 98.423989],
  ['https://www.google.com/maps/dir/?api=1&destination=3.891568,98.423989', 3.891568, 98.423989],
  ['https://www.google.com/maps/place/3%C2%B053\'29.6%22N+98%C2%B025\'26.4%22E/@3.8915,98.4239,17z', 3.8915, 98.4239],
  ['3.891568, 98.423989', 3.891568, 98.423989],
  ['3.891568 98.423989', 3.891568, 98.423989],
  ['3°53\'29.6"N 98°25\'26.4"E', 3.891556, 98.424],
  ['3°53\'29,6" LU 98°25\'26,4" BT', 3.891556, 98.424],
];
for (const [s, lat, lon] of KASUS) {
  test(`parseLokasi: ${s.slice(0, 60)}`, () => {
    const r = parseLokasi(s);
    assert.ok(r, 'harus terbaca');
    assert.ok(Math.abs(r.lat - lat) < 1e-5 && Math.abs(r.lon - lon) < 1e-5, `${r.lat},${r.lon}`);
  });
}
test('parseLokasi: teks tanpa koordinat -> null', () => { assert.equal(parseLokasi('Masjid Azizi Tanjung Pura'), null); assert.equal(parseLokasi('https://example.com/abc'), null); });

test('halaman HTML memberi nomor versi pada CSS/JS, berkas bernomor versi disimpan lama', async () => {
  const r = await fetch(base + '/');
  const html = await r.text();
  assert.equal(r.headers.get('cache-control'), 'no-cache');
  const m = html.match(/src="(\/js\/app\.js\?v=[0-9a-f]{10})"/);
  assert.ok(m, 'app.js tanpa nomor versi');
  const j = await fetch(base + m[1]);
  assert.equal(j.status, 200);
  assert.match(j.headers.get('cache-control'), /immutable/);
  const plain = await fetch(base + '/js/app.js');
  assert.equal(plain.headers.get('cache-control'), 'no-cache');
});

test('tokoh kawasan: setiap peran punya GLB rinci dan ringan dengan klip yang dipakai life.js', async () => {
  const fs = await import('node:fs');
  const src = fs.readFileSync('web3d/life.js', 'utf8');
  const ids = [...new Set([...src.matchAll(/'(warga-(?:pria|wanita)-\d|santri|pedagang-(?:melayu|tionghoa)|petani|kuli|pembawa-payung|pengawal)'/g)].map(m => m[1]))];
  assert.ok(ids.length >= 9, 'peran: ' + ids.join(','));
  const need = { kuli: 'WalkSack', santri: 'SitRead', 'pembawa-payung': 'WalkUmbrella', pengawal: 'WalkSpear', petani: 'Drive', 'pedagang-tionghoa': 'Sell' };
  for (const id of ids) {
    for (const f of [id + '.glb', id + '-lod1.glb']) {
      const r = await fetch(base + '/model3d/tokoh/' + f);
      assert.equal(r.status, 200, f);
      const buf = Buffer.from(await r.arrayBuffer());
      assert.equal(buf.toString('ascii', 0, 4), 'glTF', f);
      const json = JSON.parse(buf.toString('utf8', 20, 20 + buf.readUInt32LE(12)));
      assert.equal(json.skins[0].joints.length, 21, f + ' rangka 21 tulang');
      const clips = json.animations.map(a => a.name);
      if (need[id]) assert.ok(clips.includes(need[id]), f + ' klip ' + need[id]);
      assert.ok(json.asset.extras && json.asset.extras.kecepatan, f + ' kecepatan klip');
    }
  }
  for (const f of ['kerbau.glb', 'pedati.glb']) assert.equal((await fetch(base + '/model3d/tokoh/' + f, { method: 'HEAD' })).status, 200, f);
});

test('halaman model 3D dan berkas model tersaji (dengan kompresi untuk .bin)', async () => {
  const p = await fetch(base + '/3d');
  assert.equal(p.status, 200);
  const html = await p.text();
  assert.match(html, /<canvas id="cv"/);
  assert.match(html, /src="\/js\/3d\.js\?v=[0-9a-f]{10}"/);
  assert.doesNotMatch(html, /<script>(?!<)/, 'tanpa skrip sebaris (CSP)');
  const cat = await (await fetch(base + '/model3d/aset.json')).json();
  assert.ok(cat.kawasan && cat.aset.length >= 12);
  for (const a of cat.aset) {
    const g = await fetch(base + '/model3d/' + a.file);
    assert.equal(g.status, 200, a.file);
    if (a.file.endsWith('.glb')) continue;
    const j = await g.json();
    for (const b of j.buffers || []) if (b.uri) assert.equal((await fetch(base + '/model3d/' + b.uri, { method: 'HEAD' })).status, 200, b.uri);
    for (const im of j.images || []) assert.equal((await fetch(base + '/model3d/' + im.uri, { method: 'HEAD' })).status, 200, im.uri);
  }
  const env = await (await fetch(base + '/model3d/env.json')).json();
  for (const a of cat.aset) if (a.slug !== 'kapal-dagang' && !a.potret) assert.ok(env.sites[a.slug], 'penempatan ' + a.slug);
  assert.ok(env.routes.length >= 4 && env.life.walk.length > 20, 'data kapal dan warga untuk animasi');
  for (const r of env.routes) assert.ok(r.pts.length >= 4, 'lintasan ' + r.node);
  const bin = await fetch(base + '/model3d/env-base.bin', { headers: { 'accept-encoding': 'gzip' } });
  assert.equal(bin.headers.get('content-encoding'), 'gzip');
  assert.equal((await fetch(base + '/model3d/tidak-ada.bin')).status, 404);
});
