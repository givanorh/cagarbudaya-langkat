// Geometri: batas kecamatan (OSM), uji titik dalam poligon, dan pembacaan tautan/teks koordinat Google Maps.
import fs from 'node:fs';
import path from 'node:path';

const kec = JSON.parse(fs.readFileSync(path.resolve('public/data/kecamatan.geojson'), 'utf8'));
export const KECAMATAN = kec.features.map(f => ({ nama: f.properties.name, kode: f.properties.ref }));
const KEC_NAMES = new Set(KECAMATAN.map(k => k.nama));

// Kotak batas Kabupaten Langkat diperlebar ±0,05° sebagai penyaring kasar
const allPts = kec.features.flatMap(f => f.geometry.coordinates.flat(2));
export const BBOX = {
  minLon: Math.min(...allPts.map(p => p[0])) - 0.05, maxLon: Math.max(...allPts.map(p => p[0])) + 0.05,
  minLat: Math.min(...allPts.map(p => p[1])) - 0.05, maxLat: Math.max(...allPts.map(p => p[1])) + 0.05,
};

function inRing(x, y, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function inPolygon(x, y, poly) { return inRing(x, y, poly[0]) && !poly.slice(1).some(h => inRing(x, y, h)); }

export function kecamatanAt(lat, lon) {
  for (const f of kec.features) if (f.geometry.coordinates.some(p => inPolygon(lon, lat, p))) return f.properties.name;
  return null;
}
export const isKecamatan = n => KEC_NAMES.has(n);
export const inBBox = (lat, lon) => lat >= BBOX.minLat && lat <= BBOX.maxLat && lon >= BBOX.minLon && lon <= BBOX.maxLon;

// ---- Pembacaan koordinat dari tautan atau teks ----
const NUM = '(-?\\d{1,3}(?:\\.\\d+)?)';
function dmsToDec(d, m, s, h) {
  const v = Number(d) + Number(m || 0) / 60 + Number(s || 0) / 3600;
  return /[SW]/i.test(h) ? -v : v;
}
function ok(lat, lon) {
  lat = Number(lat); lon = Number(lon);
  return Number.isFinite(lat) && Number.isFinite(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? { lat: +lat.toFixed(6), lon: +lon.toFixed(6) } : null;
}

/** Mengembalikan {lat, lon, cara} atau null. Urutan prioritas: titik tempat (!3d!4d) > parameter kueri > @pusat tampilan > teks. */
export function parseLokasi(input) {
  const s = String(input || '').trim();
  if (!s) return null;
  let m;
  if ((m = s.match(new RegExp(`!3d${NUM}!4d${NUM}`)))) return { ...ok(m[1], m[2]), cara: 'titik tempat Google Maps' };
  let url = null;
  try { url = new URL(s); } catch { /* bukan URL */ }
  if (url) {
    for (const k of ['query', 'q', 'destination', 'll', 'center', 'daddr', 'sll']) {
      const v = url.searchParams.get(k);
      if (v && (m = v.replace(/^loc:/, '').match(new RegExp(`^\\s*${NUM}\\s*,\\s*${NUM}`)))) {
        const r = ok(m[1], m[2]); if (r) return { ...r, cara: `parameter ${k}` };
      }
    }
    if ((m = s.match(new RegExp(`@${NUM},${NUM}`)))) { const r = ok(m[1], m[2]); if (r) return { ...r, cara: 'pusat tampilan peta (@)' }; }
    if ((m = decodeURIComponent(url.pathname).match(new RegExp(`/(?:place|search|dir)/(?:[^/]*/)?${NUM}\\s*,\\s*\\+?${NUM}`)))) { const r = ok(m[1], m[2]); if (r) return { ...r, cara: 'jalur URL' }; }
    return null;
  }
  // Teks DMS, contoh: 3°53'29.6"N 98°25'26.4"E atau 3°53'29,6" LU 98°25'26,4" BT
  const dms = /(\d{1,3})\s*°\s*(\d{1,2})?\s*['′]?\s*(\d{1,2}(?:[.,]\d+)?)?\s*["″]?\s*L?([NSU])\s*[, ]?\s*(\d{1,3})\s*°\s*(\d{1,2})?\s*['′]?\s*(\d{1,2}(?:[.,]\d+)?)?\s*["″]?\s*B?([EWTB])/i;
  if ((m = s.match(dms))) {
    const lat = dmsToDec(m[1], m[2], (m[3] || '0').replace(',', '.'), /S/i.test(m[4]) ? 'S' : 'N');
    const lon = dmsToDec(m[5], m[6], (m[7] || '0').replace(',', '.'), /[WB]/i.test(m[8]) ? 'W' : 'E');
    const r = ok(lat, lon); if (r) return { ...r, cara: 'teks derajat-menit-detik' };
  }
  if ((m = s.match(new RegExp(`^${NUM}\\s*[,; ]\\s*${NUM}$`)))) { const r = ok(m[1], m[2]); if (r) return { ...r, cara: 'teks desimal' }; }
  return null;
}

const SHORT_HOSTS = new Set(['maps.app.goo.gl', 'goo.gl', 'g.co']);
const GOOGLE_HOST = /(^|\.)google\.[a-z.]+$|(^|\.)goo\.gl$|^g\.co$/;
export const isShortLink = s => { try { return SHORT_HOSTS.has(new URL(s).hostname); } catch { return false; } };

/** Mengikuti pengalihan tautan pendek Google Maps (maks. 5 lompatan, hanya domain Google). */
export async function resolveShortLink(s) {
  let cur = s;
  for (let i = 0; i < 5; i++) {
    const u = new URL(cur);
    if (u.protocol !== 'https:' || !GOOGLE_HOST.test(u.hostname)) throw new Error('Tautan bukan domain Google');
    if (!SHORT_HOSTS.has(u.hostname) && parseLokasi(cur)) return cur;
    const r = await fetch(cur, { redirect: 'manual', signal: AbortSignal.timeout(5000), headers: { 'user-agent': 'Mozilla/5.0 cagarbudaya-langkat' } });
    const loc = r.headers.get('location');
    if (!loc) return cur;
    cur = new URL(loc, cur).toString();
  }
  return cur;
}
