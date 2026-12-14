# Panduan deploy cagarbudaya.zivdec.io

Dokumen ini ditulis untuk Claude di PC Vano yang menjalankan deploy ke VPS (Virtual Private Server) Hostinger lewat SSH (Secure Shell). Ikuti langkah berurutan. Setiap langkah punya pemeriksaan; berhenti dan laporkan ke Vano bila pemeriksaan gagal.

## 0. Prasyarat

- DNS `cagarbudaya.zivdec.io` sudah mengarah ke IP VPS (177.202.252.204), sama dengan `data.zivdec.io`.
- VPS Ubuntu dengan Docker dan Docker Compose v2 (`docker compose version`).
- Akses SSH ke VPS dari PC Vano.

Batasan kerja:
- Jangan mengubah, menghentikan, atau memulai ulang kontainer lain (Hermes, 9router, data.zivdec.io, dan lainnya).
- Pada konfigurasi reverse proxy, hanya tambahkan blok baru untuk `cagarbudaya.zivdec.io`. Buat cadangan berkas konfigurasi sebelum mengubahnya.
- Kata sandi admin diketik sendiri oleh Vano (langkah 5). Jangan meminta, menulis, atau menyimpan kata sandi.

## 1. Ambil kode

```bash
ssh <pengguna>@177.202.252.204
sudo mkdir -p /opt/cagarbudaya && sudo chown $USER /opt/cagarbudaya
git clone https://github.com/givanorh/cagarbudaya-langkat.git /opt/cagarbudaya
cd /opt/cagarbudaya
```

Pemeriksaan: `ls /opt/cagarbudaya` menampilkan `Dockerfile`, `docker-compose.yml`, `src`, `public`.

## 2. Pilih port lokal yang kosong

Aplikasi hanya mendengarkan di `127.0.0.1`, tidak terbuka langsung ke internet. Bawaan port 8095.

```bash
ss -ltnp | grep -E ':8095\b' || echo "8095 kosong"
```

Bila 8095 sudah dipakai, buat `.env` dari `.env.example` dan ganti `HOST_PORT` ke port kosong lain (misalnya 8096). Catat port ini untuk langkah 4.

## 3. Bangun dan jalankan kontainer

```bash
cd /opt/cagarbudaya
docker compose up -d --build
docker compose ps
curl -s http://127.0.0.1:8095/healthz
```

Pemeriksaan: status kontainer `healthy` (tunggu sampai 30 detik) dan `healthz` membalas `{"ok":true}`. Bila gagal, lihat `docker compose logs --tail=50 app`.

## 4. Pasang reverse proxy dan HTTPS

Cari tahu dulu apa yang melayani `data.zivdec.io` di port 80/443:

```bash
sudo ss -ltnp | grep -E ':(80|443)\b'
docker ps --format '{{.Names}}\t{{.Image}}\t{{.Ports}}' | grep -Ei 'nginx|caddy|traefik|proxy' || true
```

Ikuti satu cabang yang sesuai.

### 4a. Nginx di host (paling umum)

```bash
sudo cp -a /etc/nginx /root/nginx-cadangan-$(date +%Y%m%d%H%M)
sudo tee /etc/nginx/sites-available/cagarbudaya.zivdec.io >/dev/null <<'NGX'
server {
    listen 80;
    listen [::]:80;
    server_name cagarbudaya.zivdec.io;
    client_max_body_size 210m;
    location / {
        proxy_pass http://127.0.0.1:8095;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }
}
NGX
sudo ln -s /etc/nginx/sites-available/cagarbudaya.zivdec.io /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d cagarbudaya.zivdec.io --redirect
```

Ganti `8095` bila port di langkah 2 berbeda. Bila `certbot` belum terpasang: `sudo apt install certbot python3-certbot-nginx`. Jika `nginx -t` gagal, kembalikan dari cadangan dan laporkan.

### 4b. Caddy

Tambahkan blok berikut ke Caddyfile (cadangkan dulu), lalu `caddy reload` atau muat ulang kontainernya. HTTPS dibuat otomatis.

