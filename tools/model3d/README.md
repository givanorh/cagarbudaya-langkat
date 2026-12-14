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
6. Salin `out/opt/*` dan `out/env.json` ke `public/model3d/`, lalu `npm run build:3d` untuk membundel penampil `web3d/main.js` ke `public/js/3d.js`.

## Koordinat

Titik asal lokal: lintang 3,8925; bujur 98,4245. Sumbu x ke timur dan y ke utara dalam meter: x = (bujur - 98,4245) x 111064,6 dan y = (lintang - 3,8925) x 110574. Di three.js, posisi menjadi (x, z, -y). Arah muka aset (`heading`) diukur searah jarum jam dari utara; rotasi lokal = 180 - heading.
