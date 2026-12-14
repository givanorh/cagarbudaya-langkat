import json
MAN = json.load(open('/home/claude/web3d/out/manifest_raw.json'))
A = [
 dict(slug='situs-istana-darussalam', nama='Istana Darussalam', jenis='ODCB', masa='Masa Sultan Abdul Aziz (1893–1927)', peta=True,
      ringkasan='Istana baru Kesultanan Langkat yang lebih modern dibanding Istana Darul Aman, memadukan arsitektur Melayu dan kolonial. Kompleks kayu bercat hijau dengan jendela kuning, atap sirap berundak, menara tinjau, dan dermaga di tepi air. Istana dibakar dalam Revolusi Sosial 9 Maret 1946; tapaknya kini menjadi MAN 2 Langkat.',
      rekonstruksi='Bentuk, warna, dan ukiran tebar layar mengacu pada video riset The Revival of Istana Langkat (Politeknik Port Dickson) dan foto lama. Ukuran diperkirakan dari proporsi foto. Istana menghadap timur ke gapura dan Jalan Tengku Amir Hamzah, dengan tangga dan dermaga di sisi belakang.'),
 dict(slug='situs-istana-darul-aman', nama='Istana Darul Aman', jenis='ODCB', masa='Sebelum 1900', peta=True,
      ringkasan='Istana pertama yang menjadi kediaman resmi sultan dan tempat upacara kenegaraan sebelum kegiatan sultan dipindahkan ke Istana Darussalam. Bangunan dua lantai berdinding kuning dengan lis hijau, dua menara berkubah hitam, dan rotunda di tengah. Hancur dalam Revolusi Sosial 1946; sisa tembok belakang ada di lingkungan SDN 04 Tanjung Pura.',
      rekonstruksi='Bentuk mengacu pada video riset Politeknik Port Dickson dan foto lama. Ukuran dan susunan ruang dalam diperkirakan.'),
 dict(slug='masjid-azizi', nama='Masjid Azizi', jenis='CB', masa='1899–1902, menara 1926', peta=True,
      ringkasan='Masjid kerajaan Kesultanan Langkat yang diresmikan 13 Juni 1902, dibangun atas perintah Sultan Haji Musa dan diselesaikan Sultan Abdul Aziz dengan dana tambang minyak Pangkalan Brandan. Komplek masjid terdiri atas ruang salat 25 x 25 m dengan kubah utama hitam, empat menara sudut, serambi barat beratap hitam melengkung, menara di sudut timur laut halaman, Balai Pustaka Tengku Amir Hamzah di sisi timur, dan lapangan hijau di depan masjid yang biasa dipakai pelajar duduk membaca.',
      rekonstruksi='Tata letak halaman, menara di sudut timur laut, serambi barat, dan Balai Pustaka mengikuti citra satelit Esri dan foto udara. Sumber tertulis mencatat tinggi menara 60 m, tetapi foto menunjukkan kubah utama hanya sedikit lebih rendah dari menara; model memakai menara sekitar 44 m dan puncak kubah sekitar 38 m mengikuti proporsi foto. Balai Pustaka dibangun setelah masa Sultan Abdul Aziz dan ditampilkan sebagai bagian komplek masa kini. Ornamen interior tidak dimodelkan.'),
 dict(slug='komplek-makam-kesultanan-langkat', nama='Komplek Makam Kesultanan Langkat', jenis='CB', masa='Awal abad ke-20', peta=True,
      ringkasan='Makam para Sultan Langkat dan keluarganya di sisi barat Masjid Azizi, termasuk Sultan Musa, Sultan Abdul Aziz, Sultan Mahmud, dan Pahlawan Nasional Tengku Amir Hamzah. Nisan memakai marmer putih tulang dari Italia.',
      rekonstruksi='Jumlah dan susunan makam disederhanakan. Bentuk nisan mengikuti tipe nisan Aceh yang terlihat pada foto; cungkup diperkirakan.'),
 dict(slug='sekolah-jam-iyah-mahmudiyah', nama="Sekolah Jam'iyah Mahmudiyah", jenis='CB', masa='1912–1921', peta=True,
      ringkasan="Perguruan Islam yang berakar dari Madrasah Maslurah (1912), Aziziyah (1914), dan Mahmudiyah (1921). Pada 1930 muridnya sekitar 2.000 orang, termasuk dari Semenanjung Malaya. Alumninya antara lain Tengku Amir Hamzah dan Adam Malik.",
      rekonstruksi='Bangunan kayu-plester dua lantai dengan beranda kisi silang mengikuti foto. Panjang bangunan dan jumlah ruang kelas diperkirakan.'),
 dict(slug='kolam-pemandian-kesultanan', nama='Kolam Pemandian Kesultanan', jenis='CB', masa='Masa Sultan Musa', peta=True,
      ringkasan='Kolam sekitar 50 x 50 m dengan dinding berundak yang juga berfungsi sebagai tempat duduk, serta gubuk berpagar di tengah kolam. Air dialirkan dari aliran Sungai Wampu melalui saluran buatan dan pipa tembaga. Kini kolam dipenuhi tanaman liar.',
      rekonstruksi='Ukuran kolam mengikuti data cagar budaya. Jumlah undakan, titian ke pulau, dan letak saluran masuk di sisi timur diperkirakan. Saluran yang menghubungkan kolam ke Sungai Mati pada tampilan kawasan adalah perkiraan.'),
 dict(slug='museum-daerah-kabupaten-langkat', nama='Gedung Kerapatan (Museum Daerah Kabupaten Langkat)', jenis='CB', masa='1905', peta=True,
      ringkasan='Balai kerapatan untuk musyawarah dan pengadilan yang didirikan Sultan Abdul Aziz pada 1905. Gedung rusak akibat pengeboman Jepang pada 1943, lalu dipakai sebagai puskesmas, kantor camat, dan sanggar seni sebelum menjadi museum daerah. Bentuk sekarang: blok tengah putih dua lantai berveranda keliling dengan atap sandar hijau, tambur bundar berjendela, kubah biru tua, sayap kiri-kanan beratap perisai, dan paviliun terbuka beratap pelana Melayu di pintu utama.',
      rekonstruksi='Bentuk mengikuti foto bangunan sekarang (2020-an). Paviliun beratap Melayu di pintu utama ditambahkan saat renovasi; foto lama menunjukkan serambi bertiang dua lantai tanpa atap Melayu. Ukuran diperkirakan dari proporsi foto.'),
 dict(slug='taman-puisi-amir-hamzah', nama='Taman Puisi Tengku Amir Hamzah', jenis='Bukan cagar budaya', masa='2022', peta=False,
      ringkasan='Taman peringatan Tengku Amir Hamzah dengan balai Melayu, monumen buku terbuka, dan panel puisi dari granit. Taman ini dibangun pada 2022, sehingga pada tampilan kawasan 1920-an ia hanya berfungsi sebagai penanda lokasi.',
      rekonstruksi='Tata letak, jumlah panel puisi, dan ukuran balai diperkirakan dari foto. Teks puisi tidak ditampilkan.'),
 dict(slug='komplek-pertokoan', nama='Komplek Pertokoan (pekan)', jenis='Ilustrasi', masa='Sekitar 1920-an', peta=False,
      ringkasan='Deretan toko kayu satu dan dua lantai beratap seng dengan selasar di muka, gambaran pekan Tanjung Pura di tepi jalan utama.',
      rekonstruksi='Lokasi pasti belum tercatat di peta situs ini. Deretan ditempatkan di tepi Jalan Tengku Amir Hamzah antara museum dan istana sebagai perkiraan; bentuk toko mengikuti tipe toko kayu pekan di Sumatra Timur.'),
 dict(slug='komplek-pertokoan-lama', nama='Komplek Pertokoan Lama (Pecinan)', jenis='ODCB', masa='Masa kolonial', peta=True,
      ringkasan='Deretan rumah toko dua lantai kawasan Pecinan Tanjung Pura yang membentang sekitar 550 m di kiri-kanan Jalan Raya Lintas Sumatera, dengan selasar lima kaki, jendela berdaun krepyak, dan dinding api di batas unit. Di tepi Sungai Batang Serangan berdiri Tepekong Tua dan dermaga tempat tongkang membongkar muatan.',
      rekonstruksi='Model individual menampilkan satu ruas jalan dengan dua deret berhadapan, Tepekong Tua, dan dermaga. Pada tampilan kawasan, deretan ruko disusun di kedua sisi jalan mengikuti jalan pada OpenStreetMap dan atap ruko pada citra satelit. Jumlah unit, warna, dan bentuk kelenteng diperkirakan.'),
 dict(slug='rumah-datuk-bendahara', nama='Rumah Datuk Bendahara', jenis='ODCB', masa='Masa Sultan Abdul Aziz', peta=True,
      ringkasan='Kediaman Datuk Bendahara Kesultanan Langkat: rumah panggung Melayu dengan rumah ibu, serambi depan berkisi, selang, dan dapur di belakang. Warga menyebut rumah ini sebagai salah satu titik jalur terowongan kawasan kesultanan.',
      rekonstruksi='Lokasi pasti belum dipetakan. Bentuk mengikuti tipe rumah bangsawan Melayu Langkat dengan tebar layar; ukuran diperkirakan.'),
 dict(slug='pesanggrahan-kesultanan-siak', nama='Pesanggrahan Kesultanan Siak', jenis='CB', masa='Awal abad ke-20', peta=True,
      ringkasan='Rumah singgah bagi Sultan dan pembesar Kesultanan Siak Sri Inderapura ketika berkunjung ke Langkat, simbol hubungan kekerabatan kedua istana. Lantai bawah bata berjendela lengkung, lantai atas kayu dengan tangga putih di muka.',
      rekonstruksi='Bentuk mengikuti foto bangunan sekarang. Atap seng bertritisan lebar dan susunan jendela diperkirakan.'),
 dict(slug='kapal-dagang', nama='Kapal dagang di Terusan Istana', jenis='Ilustrasi', masa='Sekitar 1920-an', peta=False,
      ringkasan='Perahu dagang Melayu dua tiang beratap kajang, tongkang Tionghoa berlayar bilah, kapal api sungai, dan sampan. Pada tampilan kawasan, kapal-kapal ini berlabuh di terusan di belakang Istana Darussalam, di alur Sungai Mati dekat Lapas, dan di Sungai Batang Serangan.',
      rekonstruksi='Jenis dan ukuran kapal mengikuti tipe kapal sungai Sumatra Timur awal abad ke-20, bukan kapal tertentu.'),
]
for a in A:
    m = MAN[a['slug']]
    w, d, h = (m['max'][0] - m['min'][0]), (m['max'][1] - m['min'][1]), m['max'][2]
    a['file'] = a['slug'] + '.gltf'
    a['ukuran'] = 'Bidang model sekitar %d x %d m, tinggi %d m' % (round(w), round(d), round(h))
