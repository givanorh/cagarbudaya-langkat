# Catatan untuk agen (Claude, Codex, Hermes)

- Aplikasi: peta CB/ODCB Kabupaten Langkat, `cagarbudaya.zivdec.io`. Node 22 + Express 5 + `node:sqlite`, frontend tanpa framework (Leaflet lokal di `public/vendor`).
- Bahasa antarmuka dan dokumentasi: Indonesia (EYD). Hindari penghubung " —".
- Jalankan `npm test` sebelum commit. Uji peramban: `python3 test/e2e.py` dengan server lokal dan variabel `PW`.
- Kolom yang boleh diisi lewat API dibatasi daftar `FIELDS` di `src/db.js`. Menambah kolom berarti: ubah skema (tambah `ALTER TABLE` yang aman untuk data lama), `FIELDS`, validasi di `src/objek.js`, formulir admin, dan tampilan publik.
- Nilai dari data selalu di-escape (`CB.esc`) sebelum masuk HTML.
- Deploy dan cadangan: `DEPLOY.md`. Data produksi ada di volume Docker `cagarbudaya-data`; jangan hapus volume tersebut.
