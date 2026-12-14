// Server HTTP: API objek, unggahan, ekspor/impor, berkas statis.
import express from 'express';
import compression from 'compression';
import multer from 'multer';
import sharp from 'sharp';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { db, UPLOAD_DIR, tx, KATEGORI, PERINGKAT, KONDISI, NILAI } from './db.js';
import { session, requireAdmin, login, logout, adminReady, ADMIN_USER } from './auth.js';
import * as O from './objek.js';
import { HttpError } from './objek.js';
import { KECAMATAN, parseLokasi, isShortLink, resolveShortLink, kecamatanAt } from './geo.js';
import { toKML, toGeoJSON, parseKML } from './kml.js';

const PORT = Number(process.env.PORT || 8080);
const BASE_URL = (process.env.BASE_URL || 'https://cagarbudaya.zivdec.io').replace(/\/$/, '');
const app = express();
app.disable('x-powered-by');
app.set('trust proxy', 'loopback, uniquelocal');

const TILE_HOSTS = 'https://*.tile.openstreetmap.org https://basemaps.cartocdn.com https://*.basemaps.cartocdn.com https://server.arcgisonline.com';
app.use((req, res, next) => {
  res.set({
    'Content-Security-Policy': `default-src 'self'; img-src 'self' data: blob: ${TILE_HOSTS}; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'`,
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'X-Frame-Options': 'DENY',
    'Permissions-Policy': 'camera=(), microphone=(), geolocation=(self)',
  });
  next();
});
app.use(compression({ filter: (req, res) => req.path.startsWith('/model3d/') || compression.filter(req, res) }));
app.use(express.json({ limit: '200kb' }));
app.use(session);

const wrap = fn => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
const idParam = req => { const n = Number(req.params.id); if (!Number.isInteger(n) || n < 1) throw new HttpError(400, 'ID tidak valid'); return n; };

// ---------- Publik ----------
app.get('/healthz', (_req, res) => { db.prepare('SELECT 1').get(); res.json({ ok: true }); });
app.get('/api/meta', (req, res) => res.json({ kecamatan: KECAMATAN, kategori: KATEGORI, peringkat: PERINGKAT, kondisi: KONDISI, nilai: NILAI, admin: req.admin }));
app.get('/api/objek', (req, res) => { res.set({ 'Cache-Control': req.admin ? 'no-store' : 'public, max-age=60', Vary: 'Cookie' }); res.json(O.list({ admin: req.admin })); });
app.get('/api/objek/:key', (req, res) => {
  const r = O.getRow(req.params.key);
  if (!r || (!r.terbit && !req.admin)) throw new HttpError(404, 'Objek tidak ditemukan');
  res.set({ 'Cache-Control': req.admin ? 'no-store' : 'public, max-age=60', Vary: 'Cookie' });
  res.json(O.serialize(r, { admin: req.admin, fotos: O.fotosOf(r.id) }));
});
app.get('/api/ekspor.kml', (_req, res) => {
  res.type('application/vnd.google-earth.kml+xml').set('Content-Disposition', 'attachment; filename="cagar-budaya-langkat.kml"').send(toKML(O.list({ admin: false }), BASE_URL));
});
app.get('/api/ekspor.geojson', (_req, res) => {
  res.type('application/geo+json').set('Content-Disposition', 'attachment; filename="cagar-budaya-langkat.geojson"').send(JSON.stringify(toGeoJSON(O.list({ admin: false }), BASE_URL)));
});

// ---------- Autentikasi ----------
app.post('/api/login', (req, res) => {
  if (req.get('x-requested-with') !== 'fetch') return res.status(403).json({ error: 'Permintaan ditolak' });
  if (!adminReady()) return res.status(503).json({ error: 'Kata sandi admin belum diatur di server (npm run set-password)' });
  login(req, res);
});
app.post('/api/logout', requireAdmin, logout);
app.get('/api/me', (req, res) => res.set('Cache-Control', 'no-store').json({ admin: req.admin, username: req.admin ? ADMIN_USER : null }));