KAW = dict(slug='kawasan', nama='Langkat Era Sultan Abdul Aziz 1893–1927', jenis='Ilustrasi', masa='Tanjung Pura, 1893–1927', peta=False,
           ringkasan='Suasana kawasan inti Kesultanan Langkat pada masa Sultan Abdul Aziz: istana, masjid dan makam, sekolah, pemandian, Pecinan, pekan, kampung Melayu, dan kebun karet. Perahu dagang menyusuri terusan dan sungai lalu membongkar muatan di dermaga, warga berjalan di jalan tanah merah, pedagang menawarkan dagangan di kaki lima Pecinan, santri membaca kitab di lapangan Masjid Azizi, petani menuntun kerbau, pedati kerbau melintas di jalan raya, dan Sultan berjalan di alun-alun istana dengan pembawa payung kuning serta pengawal.',
           rekonstruksi='Letak bangunan mengikuti koordinat di peta situs ini. Jalan dan sebaran rumah mengikuti OpenStreetMap yang dijarangkan agar sesuai kepadatan masa itu. Alur Sungai Mati dijejak dari citra satelit Esri, Sungai Batang Serangan dari OpenStreetMap. Terusan di belakang Istana Darussalam, sambungannya ke Sungai Batang Serangan dan Sungai Mati, serta saluran ke kolam pemandian adalah perkiraan. Kapal, warga, dan pedati adalah ilustrasi suasana, bukan rekaman peristiwa tertentu. Model Sultan memakai potret 3D yang sudah ada di galeri. Tokoh lain yang tampil rinci saat kamera mendekat (warga, pedagang Melayu dan Tionghoa, santri, petani, kuli, bentara pembawa payung, dan pengawal) memakai tubuh, kulit, mata, dan rambut MakeHuman berlisensi CC0, dengan pakaian, benda bawaan, kerbau, pedati, dan gerak yang dibuat prosedural. Semua wajah adalah rekaan.')
_old = json.load(open('/home/claude/cagarbudaya-langkat/public/model3d/aset.json', encoding='utf-8'))
for o in _old['aset']:
    if o.get('potret') and not any(x['slug'] == o['slug'] for x in A):
        A.append(o)
json.dump(dict(kawasan=KAW, aset=A), open('/home/claude/cagarbudaya-langkat/public/model3d/aset.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', len(A))
