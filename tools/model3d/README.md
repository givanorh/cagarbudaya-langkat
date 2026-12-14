# Pipa model 3D (/3d)

Skrip pembuat model 3D yang disajikan di `public/model3d/`. Skrip ini tidak dipakai saat situs berjalan; hasilnya sudah tersimpan di repo.

## Kebutuhan

- Python 3.13 dengan `bpy==5.3.1`, `numpy`, `scipy`, `Pillow`.
- `@gltf-transform/cli` 4.x (perintah `gltf-transform`) untuk optimasi.
- Data rujukan (tidak disimpan di repo): `osm_tanjungpura_3d.json` (Overpass: jalan, perairan, bangunan di sekitar Tanjung Pura) dan jejak alur Sungai Mati yang sudah tercatat sebagai koordinat piksel di `env/geo.py`.

Jalur berkas di skrip masih mengacu ke ruang kerja pembuat (`/home/claude/...`); sesuaikan `HERE`, `OUT`, dan jalur data rujukan sebelum menjalankan ulang.

## Urutan kerja

1. `python3 textures.py` membuat tekstur detail berulang (512 px) di `tex/`.
2. `python3 export_all.py` membangun dan mengekspor aset satu per satu ke `out/raw/`, lalu `optimize.sh` (weld, dedup, instance, quantize, prune) ke `out/opt/`.
3. `python3 env/env_data.py` menghitung data kawasan (penempatan aset, sungai dan terusan, medan, jalan, jembatan, rumah kampung, vegetasi, kapal).
4. `python3 env/build_env.py` mengekspor `env-base.gltf`, `env-props.gltf`, dan `env.json`.
5. `python3 catalog.py` menulis `public/model3d/aset.json` (judul, ringkasan, catatan rekonstruksi).
6. Salin `out/opt/*` dan `out/env.json` ke `public/model3d/`.
7. Jalankan `python3 tools/model3d/kapal_detail.py` dari akar repositori untuk memasang ulang kedua kapal layar setelah ekspor.
8. Jalankan `npm run build:3d` untuk membundel penampil `web3d/main.js` ke `public/js/3d.js` jika kode penampil berubah.

## Kapal layar

![Perahu dagang Melayu di kiri dan tongkang Tionghoa di kanan](kapal-layar.jpg)

Perahu dagang Melayu memakai atap kajang dan layar berwarna gading. Tongkang Tionghoa memiliki kabin buritan dengan jendela berkisi serta layar cokelat berbilah. Ragam hias dan muatan geladak merupakan interpretasi visual. Pratinjau ini dirender di Blender dengan pencahayaan dan susunan kapal khusus agar detailnya terlihat.

Untuk memperbarui kedua model saja, jalankan langkah 7 dengan Python dan NumPy. Skrip bisa dijalankan berulang kali pada hasil ekspor yang tersimpan. Untuk menguji di salinan folder model, berikan jalurnya sebagai argumen pertama.

- `kapal-dagang.gltf` dan `env-base.gltf` memakai geometri bersama di `kapal-layar.bin` dan tekstur kain di `tex/layar.png`. Terbitkan keempat berkas ini bersama.
- Pertahankan `kapal-dagang.bin` dan `env-base.bin` karena keduanya masih memuat objek lain. Simpul induk `Kapal_XX` mempertahankan transformasi dan hubungan dengan rute di `env.json`.
- Untuk memeriksa hasil, buka galeri kapal, lalu lihat perahu dan tongkang di kawasan. Periksa garis air, tali, layar, dan posisi muatan dari kedua sisi.

## Koordinat

Titik asal lokal: lintang 3,8925; bujur 98,4245. Sumbu x ke timur dan y ke utara dalam meter: x = (bujur - 98,4245) x 111064,6 dan y = (lintang - 3,8925) x 110574. Di three.js, posisi menjadi (x, z, -y). Arah muka aset (`heading`) diukur searah jarum jam dari utara; rotasi lokal = 180 - heading.