// ---------- Admin: objek ----------
app.post('/api/objek', requireAdmin, (req, res) => res.status(201).json(O.serialize(O.create(req.body), { admin: true, fotos: [] })));
app.put('/api/objek/:id', requireAdmin, (req, res) => { const r = O.update(idParam(req), req.body); res.json(O.serialize(r, { admin: true, fotos: O.fotosOf(r.id) })); });
app.delete('/api/objek/:id', requireAdmin, (req, res) => { O.rm(idParam(req)); res.json({ ok: true }); });

// ---------- Admin: lokasi dari tautan Google Maps ----------
app.post('/api/lokasi', requireAdmin, wrap(async (req, res) => {
  let s = String(req.body?.teks || '').trim().slice(0, 2000);
  if (isShortLink(s)) {
    try { s = await resolveShortLink(s); } catch { throw new HttpError(422, 'Tautan pendek tidak dapat dibuka dari server. Buka tautannya di peramban, lalu salin URL lengkap dari bilah alamat.'); }
  }
  const p = parseLokasi(s);
  if (!p) throw new HttpError(422, 'Koordinat tidak ditemukan. Gunakan tautan Google Maps, "lintang, bujur", atau format derajat-menit-detik.');
  res.json({ ...p, kecamatan: kecamatanAt(p.lat, p.lon) });
}));

// ---------- Admin: unggahan ----------
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 20 * 1024 * 1024, files: 10, fields: 10 } });
const rnd = () => crypto.randomBytes(12).toString('hex');

app.post('/api/objek/:id/foto', requireAdmin, upload.array('foto', 10), wrap(async (req, res) => {
  const id = idParam(req);
  if (!O.getRow(id)) throw new HttpError(404, 'Objek tidak ditemukan');
  if (!req.files?.length) throw new HttpError(400, 'Tidak ada foto');
  const ket = String(req.body.keterangan || '').slice(0, 300), sumber = String(req.body.sumber || '').slice(0, 300);
  const made = [];
  try {
    for (const f of req.files) {
      const img = sharp(f.buffer, { failOn: 'error', limitInputPixels: 80e6 }).rotate();
      const meta = await img.metadata().catch(() => null);
      if (!meta || !['jpeg', 'png', 'webp', 'heif', 'avif', 'tiff'].includes(meta.format)) throw new HttpError(400, `Berkas ${f.originalname} bukan gambar yang didukung`);
      const name = rnd();
      const big = await img.clone().resize({ width: 1600, height: 1600, fit: 'inside', withoutEnlargement: true }).webp({ quality: 80 }).toBuffer({ resolveWithObject: true });
      const small = await img.clone().resize({ width: 480, height: 360, fit: 'cover' }).webp({ quality: 72 }).toBuffer();
      fs.writeFileSync(path.join(UPLOAD_DIR, 'foto', `${name}.webp`), big.data);
      fs.writeFileSync(path.join(UPLOAD_DIR, 'foto', `${name}_t.webp`), small);
      made.push({ file: `${name}.webp`, thumb: `${name}_t.webp`, w: big.info.width, h: big.info.height });
    }
  } catch (e) {
    for (const m of made) { O.unlinkQuiet(path.join(UPLOAD_DIR, 'foto', m.file)); O.unlinkQuiet(path.join(UPLOAD_DIR, 'foto', m.thumb)); }
    throw e instanceof HttpError ? e : new HttpError(400, 'Gambar tidak dapat dibaca');
  }
  tx(() => {
    const hasMain = db.prepare('SELECT 1 FROM foto WHERE objek_id = ? AND utama = 1').get(id);
    let urut = db.prepare('SELECT COALESCE(MAX(urutan), 0) m FROM foto WHERE objek_id = ?').get(id).m;
    made.forEach((m, i) => db.prepare('INSERT INTO foto (objek_id, file, thumb, lebar, tinggi, keterangan, sumber, utama, urutan) VALUES (?,?,?,?,?,?,?,?,?)')
      .run(id, m.file, m.thumb, m.w, m.h, ket, sumber, !hasMain && i === 0 ? 1 : 0, ++urut));
  });
  res.status(201).json(O.serialize(O.getRow(id), { admin: true, fotos: O.fotosOf(id) }).foto);
}));

