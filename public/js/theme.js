// Dimuat di <head> agar tema terpasang sebelum halaman digambar (tanpa kilatan).
(function () {
  var t = null;
  try { t = localStorage.getItem('cb-tema'); } catch (e) { /* penyimpanan tidak tersedia */ }
  if (t !== 'light' && t !== 'dark') t = window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  document.documentElement.dataset.theme = t;
})();
