// Peta publik: penanda CB/ODCB, filter, popup ringkasan, laci detail, tautan Google Maps.
/* global L, CB */
(async function () {
  'use strict';
  var esc = CB.esc;
  var state = { all: [], byId: {}, markers: {}, st: { CB: true, ODCB: true }, kec: '', kat: '', q: '', sel: null };

  // ---------- Peta ----------
  var map = L.map('map', { zoomControl: false, minZoom: 8, maxZoom: 19, preferCanvas: false });
  L.control.zoom({ position: 'topright', zoomInTitle: 'Perbesar', zoomOutTitle: 'Perkecil' }).addTo(map);
  L.control.scale({ imperial: false, position: 'bottomleft' }).addTo(map);
  map.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
  map.setView([3.75, 98.3], 9);
  var base = CB.baseLayers(map);
  document.addEventListener('tema', function () { base.refresh(); styleKec(); });
  CB.themeButton(document.getElementById('theme'));

  var Ctl = L.Control.extend({
    options: { position: 'topright' },
    onAdd: function () {
      var d = L.DomUtil.create('div', 'ctl');
      d.innerHTML = '<button id="bLayer" aria-label="Ganti peta dasar" title="Peta dasar"><svg class="icon"><use href="#i-layers"/></svg></button>' +
        '<button id="bLoc" aria-label="Lokasi saya" title="Lokasi saya"><svg class="icon"><use href="#i-loc"/></svg></button>' +
        '<button id="bHome" aria-label="Seluruh Kabupaten Langkat" title="Seluruh kabupaten"><svg class="icon"><use href="#i-home"/></svg></button>';
      L.DomEvent.disableClickPropagation(d);
      return d;
    },
  });
  new Ctl().addTo(map);
  var MODES = ['tema', 'sat', 'osm'], MODE_LABEL = { tema: 'Peta (ikut tema)', sat: 'Citra satelit', osm: 'OpenStreetMap' };
  document.getElementById('bLayer').onclick = function () { var i = (MODES.indexOf(base.get()) + 1) % MODES.length; base.set(MODES[i]); CB.toast('Peta dasar: ' + MODE_LABEL[MODES[i]]); };
  var me = null;
  document.getElementById('bLoc').onclick = function () {
    if (!navigator.geolocation) return CB.toast('Peramban tidak mendukung lokasi');
    navigator.geolocation.getCurrentPosition(function (p) {
      var ll = [p.coords.latitude, p.coords.longitude];
      if (me) map.removeLayer(me);
      me = L.circleMarker(ll, { radius: 8, color: '#fff', weight: 3, fillColor: '#2a7de1', fillOpacity: 1 }).addTo(map).bindTooltip('Lokasi Anda');
      map.setView(ll, 15);
    }, function () { CB.toast('Lokasi tidak dapat dibaca'); }, { enableHighAccuracy: true, timeout: 10000 });
  };

  // ---------- Batas wilayah ----------
  var kecLayer, kabLayer, kabBounds;
  function styleKec() {
    var dark = document.documentElement.dataset.theme === 'dark';
    if (kecLayer) kecLayer.setStyle({ color: dark ? '#c9c1b6' : '#6b645b', weight: 1.2, opacity: .7, fill: false, dashArray: '4 4' });
    if (kabLayer) kabLayer.setStyle({ color: dark ? '#f0e9df' : '#141210', weight: 2.5, opacity: .85, fill: false });
  }
  var [kec, kab] = await Promise.all([fetch('/data/kecamatan.geojson').then(function (r) { return r.json(); }), fetch('/data/kabupaten.geojson').then(function (r) { return r.json(); })]);
  kecLayer = L.geoJSON(kec, { interactive: false }).addTo(map);
  kabLayer = L.geoJSON(kab, { interactive: false }).addTo(map);
  kabBounds = kabLayer.getBounds();
  styleKec();
  var labels = L.layerGroup(kec.features.map(function (f) {
    var c = L.geoJSON(f).getBounds().getCenter();
    return L.tooltip({ permanent: true, direction: 'center', className: 'kec-label', interactive: false }).setLatLng(c).setContent(esc(f.properties.name));
  }));
  function toggleLabels() { var z = map.getZoom(); if (z >= 10 && z <= 13) labels.addTo(map); else map.removeLayer(labels); }
  map.on('zoomend', toggleLabels);
  document.getElementById('bHome').onclick = function () { map.fitBounds(kabBounds, { padding: [10, 10] }); };

  // ---------- Data ----------
  var meta = await CB.api('/api/meta');
  var fkec = document.getElementById('fkec'), fkat = document.getElementById('fkat');
  fkec.insertAdjacentHTML('beforeend', meta.kecamatan.map(function (k) { return '<option>' + esc(k.nama) + '</option>'; }).join(''));
  fkat.insertAdjacentHTML('beforeend', meta.kategori.map(function (k) { return '<option value="' + k + '">' + CB.KAT[k] + '</option>'; }).join(''));
  state.all = (await CB.api('/api/objek')).filter(function (o) { return o.lat != null && o.terbit; });
  state.all.forEach(function (o) { state.byId[o.slug] = o; });

  // removeOutsideVisibleBounds: false. Pada ponsel, Leaflet.markercluster melepas penanda yang keluar dari batas layar
  // setiap kali peta bergeser. Geser otomatis untuk memuat popup dapat mendorong penanda keluar layar sehingga popup
  // langsung tertutup kembali. Jumlah objek kecil, jadi semua penanda tetap dipasang.
  var cluster = L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 45, spiderfyOnMaxZoom: true, disableClusteringAtZoom: 17, removeOutsideVisibleBounds: false });
  map.addLayer(cluster);
  state.all.forEach(function (o) {
    var icon = L.divIcon({ className: '', html: '<div class="pin ' + o.status + (o.akurasi === 'perkiraan' ? ' perkiraan' : '') + '"></div>', iconSize: [22, 22], iconAnchor: [11, 11], popupAnchor: [0, -10] });
    var m = L.marker([o.lat, o.lon], { icon: icon, title: o.nama, alt: o.nama, keyboard: true });
    m.bindPopup(function () { return popupHtml(o); }, { maxWidth: 300, minWidth: 220, autoPanPaddingTopLeft: [12, 12], autoPanPaddingBottomRight: [60, 84] });
    m.on('popupopen', function () { state.sel = o.slug; markList(); });
    state.markers[o.slug] = m;
  });

  // Setelah popup ditutup, peta kembali ke posisi sebelum digeser otomatis untuk memuat popup.
  var panBack = null, nPopup = 0;
  map.on('autopanstart', function () { if (!panBack) panBack = map.getCenter(); });
  map.on('dragstart zoomstart', function () { panBack = null; });
  map.on('popupopen', function () { nPopup++; });
  map.on('popupclose', function () {
    nPopup = Math.max(0, nPopup - 1);
    setTimeout(function () {
      if (!panBack || nPopup > 0) return;
      var c = panBack; panBack = null; map.panTo(c, { animate: true });
    }, 30);
  });

  function popupHtml(o) {
    var ph = o.thumb ? '<div class="ph" style="background-image:url(\'' + encodeURI(o.thumb) + '\')" role="img" aria-label="Foto ' + esc(o.nama) + '"></div>' : '<div class="ph">Belum ada foto</div>';
    var sk = o.sk_nomor ? esc(o.sk_nomor) + (o.sk_tanggal ? ', ' + esc(CB.tgl(o.sk_tanggal)) : '') + (o.sk_url ? ' · <a href="' + encodeURI(o.sk_url) + '" target="_blank" rel="noopener">PDF</a>' : '') : '<span class="muted">Belum ada</span>';
    return '<div class="pop">' + ph + '<div class="in">' +
      '<div><span class="badge ' + o.status + '">' + o.status + '</span> <span class="badge muted">' + esc(CB.KAT[o.kategori] || 'Kategori belum diisi') + '</span> <span class="muted" style="font-size:12px">' + esc(o.kode) + '</span></div>' +
      '<h3>' + esc(o.nama) + '</h3>' +
      (o.ringkasan ? '<p>' + esc(o.ringkasan) + '</p>' : '') +
      '<dl class="kv"><dt>Lokasi</dt><dd>' + esc([o.desa, 'Kec. ' + o.kecamatan].filter(Boolean).join(', ')) + '</dd>' +
      '<dt>Koordinat</dt><dd>' + CB.coord(o) + ' <button class="copy" data-copy="' + CB.coord(o) + '">salin</button>' + (o.akurasi === 'perkiraan' ? '<br><span class="muted">posisi perkiraan</span>' : '') + '</dd>' +
      '<dt>Ketetapan</dt><dd>' + sk + '</dd></dl>' +
      '<div class="acts"><button class="pri" data-detail="' + esc(o.slug) + '">Detail</button><a href="' + CB.gmaps(o) + '" target="_blank" rel="noopener">Google Maps</a><a href="' + CB.gdir(o) + '" target="_blank" rel="noopener">Rute</a></div>' +
      '</div></div>';
  }
  document.addEventListener('click', function (e) {
    var c = e.target.closest('[data-copy]'); if (c) { CB.copyText(c.dataset.copy); return; }
    var d = e.target.closest('[data-detail]'); if (d) { location.hash = d.dataset.detail; }
  });

  // ---------- Filter dan daftar ----------
  function norm(s) { return String(s || '').toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, ''); }
  function visible() {
    var q = norm(state.q);
    return state.all.filter(function (o) {
      return state.st[o.status] && (!state.kec || o.kecamatan === state.kec) && (!state.kat || o.kategori === state.kat) &&
        (!q || norm([o.nama, o.nama_lain, o.desa, o.kecamatan, o.kode].join(' ')).indexOf(q) >= 0);
    });
  }
  var listEl = document.getElementById('list');
  function render(fit) {
    var v = visible();
    cluster.clearLayers();
    cluster.addLayers(v.map(function (o) { return state.markers[o.slug]; }));
    var nCB = v.filter(function (o) { return o.status === 'CB'; }).length;
    document.getElementById('count').textContent = nCB + ' cagar budaya · ' + (v.length - nCB) + ' ODCB' + (v.length !== state.all.length ? ' (tersaring)' : '');
    document.getElementById('nList').textContent = v.length;
    document.getElementById('fdot').hidden = !(state.q || state.kec || state.kat || !state.st.CB || !state.st.ODCB);
    listEl.innerHTML = v.length ? v.map(function (o) {
      return '<button class="card" role="listitem" data-slug="' + esc(o.slug) + '" aria-current="' + (state.sel === o.slug) + '">' +
        '<span class="ph" ' + (o.thumb ? 'style="background-image:url(\'' + encodeURI(o.thumb) + '\')"' : '') + '>' + (o.thumb ? '' : '–') + '</span>' +
        '<span><b>' + esc(o.nama) + '</b><span><span class="badge ' + o.status + '" style="font-size:11px">' + o.status + '</span> ' + esc(o.desa ? o.desa + ', ' : '') + 'Kec. ' + esc(o.kecamatan) + '</span></span></button>';
    }).join('') : '<p class="muted" style="padding:12px">Tidak ada objek yang cocok dengan filter.</p>';
    if (fit && v.length) map.fitBounds(L.latLngBounds(v.map(function (o) { return [o.lat, o.lon]; })).pad(0.15), { maxZoom: 16 });
  }
  function markList() { listEl.querySelectorAll('.card').forEach(function (c) { c.setAttribute('aria-current', String(c.dataset.slug === state.sel)); }); }
  listEl.addEventListener('click', function (e) {
    var c = e.target.closest('.card'); if (!c) return;
    if (narrow.matches) sheet(false);
    focusObj(c.dataset.slug);
  });
  function focusObj(slug) {
    var m = state.markers[slug]; if (!m) return;
    state.sel = slug; markList();
    cluster.zoomToShowLayer(m, function () { m.openPopup(); });
  }
  document.querySelectorAll('.chip[data-st]').forEach(function (b) {
    b.onclick = function () { state.st[b.dataset.st] = !state.st[b.dataset.st]; b.setAttribute('aria-pressed', String(state.st[b.dataset.st])); render(); };
  });
  fkec.onchange = function () { state.kec = fkec.value; render(true); };
  fkat.onchange = function () { state.kat = fkat.value; render(); };
  var qs = [document.getElementById('q'), document.getElementById('q2')], qt;
  qs.forEach(function (inp) {
    inp.addEventListener('input', function () { state.q = inp.value; qs.forEach(function (o) { if (o !== inp) o.value = inp.value; }); clearTimeout(qt); qt = setTimeout(render, 150); });
  });
  // ---------- Lembar daftar dan filter (layar sempit) ----------
  var narrow = matchMedia('(max-width:900px)');
  var side = document.getElementById('side'), scrim = document.getElementById('scrim'), sheetFrom = null;
  function sheet(open, focusEl) {
    side.classList.toggle('open', open);
    scrim.hidden = !open;
    ['bList', 'bFilter'].forEach(function (id) { document.getElementById(id).setAttribute('aria-expanded', String(open)); });
    if (open) { sheetFrom = document.activeElement; (focusEl || document.getElementById('sideclose')).focus({ preventScroll: true }); }
    else if (sheetFrom && sheetFrom.focus) { sheetFrom.focus({ preventScroll: true }); sheetFrom = null; }
  }
  document.getElementById('bList').onclick = function () { sheet(true); };
  document.getElementById('bFilter').onclick = function () { sheet(true, document.getElementById('q2')); };
  document.getElementById('sideclose').onclick = function () { sheet(false); };
  scrim.onclick = function () { sheet(false); };
  narrow.addEventListener('change', function () { if (!narrow.matches) sheet(false); setTimeout(function () { map.invalidateSize(); }, 50); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && side.classList.contains('open') && !drawer.classList.contains('open')) sheet(false); });

  // ---------- Laci detail (alamat #slug) ----------
  var drawer = document.getElementById('drawer'), dbody = document.getElementById('dbody');
  var model3d = null;
  function modelSlugs() {
    if (!model3d) model3d = fetch('/model3d/aset.json').then(function (r) { return r.ok ? r.json() : { aset: [] }; })
      .then(function (j) { return j.aset.filter(function (a) { return a.peta; }).map(function (a) { return a.slug; }); })
      .catch(function () { return []; });
    return model3d;
  }
  async function openDetail(slug) {
    var o;
    try { o = await CB.api('/api/objek/' + encodeURIComponent(slug)); } catch (e) { CB.toast('Objek tidak ditemukan'); return closeDetail(); }
    var m3 = (await modelSlugs()).indexOf(o.slug) >= 0;
    document.getElementById('dtitle').textContent = o.nama;
    var foto = o.foto || [];
    var gal = foto.length ? '<div class="gal" id="gal" tabindex="0" aria-label="Galeri foto">' + foto.map(function (f) {
      return '<figure><img src="' + encodeURI(f.url) + '" alt="' + esc(f.keterangan || o.nama) + '" width="' + f.lebar + '" height="' + f.tinggi + '" loading="lazy">' + (f.keterangan || f.sumber ? '<figcaption>' + esc(f.keterangan) + (f.sumber ? ' · Foto: ' + esc(f.sumber) : '') + '</figcaption>' : '') + '</figure>';
    }).join('') + '</div>' + (foto.length > 1 ? '<div class="galnav"><button id="gprev">Sebelumnya</button><span class="muted" style="align-self:center">' + foto.length + ' foto</span><button id="gnext">Berikutnya</button></div>' : '') : '<div class="nophoto">Belum ada foto</div>';
    var row = function (k, v) { return v ? '<dt>' + k + '</dt><dd>' + v + '</dd>' : ''; };
    var para = function (t) { return esc(t).split(/\n{2,}/).map(function (p) { return '<p>' + p.replace(/\n/g, '<br>') + '</p>'; }).join(''); };
    dbody.innerHTML = gal + '<div class="det">' +
      '<div><span class="badge ' + o.status + '">' + esc(CB.STATUS[o.status]) + '</span> <span class="muted">' + esc(o.kode) + '</span></div>' +
      (o.ringkasan ? '<p style="font-size:17px">' + esc(o.ringkasan) + '</p>' : '') +
      '<div class="acts"><a class="pri" href="' + CB.gmaps(o) + '" target="_blank" rel="noopener">Buka di Google Maps</a><a href="' + CB.gdir(o) + '" target="_blank" rel="noopener">Rute ke lokasi</a>' + (m3 ? '<a href="/3d#' + encodeURIComponent(o.slug) + '">Lihat model 3D</a>' : '') + '<button id="share">Salin tautan</button></div>' +
      '<dl>' + row('Nama lain', esc(o.nama_lain)) + row('Kategori', esc(CB.KAT[o.kategori] || '')) + row('Peringkat', esc(o.peringkat ? o.peringkat.charAt(0).toUpperCase() + o.peringkat.slice(1) : '')) +
      row('Alamat', esc([o.alamat, o.desa, 'Kec. ' + o.kecamatan, 'Kabupaten Langkat'].filter(Boolean).join(', '))) +
      row('Koordinat', CB.coord(o) + ' <button class="copy" data-copy="' + CB.coord(o) + '">salin</button>' + (o.akurasi === 'perkiraan' ? ' <span class="muted">(perkiraan)</span>' : '')) +
      row('Surat ketetapan', o.sk_nomor ? esc(o.sk_nomor) + (o.sk_tanggal ? '<br>' + esc(CB.tgl(o.sk_tanggal)) : '') + (o.sk_url ? '<br><a href="' + encodeURI(o.sk_url) + '" target="_blank" rel="noopener">Lihat dokumen SK (PDF)</a>' : '') : '') +
      row('No. registrasi', esc(o.no_registrasi)) + row('Periode', esc(o.periode)) + row('Bahan', esc(o.bahan)) + row('Kondisi', esc(o.kondisi)) +
      row('Pemilik', esc(o.pemilik)) + row('Pengelola', esc(o.pengelola)) +
      row('Nilai penting', (o.nilai_penting || []).map(function (n) { return '<span class="badge muted">' + esc(n) + '</span>'; }).join(' ')) + '</dl>' +
      (o.deskripsi ? '<div><h3>Deskripsi</h3>' + para(o.deskripsi) + '</div>' : '') +
      (o.sumber ? '<div><h3>Sumber</h3>' + para(o.sumber) + '</div>' : '') +
      '<p class="muted" style="font-size:13px">Diperbarui ' + esc(CB.tgl(String(o.diubah).slice(0, 10))) + '</p></div>';
    var g = document.getElementById('gal');
    if (g && foto.length > 1) {
      var go = function (d) { g.scrollBy({ left: d * g.clientWidth, behavior: 'smooth' }); };
      document.getElementById('gprev').onclick = function () { go(-1); };
      document.getElementById('gnext').onclick = function () { go(1); };
      g.addEventListener('keydown', function (e) { if (e.key === 'ArrowLeft') go(-1); if (e.key === 'ArrowRight') go(1); });
    }
    document.getElementById('share').onclick = function () { CB.copyText(location.origin + '/#' + o.slug); };
    if (!drawer.classList.contains('open')) drawerFrom = document.activeElement;
    drawer.classList.add('open'); drawer.setAttribute('aria-hidden', 'false');
    document.getElementById('dclose').focus({ preventScroll: true });
    if (state.markers[o.slug] && state.sel !== o.slug) focusObj(o.slug);
  }
  var drawerFrom = null;
  function closeDetail() {
    var was = drawer.classList.contains('open');
    drawer.classList.remove('open'); drawer.setAttribute('aria-hidden', 'true');
    if (!was) return;
    // kembalikan fokus tanpa menggulir halaman
    var t = drawerFrom && document.contains(drawerFrom) ? drawerFrom : document.getElementById('map');
    if (t === document.getElementById('map')) t.setAttribute('tabindex', '-1');
    t.focus({ preventScroll: true }); drawerFrom = null;
  }
  document.getElementById('dclose').onclick = function () { history.replaceState(null, '', location.pathname); closeDetail(); };
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && drawer.classList.contains('open')) document.getElementById('dclose').click(); });
  function route() { var h = decodeURIComponent(location.hash.slice(1)); if (h) openDetail(h); else closeDetail(); }
  window.addEventListener('hashchange', route);

  render();
  if (location.hash.length > 1) route();
  else map.fitBounds(kabBounds, { padding: [10, 10] });
  toggleLabels();
})().catch(function (e) { console.error(e); var c = document.getElementById('count'); if (c) c.textContent = 'Gagal memuat data. Muat ulang halaman.'; });