app.patch('/api/foto/:id', requireAdmin, (req, res) => {
  const f = db.prepare('SELECT * FROM foto WHERE id = ?').get(idParam(req));
  if (!f) throw new HttpError(404, 'Foto tidak ditemukan');
  tx(() => {
    if ('keterangan' in req.body) db.prepare('UPDATE foto SET keterangan = ? WHERE id = ?').run(String(req.body.keterangan).slice(0, 300), f.id);
    if ('sumber' in req.body) db.prepare('UPDATE foto SET sumber = ? WHERE id = ?').run(String(req.body.sumber).slice(0, 300), f.id);
    if (req.body.utama === true) { db.prepare('UPDATE foto SET utama = 0 WHERE objek_id = ?').run(f.objek_id); db.prepare('UPDATE foto SET utama = 1 WHERE id = ?').run(f.id); }
  });
  res.json({ ok: true });
});
app.delete('/api/foto/:id', requireAdmin, (req, res) => {
  const f = db.prepare('SELECT * FROM foto WHERE id = ?').get(idParam(req));
  if (!f) throw new HttpError(404, 'Foto tidak ditemukan');
  tx(() => {
    db.prepare('DELETE FROM foto WHERE id = ?').run(f.id);
    if (f.utama) db.prepare('UPDATE foto SET utama = 1 WHERE id = (SELECT id FROM foto WHERE objek_id = ? ORDER BY urutan, id LIMIT 1)').run(f.objek_id);
  });
  O.unlinkQuiet(path.join(UPLOAD_DIR, 'foto', f.file)); O.unlinkQuiet(path.join(UPLOAD_DIR, 'foto', f.thumb));
  res.json({ ok: true });
});

app.post('/api/objek/:id/sk', requireAdmin, upload.single('sk'), (req, res) => {
  const id = idParam(req), cur = O.getRow(id);
  if (!cur) throw new HttpError(404, 'Objek tidak ditemukan');
  const b = req.file?.buffer;
  if (!b || b.subarray(0, 5).toString('latin1') !== '%PDF-') throw new HttpError(400, 'Berkas SK harus PDF');
  const name = `${rnd()}.pdf`;
  fs.writeFileSync(path.join(UPLOAD_DIR, 'sk', name), b);
  db.prepare('UPDATE objek SET sk_file = ? WHERE id = ?').run(name, id);
  if (cur.sk_file) O.unlinkQuiet(path.join(UPLOAD_DIR, 'sk', cur.sk_file));
  res.status(201).json({ sk_url: `/uploads/sk/${name}` });
});
app.delete('/api/objek/:id/sk', requireAdmin, (req, res) => {
  const cur = O.getRow(idParam(req));
  if (!cur) throw new HttpError(404, 'Objek tidak ditemukan');
  db.prepare("UPDATE objek SET sk_file = '' WHERE id = ?").run(cur.id);
  if (cur.sk_file) O.unlinkQuiet(path.join(UPLOAD_DIR, 'sk', cur.sk_file));
  res.json({ ok: true });
});

app.post('/api/impor', requireAdmin, upload.single('berkas'), (req, res) => {
  if (!req.file) throw new HttpError(400, 'Pilih berkas KML atau KMZ');
  let items;
  try { items = parseKML(req.file.buffer); } catch (e) { throw new HttpError(400, `Berkas tidak dapat dibaca: ${e.message}`); }
  if (!items.length) throw new HttpError(400, 'Tidak ada titik (Placemark) di berkas ini');
  if (items.length > 2000) throw new HttpError(400, 'Maksimal 2.000 titik per impor');
  const hasil = { dibuat: 0, dilewati: [] };
  for (const it of items) {
    try {
      O.create({ nama: it.nama, deskripsi: it.deskripsi, lat: it.lat, lon: it.lon, status: 'ODCB', akurasi: 'tepat', terbit: 0, catatan_internal: `Diimpor dari ${req.file.originalname.slice(0, 120)}` });
      hasil.dibuat++;
    } catch (e) { hasil.dilewati.push({ nama: it.nama, alasan: e.detail ? Object.values(e.detail).join('; ') : e.message }); }
  }
  res.status(201).json(hasil);
});

