// Autentikasi admin tunggal: kata sandi scrypt di tabel pengaturan, sesi berbasis cookie HttpOnly.
import crypto from 'node:crypto';
import { db, getSetting, setSetting } from './db.js';

const SESSION_DAYS = 7;
const COOKIE = 'cb_sid';
export const ADMIN_USER = process.env.ADMIN_USERNAME || 'admin';
const SECURE = process.env.COOKIE_SECURE !== '0';

export function hashPassword(pw) {
  const salt = crypto.randomBytes(16);
  const key = crypto.scryptSync(pw, salt, 64, { N: 16384, r: 8, p: 1 });
  return `scrypt$${salt.toString('base64')}$${key.toString('base64')}`;
}
function verifyPassword(pw, stored) {
  if (!stored) return false;
  const [alg, s, k] = stored.split('$');
  if (alg !== 'scrypt') return false;
  const key = Buffer.from(k, 'base64');
  const got = crypto.scryptSync(pw, Buffer.from(s, 'base64'), key.length, { N: 16384, r: 8, p: 1 });
  return crypto.timingSafeEqual(key, got);
}
export function setAdminPassword(pw) {
  if (typeof pw !== 'string' || pw.length < 10) throw new Error('Kata sandi minimal 10 karakter');
  setSetting('admin_hash', hashPassword(pw));
  db.prepare('DELETE FROM sesi').run(); // semua sesi lama dicabut
}
export const adminReady = () => !!getSetting('admin_hash');

const sha = t => crypto.createHash('sha256').update(t).digest('hex');
function parseCookies(h = '') {
  return Object.fromEntries(h.split(';').map(p => p.trim().split('=')).filter(p => p[0]).map(([k, ...v]) => [k, decodeURIComponent(v.join('='))]));
}

// Pembatas percobaan masuk: 8 kali gagal per IP per 15 menit
const fails = new Map();
function limited(ip) {
  const now = Date.now(), r = fails.get(ip);
  if (r && now - r.t < 15 * 60e3) return r.n >= 8;
  return false;
}
function noteFail(ip) {
  const now = Date.now(), r = fails.get(ip);
  if (!r || now - r.t >= 15 * 60e3) fails.set(ip, { n: 1, t: now }); else r.n++;
  if (fails.size > 5000) fails.clear();
}

export function login(req, res) {
  const ip = req.ip;
  if (limited(ip)) return res.status(429).json({ error: 'Terlalu banyak percobaan. Coba lagi 15 menit lagi.' });
  const { username, password } = req.body || {};
  const shaBuf = t => crypto.createHash('sha256').update(t).digest();
  const okUser = typeof username === 'string' && crypto.timingSafeEqual(shaBuf(username), shaBuf(ADMIN_USER));
  const okPass = typeof password === 'string' && password.length <= 200 && verifyPassword(password, getSetting('admin_hash'));
  if (!okUser || !okPass) { noteFail(ip); return res.status(401).json({ error: 'Nama pengguna atau kata sandi salah' }); }
  fails.delete(ip);
  const token = crypto.randomBytes(32).toString('base64url');
  const exp = Date.now() + SESSION_DAYS * 864e5;
  db.prepare('DELETE FROM sesi WHERE kedaluwarsa < ?').run(Date.now());
  db.prepare('INSERT INTO sesi (token_hash, kedaluwarsa) VALUES (?, ?)').run(sha(token), exp);
  res.setHeader('Set-Cookie', `${COOKIE}=${token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=${SESSION_DAYS * 86400}${SECURE ? '; Secure' : ''}`);
  res.json({ ok: true, username: ADMIN_USER });
}

export function logout(req, res) {
  const t = parseCookies(req.headers.cookie)[COOKIE];
  if (t) db.prepare('DELETE FROM sesi WHERE token_hash = ?').run(sha(t));
  res.setHeader('Set-Cookie', `${COOKIE}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0${SECURE ? '; Secure' : ''}`);
  res.json({ ok: true });
}

/** Menandai req.admin = true bila cookie sesi sah. Tidak menolak permintaan. */
export function session(req, _res, next) {
  const t = parseCookies(req.headers.cookie)[COOKIE];
  req.admin = false;
  if (t) {
    const r = db.prepare('SELECT kedaluwarsa FROM sesi WHERE token_hash = ?').get(sha(t));
    req.admin = !!r && r.kedaluwarsa > Date.now();
  }
  next();
}

/** Wajib login. Untuk metode pengubah data juga wajib header X-Requested-With (penangkal CSRF lapis kedua). */
export function requireAdmin(req, res, next) {
  if (!req.admin) return res.status(401).json({ error: 'Perlu login admin' });
  if (req.method !== 'GET' && req.get('x-requested-with') !== 'fetch') return res.status(403).json({ error: 'Permintaan ditolak' });
  next();
}
