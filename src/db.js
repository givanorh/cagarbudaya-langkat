// Lapisan data: SQLite bawaan Node (node:sqlite). Satu berkas basis data di DATA_DIR.
import { DatabaseSync } from 'node:sqlite';
import fs from 'node:fs';
import path from 'node:path';

export const DATA_DIR = process.env.DATA_DIR || path.resolve('data-local');
export const UPLOAD_DIR = path.join(DATA_DIR, 'uploads');
fs.mkdirSync(path.join(UPLOAD_DIR, 'foto'), { recursive: true });
fs.mkdirSync(path.join(UPLOAD_DIR, 'sk'), { recursive: true });

export const db = new DatabaseSync(path.join(DATA_DIR, 'cagarbudaya.db'));
db.exec(`PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON; PRAGMA busy_timeout = 3000;`);

db.exec(`
CREATE TABLE IF NOT EXISTS objek (
  id INTEGER PRIMARY KEY,
  kode TEXT UNIQUE NOT NULL,
  slug TEXT UNIQUE NOT NULL,
  nama TEXT NOT NULL,
  nama_lain TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'ODCB' CHECK (status IN ('CB','ODCB')),
  kategori TEXT NOT NULL DEFAULT '' CHECK (kategori IN ('','benda','bangunan','struktur','situs','kawasan')),
  peringkat TEXT NOT NULL DEFAULT '' CHECK (peringkat IN ('','nasional','provinsi','kabupaten')),
  sk_nomor TEXT NOT NULL DEFAULT '',
  sk_tanggal TEXT NOT NULL DEFAULT '',
  sk_file TEXT NOT NULL DEFAULT '',
  no_registrasi TEXT NOT NULL DEFAULT '',
  kecamatan TEXT NOT NULL DEFAULT '',
  desa TEXT NOT NULL DEFAULT '',
  alamat TEXT NOT NULL DEFAULT '',
  lat REAL,
  lon REAL,
  akurasi TEXT NOT NULL DEFAULT 'tepat' CHECK (akurasi IN ('tepat','perkiraan')),
  periode TEXT NOT NULL DEFAULT '',
  bahan TEXT NOT NULL DEFAULT '',
  kondisi TEXT NOT NULL DEFAULT '' CHECK (kondisi IN ('','baik','rusak ringan','rusak berat','puing')),
  pemilik TEXT NOT NULL DEFAULT '',
  pengelola TEXT NOT NULL DEFAULT '',
  ringkasan TEXT NOT NULL DEFAULT '',
  deskripsi TEXT NOT NULL DEFAULT '',
  nilai_penting TEXT NOT NULL DEFAULT '[]',
  sumber TEXT NOT NULL DEFAULT '',
  catatan_internal TEXT NOT NULL DEFAULT '',
  terbit INTEGER NOT NULL DEFAULT 0 CHECK (terbit IN (0,1)),
  dibuat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  diubah TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  CHECK ((lat IS NULL AND lon IS NULL) OR (lat BETWEEN -90 AND 90 AND lon BETWEEN -180 AND 180))
);
CREATE INDEX IF NOT EXISTS objek_terbit ON objek(terbit);
CREATE INDEX IF NOT EXISTS objek_kecamatan ON objek(kecamatan);

CREATE TABLE IF NOT EXISTS foto (
  id INTEGER PRIMARY KEY,
  objek_id INTEGER NOT NULL REFERENCES objek(id) ON DELETE CASCADE,
  file TEXT NOT NULL,
  thumb TEXT NOT NULL,
  lebar INTEGER NOT NULL,
  tinggi INTEGER NOT NULL,
  keterangan TEXT NOT NULL DEFAULT '',
  sumber TEXT NOT NULL DEFAULT '',
  utama INTEGER NOT NULL DEFAULT 0 CHECK (utama IN (0,1)),
  urutan INTEGER NOT NULL DEFAULT 0,
  dibuat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);
CREATE INDEX IF NOT EXISTS foto_objek ON foto(objek_id);

CREATE TABLE IF NOT EXISTS sesi (
  token_hash TEXT PRIMARY KEY,
  kedaluwarsa INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS pengaturan (
  kunci TEXT PRIMARY KEY,
  nilai TEXT NOT NULL
);
`);

export const KATEGORI = ['benda', 'bangunan', 'struktur', 'situs', 'kawasan'];
export const PERINGKAT = ['nasional', 'provinsi', 'kabupaten'];
export const KONDISI = ['baik', 'rusak ringan', 'rusak berat', 'puing'];
export const NILAI = ['sejarah', 'ilmu pengetahuan', 'pendidikan', 'agama', 'kebudayaan'];

// Kolom yang boleh diisi lewat API (daftar putih, mencegah mass assignment)
export const FIELDS = ['nama', 'nama_lain', 'status', 'kategori', 'peringkat', 'sk_nomor', 'sk_tanggal', 'no_registrasi',
  'kecamatan', 'desa', 'alamat', 'lat', 'lon', 'akurasi', 'periode', 'bahan', 'kondisi', 'pemilik', 'pengelola',
  'ringkasan', 'deskripsi', 'nilai_penting', 'sumber', 'catatan_internal', 'terbit'];

export function getSetting(k) {
  const r = db.prepare('SELECT nilai FROM pengaturan WHERE kunci = ?').get(k);
  return r ? r.nilai : null;
}
export function setSetting(k, v) {
  db.prepare('INSERT INTO pengaturan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai').run(k, v);
}

export function tx(fn) {
  db.exec('BEGIN IMMEDIATE');
  try { const r = fn(); db.exec('COMMIT'); return r; } catch (e) { db.exec('ROLLBACK'); throw e; }
}
