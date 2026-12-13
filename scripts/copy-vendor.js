// Menyalin pustaka peta ke public/vendor agar situs tidak bergantung pada CDN.
import fs from 'node:fs';
const cp = (a, b) => { fs.mkdirSync(b.replace(/\/[^/]+$/, ''), { recursive: true }); fs.cpSync(a, b, { recursive: true }); };
cp('node_modules/leaflet/dist/leaflet.js', 'public/vendor/leaflet/leaflet.js');
cp('node_modules/leaflet/dist/leaflet.css', 'public/vendor/leaflet/leaflet.css');
cp('node_modules/leaflet/dist/images', 'public/vendor/leaflet/images');
cp('node_modules/leaflet.markercluster/dist/leaflet.markercluster.js', 'public/vendor/markercluster/leaflet.markercluster.js');
cp('node_modules/leaflet.markercluster/dist/MarkerCluster.css', 'public/vendor/markercluster/MarkerCluster.css');
console.log('vendor disalin');
