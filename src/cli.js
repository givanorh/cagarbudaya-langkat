// Perintah server: set-password (interaktif, sandi tidak tampil) dan seed (isi awal 14 objek Tanjung Pura).
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { db } from './db.js';
import { setAdminPassword, ADMIN_USER } from './auth.js';
import * as O from './objek.js';

function askHidden(q) {
  return new Promise(resolve => {
    const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: true });
    rl._writeToOutput = s => { if (s.startsWith(q)) rl.output.write(q); else if (s.includes('\n') || s.includes('\r')) rl.output.write('\n'); };
    rl.question(q, a => { rl.close(); resolve(a); });
  });
}

const cmd = process.argv[2];
if (cmd === 'set-password') {
  if (!process.stdin.isTTY) { console.error('Jalankan di terminal interaktif: docker compose exec -it app npm run set-password'); process.exit(1); }
  const a = await askHidden(`Kata sandi baru untuk "${ADMIN_USER}" (min. 10 karakter): `);
  const b = await askHidden('Ulangi kata sandi: ');
  if (a !== b) { console.error('Kata sandi tidak sama. Tidak ada perubahan.'); process.exit(1); }
  try { setAdminPassword(a); console.log('Kata sandi admin tersimpan. Semua sesi lama dicabut.'); }
  catch (e) { console.error(e.message); process.exit(1); }
} else if (cmd === 'seed') {
  const n = db.prepare('SELECT COUNT(*) n FROM objek').get().n;
  if (n > 0 && !process.argv.includes('--force')) { console.log(`Basis data sudah berisi ${n} objek. Seed dilewati (pakai --force untuk tetap menambah).`); process.exit(0); }
  const items = JSON.parse(fs.readFileSync(path.resolve('src/seed-tanjungpura.json'), 'utf8'));
  for (const it of items) { const r = O.create(it); console.log(`${r.kode}  ${r.nama}${r.terbit ? '' : '  (draf)'}`); }
  console.log(`${items.length} objek ditambahkan.`);
} else if (cmd === 'backup') {
  // Salinan basis data yang konsisten walau server sedang berjalan
  const { DATA_DIR } = await import('./db.js');
  const dir = path.join(DATA_DIR, 'backup');
  fs.mkdirSync(dir, { recursive: true });
  const stamp = new Date().toISOString().slice(0, 19).replace(/[-:T]/g, '');
  const out = path.join(dir, `cagarbudaya-${stamp}.db`);
  db.exec(`VACUUM INTO '${out.replace(/'/g, "''")}'`);
  const files = fs.readdirSync(dir).filter(f => f.endsWith('.db')).sort();
  for (const f of files.slice(0, Math.max(0, files.length - 14))) fs.unlinkSync(path.join(dir, f)); // simpan 14 cadangan terakhir
  console.log(out);
} else {
  console.log('Perintah: set-password | seed [--force] | backup');
}
