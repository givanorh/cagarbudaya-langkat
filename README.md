# Peta Cagar Budaya Kabupaten Langkat

Peta web Cagar Budaya (CB) dan Objek Diduga Cagar Budaya (ODCB) se-Kabupaten Langkat di `cagarbudaya.zivdec.io`, dengan panel admin untuk menambah dan mengubah data.

## Fitur

Peta publik:
- Peta Leaflet yang bisa di-zoom sampai tingkat bangunan, dengan batas 23 kecamatan dan batas kabupaten dari OpenStreetMap.
- Tiga peta dasar: peta yang mengikuti tema (CARTO Voyager atau Dark Matter), citra satelit Esri, dan OpenStreetMap.
- Mode gelap dan terang, tersimpan di peramban.
- Klik penanda memunculkan jendela ringkasan: foto utama, status, kategori, lokasi, koordinat, nomor dan tanggal SK beserta PDF, tombol Google Maps dan Rute.
- Laci detail berisi galeri foto, deskripsi lengkap, nilai penting, dan sumber. Setiap objek punya tautan sendiri, misalnya `/#masjid-azizi`.
- Pencarian dan filter status, kecamatan, kategori; pengelompokan penanda pada zoom jauh; tombol lokasi saya.
- Unduhan KML (dibuka di Google Earth dan Google My Maps) dan GeoJSON.

Panel admin (`/admin`, satu akun):
- Tambah, ubah, hapus objek; status draf atau terbit.
- Lokasi dari klik peta, geser penanda, tempel tautan Google Maps (termasuk tautan pendek `maps.app.goo.gl`), atau teks koordinat desimal dan derajat-menit-detik. Kecamatan terisi otomatis dari koordinat.
- Unggah foto (otomatis dikecilkan ke WebP 1600 px dan gambar mini 480 px, metadata EXIF dibuang) dan PDF SK.
- Impor KML/KMZ dari Google My Maps sebagai draf.
- Kode objek otomatis `LKT-<nomor kecamatan>-<urut>`, misalnya `LKT-11-001`.

## Isian data objek

| Kelompok | Isian |
|---|---|
| Identitas | nama, nama lain, status (CB/ODCB), kategori (benda, bangunan, struktur, situs, kawasan), peringkat (nasional, provinsi, kabupaten) |
| Penetapan | nomor SK, tanggal SK, PDF SK, nomor registrasi nasional |
| Lokasi | lintang, bujur, akurasi (tepat/perkiraan), kecamatan, desa/kelurahan, alamat |
| Fisik | periode, bahan, kondisi (baik, rusak ringan, rusak berat, puing), pemilik, pengelola |
| Narasi | ringkasan (maks. 400 karakter), deskripsi, nilai penting, sumber |
| Media | foto (keterangan, sumber, foto utama) |
| Internal | catatan internal (tidak tampil publik), status terbit |

Syarat terbit: nama, status, kategori, kecamatan, dan koordinat terisi.

## Struktur

```
src/server.js     API dan berkas statis (Express 5)
src/db.js         skema SQLite (node:sqlite bawaan Node 22)
src/objek.js      validasi, kode otomatis, serialisasi publik/admin
src/auth.js       login admin tunggal (scrypt, cookie HttpOnly, pembatas percobaan)
src/geo.js        batas kecamatan, titik dalam poligon, pembaca tautan Google Maps
src/kml.js        ekspor KML/GeoJSON, impor KML/KMZ
src/cli.js        set-password, seed, backup
public/           halaman publik, admin, pustaka peta lokal, batas wilayah
test/             tabel uji API/keamanan (npm test) dan uji peramban (test/e2e.py)
```

## Pengembangan lokal

```bash
npm install
npm run vendor            # salin Leaflet ke public/vendor (sudah ada di repo)
npm run seed              # 14 objek Tanjung Pura
npm run set-password
COOKIE_SECURE=0 npm start # http://localhost:8080
npm test
```

Deploy: lihat [DEPLOY.md](DEPLOY.md).

## Sumber data dan lisensi