// ---------- Berkas statis ----------
const uploadsStatic = express.static(UPLOAD_DIR, { maxAge: '30d', immutable: true, index: false, fallthrough: false,
  setHeaders: (res, p) => { if (p.endsWith('.pdf')) res.set('Content-Disposition', 'inline'); else res.set('Content-Security-Policy', "default-src 'none'; sandbox"); } });
app.use('/uploads', (req, res, next) => (/^\/(foto\/[a-f0-9]{24}(_t)?\.webp|sk\/[a-f0-9]{24}\.pdf)$/.test(req.path) ? uploadsStatic(req, res, next) : res.status(404).end()));
app.use('/model3d', express.static(path.resolve('public/model3d'), { maxAge: '1d', index: false }));
// Halaman HTML diberi nomor versi pada setiap tautan CSS/JS (?v=<sidik isi>), sehingga peramban selalu memakai
// pasangan HTML, CSS, dan JS yang sama setelah pembaruan. Berkas bernomor versi boleh disimpan lama di peramban.
const PUBLIC_DIR = path.resolve('public');
const assetVer = new Map();
function verOf(rel) {
  const f = path.join(PUBLIC_DIR, rel);
  if (!f.startsWith(PUBLIC_DIR + path.sep)) return null;
  let st; try { st = fs.statSync(f); } catch { return null; }
  const c = assetVer.get(f);
  if (c && c.m === st.mtimeMs) return c.v;
  const v = crypto.createHash('sha1').update(fs.readFileSync(f)).digest('hex').slice(0, 10);
  assetVer.set(f, { m: st.mtimeMs, v }); return v;
}
const htmlCache = new Map();
app.get(/^\/([a-z0-9-]*?)(\.html)?$/, (req, res, next) => {
  const name = req.params[0] || 'index';
  const f = path.join(PUBLIC_DIR, name + '.html');
  let st; try { st = fs.statSync(f); } catch { return next(); }
  let c = htmlCache.get(f);
  if (!c || c.m !== st.mtimeMs) {
    const html = fs.readFileSync(f, 'utf8').replace(/(src|href)="(\/(?:js|css|vendor)\/[^"?#]+)"/g, (m, attr, url) => {
      const v = verOf(url.slice(1)); return v ? `${attr}="${url}?v=${v}"` : m;
    });
    c = { m: st.mtimeMs, html, etag: '"' + crypto.createHash('sha1').update(html).digest('hex').slice(0, 16) + '"' };
    htmlCache.set(f, c);
  }
  res.set({ 'Cache-Control': 'no-cache', ETag: c.etag });
  if (req.headers['if-none-match'] === c.etag) return res.status(304).end();
  res.type('html').send(c.html);
});
app.use(express.static(PUBLIC_DIR, { extensions: ['html'], maxAge: 0, setHeaders: (res, p) => {
  if (p.endsWith('.html')) res.set('Cache-Control', 'no-cache');
  else if (res.req && res.req.query && res.req.query.v) res.set('Cache-Control', 'public, max-age=31536000, immutable');
  else res.set('Cache-Control', 'no-cache');
} }));

// ---------- Galat ----------
app.use('/api', (_req, res) => res.status(404).json({ error: 'Tidak ditemukan' }));
app.use((err, req, res, _next) => {
  if (err instanceof HttpError) return res.status(err.status).json({ error: err.message, detail: err.detail });
  if (err instanceof multer.MulterError) return res.status(400).json({ error: err.code === 'LIMIT_FILE_SIZE' ? 'Berkas melebihi 20 MB' : `Unggahan ditolak (${err.code})` });
  if (err?.type === 'entity.parse.failed' || err?.type === 'entity.too.large') return res.status(400).json({ error: 'Isi permintaan tidak valid' });
  if (err?.status === 404 && req.path.startsWith('/uploads')) return res.status(404).end();
  console.error(JSON.stringify({ t: new Date().toISOString(), level: 'error', path: req.path, method: req.method, msg: err?.message, stack: err?.stack }));
  res.status(500).json({ error: 'Terjadi galat di server' });
});

export default app;
if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve('src/server.js')) {
  app.listen(PORT, () => console.log(JSON.stringify({ t: new Date().toISOString(), level: 'info', msg: `cagarbudaya mendengarkan di :${PORT}`, adminReady: adminReady() })));
}
