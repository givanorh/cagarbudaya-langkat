// Fungsi bersama halaman publik dan admin.
/* global L */
var CB = (function () {
  'use strict';
  // Kunci API CARTO untuk tile peta dasar. Nilai ini tampil di peramban
  // (melekat pada URL tile), jadi bukan rahasia; batasi pemakaiannya lewat
  // pengaturan domain di akun CARTO bila kuota menjadi masalah.
  var CARTO_KEY = 'cb1_5pnu_1_943fdbe7493685bcde668d52';
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };

  async function api(url, opt) {
    opt = opt || {};
    var headers = Object.assign({ 'X-Requested-With': 'fetch' }, opt.headers || {});
    var body = opt.body;
    if (body && !(body instanceof FormData)) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(body); }
    var r = await fetch(url, { method: opt.method || 'GET', headers: headers, body: body, credentials: 'same-origin', cache: opt.cache || (location.pathname.indexOf('/admin') === 0 ? 'no-store' : 'default') });
    var data = null;
    try { data = await r.json(); } catch (e) { /* bukan JSON */ }
    if (!r.ok) { var err = new Error((data && data.error) || ('Galat ' + r.status)); err.status = r.status; err.detail = data && data.detail; throw err; }
    return data;
  }

  var ATTR_OSM = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
  var ATTR_CARTO = ATTR_OSM + ' &copy; <a href="https://carto.com/attributions">CARTO</a>';
  // Tile CARTO memakai kunci API pada parameter ?key=, sehingga host tunggal
  // basemaps.cartocdn.com dipakai langsung (tanpa subdomain {s}).
  var CARTO = {
    light: 'https://basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png?key=' + CARTO_KEY,
    dark: 'https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png?key=' + CARTO_KEY
  };
  var BASE = {
    light: { url: CARTO.light, o: { maxZoom: 20, attribution: ATTR_CARTO } },
    dark: { url: CARTO.dark, o: { maxZoom: 20, attribution: ATTR_CARTO } },
    osm: { url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', o: { subdomains: 'abc', maxZoom: 19, attribution: ATTR_OSM } },
    sat: { url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', o: { maxZoom: 19, attribution: 'Citra &copy; Esri, Maxar, Earthstar Geographics' } },
  };

  /** Mengelola peta dasar yang mengikuti tema. mode: 'tema' | 'osm' | 'sat' */
  function baseLayers(map) {
    var mode = 'tema', layer = null;
    try { mode = localStorage.getItem('cb-dasar') || 'tema'; } catch (e) { /* */ }
    function apply() {
      var key = mode === 'tema' ? document.documentElement.dataset.theme : mode;
      var b = BASE[key] || BASE.light;
      if (layer) map.removeLayer(layer);
      layer = L.tileLayer(b.url, b.o).addTo(map);
      layer.bringToBack();
    }
    apply();
    return { set: function (m) { mode = m; try { localStorage.setItem('cb-dasar', m); } catch (e) { /* */ } apply(); }, get: function () { return mode; }, refresh: apply };
  }

  function setTheme(t, btn) {
    document.documentElement.dataset.theme = t;
    try { localStorage.setItem('cb-tema', t); } catch (e) { /* */ }
    if (btn) btn.innerHTML = '<svg class="icon"><use href="#i-' + (t === 'dark' ? 'sun' : 'moon') + '"/></svg>';
    document.dispatchEvent(new CustomEvent('tema'));
  }
  function themeButton(btn) {
    setTheme(document.documentElement.dataset.theme, btn);
    btn.addEventListener('click', function () { setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark', btn); });
  }

  var toastT;
  function toast(msg) {
    var el = document.getElementById('toast');
    if (!el) { el = document.createElement('div'); el.id = 'toast'; el.className = 'toast'; el.setAttribute('role', 'status'); document.body.appendChild(el); }
    el.textContent = msg; el.hidden = false;
    clearTimeout(toastT); toastT = setTimeout(function () { el.hidden = true; }, 3200);
  }

  var BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];
  function tgl(s) { if (!/^\d{4}-\d{2}-\d{2}$/.test(s || '')) return s || ''; var p = s.split('-'); return Number(p[2]) + ' ' + BULAN[Number(p[1]) - 1] + ' ' + p[0]; }
  var gmaps = function (o) { return 'https://www.google.com/maps/search/?api=1&query=' + o.lat + ',' + o.lon; };
  var gdir = function (o) { return 'https://www.google.com/maps/dir/?api=1&destination=' + o.lat + ',' + o.lon; };
  var coord = function (o) { return Number(o.lat).toFixed(6) + ', ' + Number(o.lon).toFixed(6); };
  var KAT = { benda: 'Benda', bangunan: 'Bangunan', struktur: 'Struktur', situs: 'Situs', kawasan: 'Kawasan' };
  var STATUS = { CB: 'Cagar Budaya', ODCB: 'Objek Diduga Cagar Budaya' };

  async function copyText(t) {
    try { await navigator.clipboard.writeText(t); toast('Tersalin: ' + t); }
    catch (e) { toast('Salin manual: ' + t); }
  }

  return { esc: esc, api: api, baseLayers: baseLayers, themeButton: themeButton, toast: toast, tgl: tgl, gmaps: gmaps, gdir: gdir, coord: coord, KAT: KAT, STATUS: STATUS, copyText: copyText };
})();
