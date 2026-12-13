// Ekspor KML/GeoJSON (kompatibel Google Earth dan Google My Maps) serta impor KML/KMZ menjadi draf.
import { XMLParser } from 'fast-xml-parser';
import { unzipSync, strFromU8 } from 'fflate';

const x = s => String(s ?? '').replace(/[<>&'"]/g, c => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', "'": '&apos;', '"': '&quot;' }[c]));
const cdata = s => String(s ?? '').replace(/]]>/g, ']]]]><![CDATA[>');

export function toKML(items, base) {
  const pm = items.filter(o => o.lat != null).map(o => {
    const url = `${base}/#${o.slug}`;
    const desc = `${o.ringkasan ? `<p>${x(o.ringkasan)}</p>` : ''}<p>${x(o.status)} · ${x(o.kategori)} · Kec. ${x(o.kecamatan)}</p>${o.sk_nomor ? `<p>SK: ${x(o.sk_nomor)}${o.sk_tanggal ? ` (${x(o.sk_tanggal)})` : ''}</p>` : ''}<p><a href="${x(url)}">${x(url)}</a></p>`;
    const ext = ['kode', 'status', 'kategori', 'peringkat', 'kecamatan', 'desa', 'alamat', 'sk_nomor', 'sk_tanggal', 'akurasi']
      .map(k => `<Data name="${k}"><value>${x(o[k])}</value></Data>`).join('');
    return `<Placemark><name>${x(o.nama)}</name><styleUrl>#${o.status}</styleUrl><description><![CDATA[${cdata(desc)}]]></description><ExtendedData>${ext}</ExtendedData><Point><coordinates>${o.lon},${o.lat},0</coordinates></Point></Placemark>`;
  }).join('\n');
  const style = (id, color) => `<Style id="${id}"><IconStyle><color>${color}</color><scale>1.1</scale><Icon><href>https://maps.google.com/mapfiles/kml/shapes/placemark_circle.png</href></Icon></IconStyle></Style>`;
  return `<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Cagar Budaya Kabupaten Langkat</name>
<description>Sumber: ${x(base)}</description>
${style('CB', 'ff1e37c8')}${style('ODCB', 'ff2a9df4')}
${pm}
</Document></kml>`;
}

export function toGeoJSON(items, base) {
  return {
    type: 'FeatureCollection',
    features: items.filter(o => o.lat != null).map(o => ({
      type: 'Feature', geometry: { type: 'Point', coordinates: [o.lon, o.lat] },
      properties: { kode: o.kode, nama: o.nama, status: o.status, kategori: o.kategori, peringkat: o.peringkat, kecamatan: o.kecamatan, desa: o.desa,
        alamat: o.alamat, sk_nomor: o.sk_nomor, sk_tanggal: o.sk_tanggal, akurasi: o.akurasi, ringkasan: o.ringkasan, url: `${base}/#${o.slug}` },
    })),
  };
}

const stripHtml = s => String(s ?? '').replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').trim();

/** Membaca KML (teks) atau KMZ (zip). Mengembalikan [{nama, deskripsi, lat, lon}]; hanya Placemark bertitik. */
export function parseKML(buf) {
  let text;
  if (buf[0] === 0x50 && buf[1] === 0x4b) { // PK: KMZ
    const files = unzipSync(new Uint8Array(buf), { filter: f => f.name.toLowerCase().endsWith('.kml') && f.originalSize < 20e6 });
    const name = Object.keys(files)[0];
    if (!name) throw new Error('KMZ tidak berisi berkas .kml');
    text = strFromU8(files[name]);
  } else text = buf.toString('utf8');
  if (/<!DOCTYPE|<!ENTITY/i.test(text)) throw new Error('KML dengan DOCTYPE/ENTITY tidak diterima');
  const doc = new XMLParser({ ignoreAttributes: true, removeNSPrefix: true, processEntities: false, isArray: n => n === 'Placemark' || n === 'Folder' || n === 'Document' }).parse(text);
  const out = [];
  const walk = node => {
    if (!node || typeof node !== 'object') return;
    for (const pm of node.Placemark || []) {
      const c = pm.Point?.coordinates ?? pm.MultiGeometry?.Point?.coordinates;
      if (!c) continue;
      const [lon, lat] = String(c).trim().split(/[\s,]+/).map(Number);
      if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
      out.push({ nama: stripHtml(pm.name).slice(0, 200) || 'Tanpa nama', deskripsi: stripHtml(pm.description).slice(0, 20000), lat, lon });
    }
    for (const k of ['Document', 'Folder']) for (const ch of node[k] || []) walk(ch);
  };
  walk(doc.kml || doc);
  return out;
}
