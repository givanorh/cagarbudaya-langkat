// Panel admin: login, daftar objek, formulir tambah/ubah, lokasi dari peta atau tautan Google Maps, foto, PDF SK, impor KML.
/* global L, CB */
(async function () {
  'use strict';
  var esc = CB.esc, $ = function (id) { return document.getElementById(id); };
  var S = { items: [], filter: 'semua', q: '', cur: null, dirty: false, meta: null };
  var form = $('form');
  var TEXT = ['nama', 'nama_lain', 'status', 'kategori', 'peringkat', 'sk_nomor', 'sk_tanggal', 'no_registrasi', 'lat', 'lon', 'akurasi', 'kecamatan', 'desa', 'alamat',
    'periode', 'bahan', 'kondisi', 'pemilik', 'pengelola', 'ringkasan', 'deskripsi', 'sumber', 'catatan_internal'];

  function confirmDlg(title, msg, okLabel) {
    return new Promise(function (res) {
      var d = $('dlg'); $('dlgt').textContent = title; $('dlgm').textContent = msg; $('dlgok').textContent = okLabel || 'Ya';
      d.returnValue = ''; d.showModal();
      d.addEventListener('close', function h() { d.removeEventListener('close', h); res(d.returnValue === 'ok'); });
    });
  }

  // ---------- Login ----------
  async function boot() {
    var me = await CB.api('/api/me');
    $('login').hidden = me.admin; $('adm').hidden = !me.admin;
    if (me.admin) await start(); else form.elements && document.querySelector('#flogin [name=password]').focus();
  }
  $('flogin').addEventListener('submit', async function (e) {
    e.preventDefault();
    var f = e.target; $('lerr').textContent = '';
    try { await CB.api('/api/login', { method: 'POST', body: { username: f.username.value, password: f.password.value } }); f.password.value = ''; boot(); }
    catch (err) { $('lerr').textContent = err.message; }
  });
  $('logout').onclick = async function () { if (S.dirty && !(await confirmDlg('Keluar?', 'Perubahan yang belum disimpan akan hilang.', 'Keluar'))) return; await CB.api('/api/logout', { method: 'POST' }); S.dirty = false; location.reload(); };

  // ---------- Mulai ----------
  var mmap, marker, others;
  async function start() {
    CB.themeButton($('theme'));
    S.meta = await CB.api('/api/meta');
    $('selkec').insertAdjacentHTML('beforeend', S.meta.kecamatan.map(function (k) { return '<option>' + esc(k.nama) + '</option>'; }).join(''));
    await loadList();
    initMap();
    var h = decodeURIComponent(location.hash.slice(1));
    if (h) openItem(h);
  }

  async function loadList() {
    S.items = await CB.api('/api/objek');
    var nT = S.items.filter(function (o) { return o.terbit; }).length;
    $('stat').textContent = S.items.length + ' objek · ' + nT + ' terbit · ' + (S.items.length - nT) + ' draf';
    renderList();
    if (others) drawOthers();
  }
  function renderList() {
    var q = S.q.toLowerCase();
    var v = S.items.filter(function (o) {
      return (S.filter === 'semua' || (S.filter === 'terbit') === o.terbit) && (!q || [o.nama, o.kode, o.kecamatan, o.desa].join(' ').toLowerCase().indexOf(q) >= 0);
    });
    $('alist').innerHTML = v.map(function (o) {
      return '<button class="it" role="listitem" data-id="' + o.id + '" aria-current="' + (S.cur && S.cur.id === o.id) + '"><b>' + esc(o.nama) + '</b>' +
        (o.terbit ? '<span class="badge ' + o.status + '">' + o.status + '</span>' : '<span class="tag-draf">DRAF</span>') +
        '<small>' + esc(o.kode) + ' · ' + esc(o.kecamatan || 'kecamatan belum diisi') + (o.lat == null ? ' · belum ada koordinat' : '') + '</small></button>';
    }).join('') || '<p class="muted" style="padding:12px">Tidak ada objek.</p>';
  }
  $('alist').addEventListener('click', function (e) { var b = e.target.closest('.it'); if (b) openItem(b.dataset.id); });
  $('aq').addEventListener('input', function (e) { S.q = e.target.value; renderList(); });
  document.querySelectorAll('.chip[data-f]').forEach(function (b) {
    b.onclick = function () { S.filter = b.dataset.f; document.querySelectorAll('.chip[data-f]').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); renderList(); };
  });

  // ---------- Peta kecil ----------
  function initMap() {
    mmap = L.map('mmap', { minZoom: 8, maxZoom: 19 }).setView([3.75, 98.3], 9);
    var base = CB.baseLayers(mmap);
    document.addEventListener('tema', function () { base.refresh(); });
    var Sw = L.Control.extend({ options: { position: 'topright' }, onAdd: function () {
      var b = L.DomUtil.create('button'); b.type = 'button'; b.textContent = 'Satelit'; b.style.boxShadow = '0 1px 4px rgba(0,0,0,.3)';
      b.onclick = function () { var s = base.get() === 'sat'; base.set(s ? 'tema' : 'sat'); b.textContent = s ? 'Satelit' : 'Peta'; };
      L.DomEvent.disableClickPropagation(b); return b;
    } });
    new Sw().addTo(mmap);
    fetch('/data/kecamatan.geojson').then(function (r) { return r.json(); }).then(function (g) {
      L.geoJSON(g, { interactive: false, style: { color: '#8a8278', weight: 1, fill: false, dashArray: '4 4' } }).addTo(mmap);
    });
    others = L.layerGroup().addTo(mmap);
    drawOthers();
    mmap.on('click', function (e) { setPoint(e.latlng.lat, e.latlng.lng, true); });
  }
  function drawOthers() {
    others.clearLayers();
    S.items.forEach(function (o) {
      if (o.lat == null || (S.cur && S.cur.id === o.id)) return;
      L.circleMarker([o.lat, o.lon], { radius: 5, color: '#fff', weight: 1.5, fillColor: '#8a8278', fillOpacity: .9 }).bindTooltip(esc(o.nama)).addTo(others);
    });
  }
  function setPoint(lat, lon, fetchKec) {
    lat = +(+lat).toFixed(6); lon = +(+lon).toFixed(6);
    form.lat.value = lat; form.lon.value = lon; markDirty();
    if (!marker) {
      marker = L.marker([lat, lon], { draggable: true, autoPan: true, title: 'Lokasi objek' }).addTo(mmap);
      marker.on('dragend', function () { var p = marker.getLatLng(); setPoint(p.lat, p.lng, true); });
    } else marker.setLatLng([lat, lon]);
    if (fetchKec) lookupKec(lat + ', ' + lon);
  }
  async function lookupKec(text) {
    try {
      var r = await CB.api('/api/lokasi', { method: 'POST', body: { teks: text } });
      if (r.kecamatan) form.kecamatan.value = r.kecamatan;
      else CB.toast('Titik berada di luar batas kecamatan Kabupaten Langkat');
      return r;
    } catch (e) { CB.toast(e.message); return null; }
  }
  $('gbtn').onclick = async function () {
    var t = $('gpaste').value.trim(); if (!t) return;
    var r = await lookupKec(t);
    if (r) { setPoint(r.lat, r.lon, false); mmap.setView([r.lat, r.lon], 17); CB.toast('Koordinat diambil dari ' + r.cara); $('gpaste').value = ''; }
  };
  $('gpaste').addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); $('gbtn').click(); } });
  ['lat', 'lon'].forEach(function (n) {
    form[n].addEventListener('change', function () {
      var a = parseFloat(form.lat.value.replace(',', '.')), b = parseFloat(form.lon.value.replace(',', '.'));
      if (isFinite(a) && isFinite(b)) { setPoint(a, b, true); mmap.setView([a, b], 16); }
    });
  });

  // ---------- Formulir ----------
  function markDirty() { S.dirty = true; }
  form.addEventListener('input', function (e) { var n = e.target.name; if (n && (TEXT.indexOf(n) >= 0 || n === 'nilai' || n === 'terbit')) markDirty(); });
  window.addEventListener('beforeunload', function (e) { if (S.dirty) { e.preventDefault(); e.returnValue = ''; } });
  form.ringkasan.addEventListener('input', function () { $('rcount').textContent = form.ringkasan.value.length + '/400'; });

  async function openItem(key) {
    if (S.dirty && !(await confirmDlg('Pindah objek?', 'Perubahan yang belum disimpan akan hilang.', 'Pindah'))) return;
    var o = await CB.api('/api/objek/' + encodeURIComponent(key)).catch(function () { CB.toast('Objek tidak ditemukan'); return null; });
    if (!o) return;
    fill(o);
  }
  function fill(o) {
    S.cur = o; S.dirty = false;
    $('empty').hidden = true; form.hidden = false;
    clearErrors();
    TEXT.forEach(function (k) { if (form[k]) form[k].value = o ? (o[k] == null ? '' : o[k]) : ''; });
    if (!o) { form.status.value = 'ODCB'; form.akurasi.value = 'tepat'; }
    form.terbit.checked = !!(o && o.terbit);
    form.querySelectorAll('[name=nilai]').forEach(function (c) { c.checked = !!(o && o.nilai_penting.indexOf(c.value) >= 0); });
    $('fname').textContent = o ? o.nama : 'Objek baru';
    $('fkode').textContent = o ? o.kode + ' · diubah ' + CB.tgl(String(o.diubah).slice(0, 10)) : 'Kode dibuat otomatis saat disimpan';
    $('rcount').textContent = form.ringkasan.value.length + '/400';
    $('del').hidden = !o;
    if (marker) { mmap.removeLayer(marker); marker = null; }
    if (o && o.lat != null) { setPoint(o.lat, o.lon, false); mmap.setView([o.lat, o.lon], 17); } else mmap.setView([3.75, 98.3], 9);
    S.dirty = false;
    drawOthers();
    setTimeout(function () { mmap.invalidateSize(); }, 50);
    renderFiles();
    renderList();
    history.replaceState(null, '', o ? '#' + o.id : location.pathname);
    $('edit').scrollTop = 0;
  }
  $('new').onclick = async function () { if (S.dirty && !(await confirmDlg('Buat objek baru?', 'Perubahan yang belum disimpan akan hilang.', 'Lanjut'))) return; S.dirty = false; fill(null); form.nama.focus(); };
  $('cancel').onclick = async function () { if (S.cur) { S.dirty = false; openItem(S.cur.id); } else { S.dirty = false; form.hidden = true; $('empty').hidden = false; } };

  function payload() {
    var p = {};
    TEXT.forEach(function (k) { p[k] = form[k].value; });
    p.nilai_penting = Array.prototype.map.call(form.querySelectorAll('[name=nilai]:checked'), function (c) { return c.value; });
    p.terbit = form.terbit.checked;
    return p;
  }
  function clearErrors() { $('ferr').textContent = ''; form.querySelectorAll('.invalid').forEach(function (e) { e.classList.remove('invalid'); }); form.querySelectorAll('.ferr').forEach(function (e) { e.remove(); }); }
  function showErrors(err) {
    $('ferr').textContent = err.message + (err.detail ? ': periksa isian bertanda merah.' : '');
    var first = null;
    Object.keys(err.detail || {}).forEach(function (k) {
      var el = form[k] || (k === 'nilai_penting' ? null : null); if (!el || !el.classList) return;
      el.classList.add('invalid'); el.insertAdjacentHTML('afterend', '<span class="ferr">' + esc(err.detail[k]) + '</span>');
      first = first || el;
    });
    if (first) first.focus();
  }
  form.addEventListener('submit', async function (e) {
    e.preventDefault(); clearErrors();
    $('save').disabled = true;
    try {
      var o = S.cur ? await CB.api('/api/objek/' + S.cur.id, { method: 'PUT', body: payload() }) : await CB.api('/api/objek', { method: 'POST', body: payload() });
      S.dirty = false; CB.toast('Tersimpan: ' + o.kode);
      await loadList(); fill(o);
    } catch (err) { showErrors(err); }
    finally { $('save').disabled = false; }
  });
  $('del').onclick = async function () {
    if (!S.cur) return;
    if (!(await confirmDlg('Hapus "' + S.cur.nama + '"?', 'Objek, semua fotonya, dan dokumen SK akan dihapus permanen. Tindakan ini tidak dapat dibatalkan.', 'Hapus permanen'))) return;
    try { await CB.api('/api/objek/' + S.cur.id, { method: 'DELETE' }); S.dirty = false; S.cur = null; CB.toast('Objek dihapus'); form.hidden = true; $('empty').hidden = false; history.replaceState(null, '', location.pathname); await loadList(); }
    catch (err) { CB.toast(err.message); }
  };

  // ---------- Foto dan SK ----------
  function renderFiles() {
    var o = S.cur;
    if (!o) { $('fotobox').innerHTML = 'Simpan objek terlebih dahulu.'; $('skbox').innerHTML = 'Simpan objek terlebih dahulu.'; return; }
    $('skbox').innerHTML = (o.sk_url ? '<a href="' + encodeURI(o.sk_url) + '" target="_blank" rel="noopener">Lihat PDF SK</a> <button type="button" class="danger" id="skdel">Hapus PDF</button><br>' : '') +
      '<span class="upl"><input type="file" id="skfile" accept="application/pdf"><button type="button" id="skup">' + (o.sk_url ? 'Ganti PDF' : 'Unggah PDF') + '</button></span>';
    $('skup').onclick = async function () {
      var f = $('skfile').files[0]; if (!f) return CB.toast('Pilih berkas PDF');
      var fd = new FormData(); fd.append('sk', f);
      try { await CB.api('/api/objek/' + o.id + '/sk', { method: 'POST', body: fd }); CB.toast('PDF SK tersimpan'); refresh(); } catch (e) { CB.toast(e.message); }
    };
    if ($('skdel')) $('skdel').onclick = async function () {
      if (!(await confirmDlg('Hapus PDF SK?', 'Berkas PDF akan dihapus permanen.', 'Hapus'))) return;
      try { await CB.api('/api/objek/' + o.id + '/sk', { method: 'DELETE' }); refresh(); } catch (e) { CB.toast(e.message); }
    };
    var fotos = o.foto || [];
    $('fotobox').className = '';
    $('fotobox').innerHTML = '<div class="photos">' + fotos.map(function (f) {
      return '<div class="photo' + (f.utama ? ' main' : '') + '"><img src="' + encodeURI(f.thumb) + '" alt="' + esc(f.keterangan) + '"><div class="pi">' +
        '<input data-ket="' + f.id + '" value="' + esc(f.keterangan) + '" placeholder="Keterangan" aria-label="Keterangan foto">' +
        '<input data-src="' + f.id + '" value="' + esc(f.sumber) + '" placeholder="Sumber/fotografer" aria-label="Sumber foto">' +
        '<div>' + (f.utama ? '<button type="button" disabled>Foto utama</button>' : '<button type="button" data-main="' + f.id + '">Jadikan utama</button>') +
        '<button type="button" class="danger" data-fdel="' + f.id + '">Hapus</button></div></div></div>';
    }).join('') + '</div>' +
      '<div class="upl" style="margin-top:10px"><label>Pilih foto (JPG/PNG/WebP, maks. 10 berkas, 20 MB per berkas)<input type="file" id="ffile" accept="image/jpeg,image/png,image/webp,image/heic,image/heif" multiple></label>' +
      '<label>Keterangan<input id="fket" maxlength="300"></label><label>Sumber/fotografer<input id="fsrc" maxlength="300"></label><button type="button" id="fup">Unggah foto</button></div>';
    $('fup').onclick = async function () {
      var files = $('ffile').files; if (!files.length) return CB.toast('Pilih foto terlebih dahulu');
      var fd = new FormData(); Array.prototype.forEach.call(files, function (f) { fd.append('foto', f); });
      fd.append('keterangan', $('fket').value); fd.append('sumber', $('fsrc').value);
      $('fup').disabled = true; $('fup').textContent = 'Mengunggah…';
      try { await CB.api('/api/objek/' + o.id + '/foto', { method: 'POST', body: fd }); CB.toast(files.length + ' foto diunggah'); refresh(); }
      catch (e) { CB.toast(e.message); $('fup').disabled = false; $('fup').textContent = 'Unggah foto'; }
    };
    $('fotobox').onclick = async function (e) {
      var m = e.target.closest('[data-main]'), d = e.target.closest('[data-fdel]');
      if (m) { await CB.api('/api/foto/' + m.dataset.main, { method: 'PATCH', body: { utama: true } }); refresh(); }
      if (d && (await confirmDlg('Hapus foto?', 'Foto akan dihapus permanen.', 'Hapus'))) { await CB.api('/api/foto/' + d.dataset.fdel, { method: 'DELETE' }); refresh(); }
    };
    $('fotobox').onchange = async function (e) {
      var k = e.target.dataset.ket, s = e.target.dataset.src;
      if (k) await CB.api('/api/foto/' + k, { method: 'PATCH', body: { keterangan: e.target.value } });
      if (s) await CB.api('/api/foto/' + s, { method: 'PATCH', body: { sumber: e.target.value } });
      if (k || s) CB.toast('Keterangan foto tersimpan');
    };
  }
  async function refresh() {
    var o = await CB.api('/api/objek/' + S.cur.id);
    var keep = S.dirty; S.cur = o; renderFiles(); S.dirty = keep; loadList();
  }

  // ---------- Impor KML/KMZ ----------
  $('imp').onclick = function () { $('impfile').click(); };
  $('impfile').onchange = async function () {
    var f = $('impfile').files[0]; if (!f) return;
    var fd = new FormData(); fd.append('berkas', f);
    try {
      var r = await CB.api('/api/impor', { method: 'POST', body: fd });
      CB.toast(r.dibuat + ' titik diimpor sebagai draf' + (r.dilewati.length ? ', ' + r.dilewati.length + ' dilewati' : ''));
      if (r.dilewati.length) console.warn('Dilewati:', r.dilewati);
      S.filter = 'draf'; document.querySelectorAll('.chip[data-f]').forEach(function (x) { x.setAttribute('aria-pressed', String(x.dataset.f === 'draf')); });
      await loadList();
    } catch (e) { CB.toast(e.message); }
    $('impfile').value = '';
  };

  boot();
})();
