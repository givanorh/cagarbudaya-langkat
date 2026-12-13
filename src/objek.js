// Aturan bisnis objek CB/ODCB: validasi, kode otomatis, serialisasi publik/admin.
import fs from 'node:fs';
import path from 'node:path';
import { db, FIELDS, KATEGORI, PERINGKAT, KONDISI, NILAI, UPLOAD_DIR, tx } from './db.js';
import { KECAMATAN, isKecamatan, kecamatanAt, inBBox } from './geo.js';

export class HttpError extends Error { constructor(status, msg, detail) { super(msg); this.status = status; this.detail = detail; } }

const LIMITS = { nama: 200, nama_lain: 300, sk_nomor: 200, no_registrasi: 100, desa: 120, alamat: 300, periode: 120, bahan: 200,
  pemilik: 200, pengelola: 200, ringkasan: 400, deskripsi: 20000, sumber: 5000, catatan_internal: 5000 };

export function slugify(s) {
  return String(s).normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 80) || 'objek';
}
function uniqueSlug(base, id = 0) {
  let s = base, i = 2;
  while (db.prepare('SELECT 1 FROM objek WHERE slug = ? AND id != ?').get(s, id)) s = `${base}-${i++}`;
  return s;
}
function nextKode(kecamatan) {
  const k = KECAMATAN.find(x => x.nama === kecamatan);
  const prefix = `LKT-${k ? k.kode.slice(-2) : '00'}-`;
  const rows = db.prepare('SELECT kode FROM objek WHERE kode LIKE ?').all(prefix + '%');
  const max = rows.reduce((m, r) => Math.max(m, parseInt(r.kode.slice(prefix.length), 10) || 0), 0);
  return prefix + String(max + 1).padStart(3, '0');
}

/** Membersihkan masukan; mengembalikan objek kolom yang valid. Melempar HttpError 400 bila tidak valid. */
export function clean(input, current = null) {
  const out = {}, err = {};
  const src = input && typeof input === 'object' ? input : {};
  for (const f of FIELDS) {
    if (!(f in src)) continue;
    let v = src[f];
    if (f === 'lat' || f === 'lon') {
      if (v === '' || v === null) { out[f] = null; continue; }
      v = Number(String(v).replace(',', '.'));
      if (!Number.isFinite(v)) { err[f] = 'Harus angka'; continue; }
      out[f] = +v.toFixed(7); continue;
    }
    if (f === 'terbit') { out[f] = v === true || v === 1 || v === '1' || v === 'true' ? 1 : 0; continue; }
    if (f === 'nilai_penting') {
      const arr = Array.isArray(v) ? v : String(v || '').split(',').map(x => x.trim()).filter(Boolean);
      const bad = arr.filter(x => !NILAI.includes(x));
      if (bad.length) err[f] = `Nilai tidak dikenal: ${bad.join(', ')}`;
      out[f] = JSON.stringify([...new Set(arr.filter(x => NILAI.includes(x)))]); continue;
    }
    v = v == null ? '' : String(v).trim();
    if (LIMITS[f] && v.length > LIMITS[f]) err[f] = `Maksimal ${LIMITS[f]} karakter`;
    out[f] = v;
  }
  if ('status' in out && !['CB', 'ODCB'].includes(out.status)) err.status = 'Pilih CB atau ODCB';
  if ('kategori' in out && out.kategori && !KATEGORI.includes(out.kategori)) err.kategori = 'Kategori tidak dikenal';
  if ('peringkat' in out && out.peringkat && !PERINGKAT.includes(out.peringkat)) err.peringkat = 'Peringkat tidak dikenal';
  if ('kondisi' in out && out.kondisi && !KONDISI.includes(out.kondisi)) err.kondisi = 'Kondisi tidak dikenal';
  if ('akurasi' in out && !['tepat', 'perkiraan'].includes(out.akurasi)) err.akurasi = 'Pilih tepat atau perkiraan';
  if ('sk_tanggal' in out && out.sk_tanggal && !/^\d{4}-\d{2}-\d{2}$/.test(out.sk_tanggal)) err.sk_tanggal = 'Format YYYY-MM-DD';
  if ('kecamatan' in out && out.kecamatan && !isKecamatan(out.kecamatan)) err.kecamatan = 'Bukan kecamatan di Kabupaten Langkat';

  const merged = { ...(current || {}), ...out };
  const hasLat = merged.lat != null, hasLon = merged.lon != null;
  if (hasLat !== hasLon) err.lat = 'Lintang dan bujur harus diisi bersama';
  if (hasLat && hasLon && !inBBox(merged.lat, merged.lon)) err.lat = 'Koordinat berada di luar wilayah Kabupaten Langkat';
  // Kecamatan otomatis dari koordinat bila kosong
  if (hasLat && hasLon && !merged.kecamatan) { const k = kecamatanAt(merged.lat, merged.lon); if (k) { out.kecamatan = k; merged.kecamatan = k; } }
  if (!current && !merged.nama) err.nama = 'Wajib diisi';
  if ('nama' in out && !out.nama) err.nama = 'Wajib diisi';
  if (merged.terbit === 1) {
    const need = { nama: 'nama', status: 'status', kategori: 'kategori', kecamatan: 'kecamatan', lat: 'koordinat' };
    for (const [k, label] of Object.entries(need)) if (merged[k] == null || merged[k] === '') err[k] = err[k] || `Wajib diisi sebelum diterbitkan (${label})`;
  }
  if (Object.keys(err).length) throw new HttpError(400, 'Data belum valid', err);
  return out;
}