Batas kecamatan dan kabupaten: OpenStreetMap (ODbL), relasi 8483352 dan 23 relasi kecamatan, disederhanakan ±20 m. Data awal Tanjung Pura berasal dari tesis Givano Ramadhan (Magister Perencanaan Kepariwisataan ITB). Koordinat objek bertanda perkiraan perlu diverifikasi di lapangan.

## Model 3D (`/3d`)

Halaman `/3d` menampilkan model 3D cagar budaya Tanjung Pura yang dapat diputar dan diperbesar, satu per satu atau dalam tampilan kawasan sekitar 1920-an. Penampil ditulis di `web3d/main.js` (three.js) dan dibundel ke `public/js/3d.js` dengan `npm run build:3d` agar patuh CSP. Berkas model ada di `public/model3d/` (glTF terkuantisasi dengan tekstur bersama di `tex/`). Daftar dan teks keterangan ada di `public/model3d/aset.json`; penempatan di kawasan ada di `public/model3d/env.json`. Skrip pembuat model ada di `tools/model3d/`.

### Potret 3D Sultan Abdul Aziz

Buka [galeri Sultan Abdul Aziz](https://cagarbudaya.zivdec.io/3d#sultan-abdul-aziz) di situs atau unduh [model GLB](public/model3d/sultan-abdul-aziz.glb). Galeri menampilkan pose berdiri. Pada tampilan kawasan Langkat Era Sultan Abdul Aziz, model yang sama berjalan dengan klip `Walk` di alun-alun Istana Darussalam bersama pembawa payung kuning.

[![Pose berdiri dari depan dan samping serta cuplikan langkah Sultan](tools/model3d/sultan-abdul-aziz-views.jpg)](tools/model3d/sultan-abdul-aziz.jpg)

Dua potret menjadi acuan wajah dan busana. Warna biru dan sulaman daun mengikuti potret berwarna. Celana terang dan garis di sisi luar kaki mengacu pada potret hitam putih. Potret seluruh tubuh membantu memperkirakan posisi tangan, lipatan celana, dan bentuk sepatu.

- [Rijksmuseum, RP-F-2013-23-19](https://id.rijksmuseum.nl/200792131), foto karya Carl J. Kleingrothe bertanggal 28 Mei 1911.
- [Rijksmuseum, RP-F-2003-106-2](https://www.rijksmuseum.nl/nl/collectie/object/Portret-van-Sultan-Abdoel-Aziz-Abdoel-Djalil-Rachmat-Sjah--69773d3ca1ce6fe67eb66ce499d07c3e), potret dari album foto Sumatra, 1900–1919.
- [Wereldmuseum Amsterdam, TM-10018806](https://commons.wikimedia.org/wiki/File:COLLECTIE_TROPENMUSEUM_Portret_van_de_sultan_van_Langkat_TMnr_10018806.jpg), potret sekitar 1923.

Proporsi tubuh yang sedikit gempal dan perut yang menonjol mengikuti arahan rekonstruksi. Ukuran yang tercantum di katalog museum merujuk pada lembar foto. Tinggi badan Sultan tidak dapat dipastikan dari foto-foto itu. Tekstur wajah dan pakaian dibuat dengan bantuan AI. Pose, langkah, cincin, dan detail di bagian belakang seragam merupakan interpretasi artistik.

#### Menggunakan klip berjalan

Berkas GLB menyertakan tekstur, kerangka 21 tulang dan klip `Walk` berdurasi 1,2 detik. Model menghadap +Z dengan sumbu atas +Y dan telapak sepatu pada Y = 0. Tinggi model termasuk penutup kepala sekitar 1,64 m.

Klip berulang di tempat. Untuk menggerakkan tokoh di sepanjang jalur, gunakan `THREE.AnimationMixer` pada `gltf.scene`, mainkan `gltf.animations.find(clip => clip.name === 'Walk')`, lalu panggil `mixer.update(dt)` setiap bingkai dengan `dt` dalam detik. Gerakkan grup induk ke depan sekitar 0,72 m/detik pada kecepatan klip normal. Sesuaikan perpindahan dengan skala model dan kecepatan putar klip.