```
cagarbudaya.zivdec.io {
    request_body { max_size 210MB }
    reverse_proxy 127.0.0.1:8095
}
```

Jika Caddy berjalan di dalam kontainer, `127.0.0.1` merujuk ke kontainer itu sendiri. Gunakan `host.docker.internal:8095` (dengan `extra_hosts: ["host.docker.internal:host-gateway"]`) atau sambungkan kedua kontainer ke jaringan Docker yang sama dan pakai `cagarbudaya:8080`.

### 4c. Traefik

Tambahkan label pada layanan `app` di `docker-compose.yml`, sambungkan ke jaringan Traefik yang sudah ada, lalu `docker compose up -d`. Sesuaikan nama entrypoint, certresolver, dan jaringan dengan konfigurasi Traefik yang berjalan.

```yaml
    labels:
      - traefik.enable=true
      - traefik.http.routers.cagarbudaya.rule=Host(`cagarbudaya.zivdec.io`)
      - traefik.http.routers.cagarbudaya.entrypoints=websecure
      - traefik.http.routers.cagarbudaya.tls.certresolver=letsencrypt
      - traefik.http.services.cagarbudaya.loadbalancer.server.port=8080
```

Pemeriksaan untuk semua cabang:

```bash
curl -sI https://cagarbudaya.zivdec.io | head -5
curl -s https://cagarbudaya.zivdec.io/healthz
curl -sI https://data.zivdec.io | head -1
```

Dua perintah pertama harus `200` dan `{"ok":true}`. Perintah ketiga memastikan situs lain tetap berjalan.

## 5. Atur kata sandi admin (dijalankan Vano sendiri)

Minta Vano menjalankan perintah ini di terminal SSH miliknya:

```bash
cd /opt/cagarbudaya && docker compose exec -it app npm run set-password
```

Kata sandi minimal 10 karakter dan tidak tampil saat diketik. Nama pengguna bawaan `admin`.

## 6. Isi data awal 14 objek Tanjung Pura

```bash
cd /opt/cagarbudaya && docker compose exec app npm run seed
```

Hasil: 10 objek terbit dan 4 draf tanpa koordinat (Gedung Keamanan, Rumah Datuk Bendahara, Situs Istana Darul Aman, Gudang Amunisi). Perintah ini tidak melakukan apa pun bila basis data sudah berisi objek.

## 7. Uji akhir

1. Buka `https://cagarbudaya.zivdec.io`, pastikan peta dan 10 penanda tampil.
2. Buka `https://cagarbudaya.zivdec.io/admin`, masuk dengan akun admin.
3. Pada salah satu objek, tempel tautan pendek Google Maps (`maps.app.goo.gl/...`) di kolom lokasi dan tekan Ambil. Fitur ini memerlukan akses keluar dari VPS ke Google.

## Pembaruan versi

```bash
cd /opt/cagarbudaya && git pull && docker compose up -d --build
```

Data tersimpan di volume Docker `cagarbudaya_cagarbudaya-data` dan tidak hilang saat kontainer dibangun ulang.

Setelah pembaruan yang menambah halaman model 3D, periksa:

1. `https://cagarbudaya.zivdec.io/3d` menampilkan tampilan kawasan dan daftar 13 model.
2. `curl -sI -H 'Accept-Encoding: gzip' https://cagarbudaya.zivdec.io/model3d/env-base.bin` memuat `content-encoding: gzip`. Bila nginx memotong header ini, tambahkan `gzip_proxied any;` pada blok server cagarbudaya saja.
3. Laci detail Masjid Azizi di peta memuat tautan "Lihat model 3D".

## Cadangan data

```bash
cd /opt/cagarbudaya
docker compose exec app npm run backup
mkdir -p ~/cadangan-cagarbudaya
docker compose cp app:/data ~/cadangan-cagarbudaya/data-$(date +%Y%m%d)
```

Perintah pertama membuat salinan basis data yang konsisten di `/data/backup` (14 salinan terakhir disimpan). Perintah terakhir menyalin basis data, foto, dan PDF SK ke direktori rumah di VPS. Untuk cadangan otomatis harian, tambahkan perintah tersebut ke `crontab -e`.