const fotoUrl = f => ({ id: f.id, url: `/uploads/foto/${f.file}`, thumb: `/uploads/foto/${f.thumb}`, lebar: f.lebar, tinggi: f.tinggi, keterangan: f.keterangan, sumber: f.sumber, utama: !!f.utama });

export function serialize(o, { admin = false, fotos = null } = {}) {
  const x = { ...o, nilai_penting: JSON.parse(o.nilai_penting || '[]'), terbit: !!o.terbit, sk_url: o.sk_file ? `/uploads/sk/${o.sk_file}` : '' };
  delete x.sk_file;
  if (!admin) { delete x.catatan_internal; delete x.dibuat; }
  if (fotos) x.foto = fotos.map(fotoUrl);
  return x;
}

export function list({ admin }) {
  const rows = db.prepare(`SELECT o.*, (SELECT thumb FROM foto f WHERE f.objek_id = o.id ORDER BY f.utama DESC, f.urutan, f.id LIMIT 1) AS _thumb
    FROM objek o ${admin ? '' : 'WHERE o.terbit = 1'} ORDER BY o.kode`).all();
  return rows.map(r => { const t = r._thumb; delete r._thumb; const x = serialize(r, { admin }); x.thumb = t ? `/uploads/foto/${t}` : ''; return x; });
}

export function getRow(idOrSlug) {
  const r = /^\d+$/.test(String(idOrSlug)) ? db.prepare('SELECT * FROM objek WHERE id = ?').get(Number(idOrSlug)) : db.prepare('SELECT * FROM objek WHERE slug = ?').get(String(idOrSlug));
  return r || null;
}
export function fotosOf(id) { return db.prepare('SELECT * FROM foto WHERE objek_id = ? ORDER BY utama DESC, urutan, id').all(id); }

export function create(input) {
  const v = clean(input);
  return tx(() => {
    const kode = nextKode(v.kecamatan || '');
    const slug = uniqueSlug(slugify(v.nama));
    const cols = ['kode', 'slug', ...Object.keys(v)];
    const r = db.prepare(`INSERT INTO objek (${cols.join(',')}) VALUES (${cols.map(() => '?').join(',')})`).run(kode, slug, ...Object.values(v));
    return getRow(Number(r.lastInsertRowid));
  });
}

export function update(id, input) {
  const cur = getRow(id);
  if (!cur) throw new HttpError(404, 'Objek tidak ditemukan');
  const v = clean(input, cur);
  if (!Object.keys(v).length) return cur;
  return tx(() => {
    if (v.nama && v.nama !== cur.nama) v.slug = uniqueSlug(slugify(v.nama), cur.id);
    v.diubah = new Date().toISOString().replace(/\.\d+Z$/, 'Z');
    db.prepare(`UPDATE objek SET ${Object.keys(v).map(k => `${k} = ?`).join(', ')} WHERE id = ?`).run(...Object.values(v), cur.id);
    return getRow(cur.id);
  });
}

export function rm(id) {
  const cur = getRow(id);
  if (!cur) throw new HttpError(404, 'Objek tidak ditemukan');
  const fotos = fotosOf(cur.id);
  db.prepare('DELETE FROM objek WHERE id = ?').run(cur.id);
  for (const f of fotos) { unlinkQuiet(path.join(UPLOAD_DIR, 'foto', f.file)); unlinkQuiet(path.join(UPLOAD_DIR, 'foto', f.thumb)); }
  if (cur.sk_file) unlinkQuiet(path.join(UPLOAD_DIR, 'sk', cur.sk_file));
}
export function unlinkQuiet(p) { try { fs.unlinkSync(p); } catch { /* sudah tidak ada */ } }
