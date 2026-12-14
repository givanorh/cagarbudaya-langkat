// Penampil model 3D cagar budaya Tanjung Pura. Dibundel dengan esbuild ke public/js/3d.js
// (npm run build:3d) agar patuh CSP script-src 'self'.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { Life } from './life.js';
import { conformRoads } from './roads.js';

const BASE = '/model3d/';
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const lite = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent) || (navigator.hardwareConcurrency || 8) <= 4;
const narrow = matchMedia('(max-width: 900px)').matches;
const touch = matchMedia('(pointer: coarse)').matches;

const st = {
  cat: null, env: null, mode: null, slug: null, sel: null,
  quality: lite ? 'ringan' : 'penuh', labels: true, spin: false, infoMin: narrow,
  assets: new Map(), kawasan: null, studio: null, fly: null, busy: 0, life: null, playing: !reduced, follow: null,
};

// ------------------------------------------------------------------ dasar three.js
const canvas = $('#cv');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true, powerPreference: 'high-performance' });
} catch (e) {
  $('#stage').classList.add('nogl');
  $('#info').innerHTML = '<h2>Peramban tidak mendukung WebGL</h2><p>Tampilan 3D memerlukan WebGL. Coba buka halaman ini dengan Chrome, Edge, Firefox, atau Safari versi terbaru.</p>';
  throw e;
}
renderer.setPixelRatio(Math.min(devicePixelRatio, lite ? 1.5 : 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, 1, 0.5, 9000);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.listenToKeyEvents(canvas);
controls.keyPanSpeed = 20;

const HORIZON = new THREE.Color('#dde6e6'), ZENITH = new THREE.Color('#6f9fc8'), GROUND = new THREE.Color('#dde6e6');
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false,
  uniforms: { top: { value: ZENITH }, hor: { value: HORIZON }, bot: { value: GROUND } },
  vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: 'uniform vec3 top; uniform vec3 hor; uniform vec3 bot; varying vec3 vP; void main(){ float h = vP.y; vec3 c = h > 0.0 ? mix(hor, top, pow(min(1.0, h * 1.6), 0.7)) : mix(hor, bot, min(1.0, -h * 6.0)); gl_FragColor = vec4(c, 1.0); }',
});
const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), skyMat);
sky.scale.setScalar(8000);
sky.renderOrder = -1;
sky.frustumCulled = false;
scene.add(sky);
sky.onBeforeRender = () => sky.position.copy(camera.position);

{ // peta lingkungan untuk pantulan (air, logam, kaca)
  const pm = new THREE.PMREMGenerator(renderer);
  const s2 = new THREE.Scene();
  const m2 = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), skyMat.clone());
  s2.add(m2);
  scene.environment = pm.fromScene(s2, 0.02).texture;
  scene.environmentIntensity = 0.55;
}
const hemi = new THREE.HemisphereLight('#dfeaf2', '#6b5d45', 1.1);
scene.add(hemi);
const sun = new THREE.DirectionalLight('#fff1dc', 2.6);
const SUN_DIR = new THREE.Vector3(0.62, 0.9, 0.42).normalize();
sun.castShadow = true;
sun.shadow.mapSize.set(lite ? 1024 : 2048, lite ? 1024 : 2048);
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.6;
scene.add(sun, sun.target);

function aimSun(center, r) {
  sun.position.copy(center).addScaledVector(SUN_DIR, r * 3);
  sun.target.position.copy(center);
  const c = sun.shadow.camera;
  c.left = -r; c.right = r; c.top = r; c.bottom = -r; c.near = r * 0.5; c.far = r * 6;
  c.updateProjectionMatrix();
  sun.shadow.normalBias = Math.max(0.02, r / 900);
  renderer.shadowMap.needsUpdate = true;
}

// ------------------------------------------------------------------ material air
const texLoader = new THREE.TextureLoader();
const waterN = texLoader.load(BASE + 'tex/water_n.jpg');
waterN.wrapS = waterN.wrapT = THREE.RepeatWrapping;
const waterMat = new THREE.MeshStandardMaterial({ name: 'M_water', color: '#5a7a70', roughness: 0.05, metalness: 0.0, normalMap: waterN, normalScale: new THREE.Vector2(0.5, 0.5), envMapIntensity: 1.9 });
const anisotropy = Math.min(lite ? 4 : 8, renderer.capabilities.getMaxAnisotropy());
function filterMaps(m) {
  if (m?.map) m.map.anisotropy = anisotropy;
  if (m?.normalMap) m.normalMap.anisotropy = anisotropy;
}
function fixMaterials(root) {
  root.traverse(o => {
    if (!o.isMesh) return;
    const m = o.material;
    if (m && m.name === 'M_water') { o.material = waterMat; o.receiveShadow = false; o.castShadow = false; return; }
    o.castShadow = true;
    o.receiveShadow = true;
    filterMaps(m);
  });
}

// ------------------------------------------------------------------ pemuat
const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
// Tekstur dalam GLB memakai URL blob. Muat lewat img sesuai CSP situs.
loader.register(parser => {
  if (parser.json.images?.some(image => image.bufferView !== undefined)) parser.textureLoader = texLoader;
  return { name: 'TeksturTertanam' };
});
const loadEl = $('#load');
const ld = { total: 0, done: 0 };
function ldUpdate() {
  const busy = ld.done < ld.total;
  loadEl.hidden = !busy;
  if (!busy) { ld.total = ld.done = 0; return; }
  const pc = Math.round(100 * ld.done / ld.total);
  loadEl.querySelector('i').style.width = Math.max(4, pc) + '%';
  loadEl.querySelector('span').textContent = 'Memuat model ' + (ld.done + 1) + ' dari ' + ld.total;
}
const gltfCache = new Map();
function loadGLTF(file) {
  if (!gltfCache.has(file)) {
    ld.total++; ldUpdate();
    const p = loader.loadAsync(BASE + file);
    p.catch(() => toast('Berkas gagal dimuat: ' + file)).finally(() => { ld.done++; ldUpdate(); });
    gltfCache.set(file, p);
  }
  return gltfCache.get(file);
}
async function getJSON(file) {
  const r = await fetch(BASE + file);
  if (!r.ok) throw new Error(file + ' ' + r.status);
  return r.json();
}

// ------------------------------------------------------------------ tampilan satu aset (studio)
const studio = new THREE.Group();
scene.add(studio);
const groundMat = new THREE.MeshStandardMaterial({ color: '#9aa27a', roughness: 1 });
const pitMat = new THREE.MeshStandardMaterial({ color: '#6e6150', roughness: 1, side: THREE.BackSide });
let studioGround = null;
function makeStudioGround(obj, r) {
  if (studioGround) { studio.remove(studioGround); studioGround.traverse(o => o.geometry && o.geometry.dispose()); }
  const g = new THREE.Group();
  const shape = new THREE.Shape();
  shape.absarc(0, 0, r * 25, 0, Math.PI * 2, false);
  obj.updateMatrixWorld(true);
  obj.traverse(m => {
    if (!(m.isMesh && m.material === waterMat)) return;
    m.geometry.computeBoundingBox();
    const bb = m.geometry.boundingBox;
    const W = new THREE.Box3().copy(bb).applyMatrix4(m.matrixWorld);
    if (W.max.y > -0.3) return;
    const c = [[bb.min.x, bb.min.z], [bb.max.x, bb.min.z], [bb.max.x, bb.max.z], [bb.min.x, bb.max.z]]
      .map(([x, z]) => new THREE.Vector3(x, bb.max.y, z).applyMatrix4(m.matrixWorld));
    const h = new THREE.Path();
    c.forEach((p, k) => (k ? h.lineTo(p.x, -p.z) : h.moveTo(p.x, -p.z)));
    h.closePath();
    shape.holes.push(h);
    const sx = c[0].distanceTo(c[1]), sz = c[1].distanceTo(c[2]);
    const depth = 0.06 - W.min.y + 0.6;
    const pit = new THREE.Mesh(new THREE.BoxGeometry(sx, depth, sz), pitMat);
    const mid = c[0].clone().add(c[2]).multiplyScalar(0.5);
    pit.position.set(mid.x, -0.06 - depth / 2, mid.z);
    pit.rotation.y = Math.atan2(-(c[1].z - c[0].z), c[1].x - c[0].x);
    pit.receiveShadow = true;
    g.add(pit);
  });
  const ground = new THREE.Mesh(new THREE.ShapeGeometry(shape, 48), groundMat);
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = r < 4 ? -0.001 : -0.06;
  ground.receiveShadow = true;
  g.add(ground);
  studio.add(g);
  studioGround = g;
}
let studioObj = null;

async function showAsset(slug) {
  const a = st.cat.aset.find(x => x.slug === slug);
  if (!a) return route('kawasan');
  st.mode = 'aset'; st.slug = slug; st.sel = null;
  renderInfo(a);
  markList();
  if (st.kawasan) st.kawasan.visible = false;
  studio.visible = true;
  labelsEl.hidden = true; miniEl.hidden = true;
  $('#t-label').hidden = true;
  $('#t-play').hidden = true;
  $('#t-quality').hidden = true;
  $('#back3d').hidden = false;
  $('#compass').classList.add('solo');
  stopFollow();
  const token = ++st.busy;
  const g = await loadGLTF(a.file);
  if (token !== st.busy) return;
  if (studioObj) studio.remove(studioObj);
  studioObj = g.scene;
  fixMaterials(studioObj);
  studioObj.position.set(0, 0, 0);
  const site = st.env && st.env.sites[slug];
  studioObj.rotation.y = site ? site.rot : 0;
  st.studioYaw = studioObj.rotation.y;
  studio.add(studioObj);
  const box = new THREE.Box3().setFromObject(studioObj);
  const sph = box.getBoundingSphere(new THREE.Sphere());
  const r = a.potret ? sph.radius : Math.max(sph.radius, 4);
  makeStudioGround(studioObj, r);
  scene.fog = new THREE.Fog(HORIZON, r * 3, r * 10);
  const center = a.potret ? sph.center.clone() : new THREE.Vector3(sph.center.x, Math.max(sph.center.y * 0.7, 1), sph.center.z);
  aimSun(center, r * 1.15);
  controls.minDistance = r * 0.25;
  controls.maxDistance = r * 4.5;
  controls.maxPolarAngle = Math.PI / 2 - 0.04;
  controls.screenSpacePanning = true;
  const dist = r / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * (a.potret ? 1.07 : 0.78);
  const dir = (a.potret ? new THREE.Vector3(-0.18, 0.06, 1) : new THREE.Vector3(0.55, 0.42, 1)).normalize().applyAxisAngle(THREE.Object3D.DEFAULT_UP, studioObj.rotation.y);
  flyTo(center, center.clone().addScaledVector(dir, dist), true);
  st.home = { target: center.clone(), pos: center.clone().addScaledVector(dir, dist) };
  setSpin(!reduced && st.spinPref !== false);
  $('#compass').hidden = !!a.potret;
}

// ------------------------------------------------------------------ kawasan
const labelsEl = $('#labels');
const miniEl = $('#mini');
let labelList = [];

function placeMatrix(x, y, z, rot, s, out) {
  const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), rot);
  return out.compose(new THREE.Vector3(x, z, -y), q, new THREE.Vector3(s, s, s));
}

async function buildKawasan() {
  const grp = new THREE.Group();
  grp.name = 'kawasan';
  scene.add(grp);
  st.kawasan = grp;
  const [env, base, props] = await Promise.all([st.env ? st.env : getJSON('env.json'), loadGLTF('env-base.gltf'), loadGLTF('env-props.gltf')]);
  st.env = env;
  conformRoads(base.scene);
  fixMaterials(base.scene);
  base.scene.traverse(o => {
    if (!o.isMesh) return;
    if (/Medan|Jalan_laterite/.test(o.name)) o.castShadow = false;
  });
  grp.add(base.scene);
  // instans rumah dan vegetasi
  const inst = env.instances;
  st.instanced = [];
  props.scene.updateMatrixWorld(true);
  for (const root of props.scene.children) {
    const name = root.name.replace(/^proto_/, '');
    const arr = inst[name];
    if (!arr || !arr.length) continue;
    const n = arr.length / 5;
    const order = Array.from({ length: n }, (_, i) => i);
    for (let i = n - 1; i > 0; i--) { const j = (i * 7919 + 13) % (i + 1); [order[i], order[j]] = [order[j], order[i]]; }
    const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
    const veg = !/panggung|limas|pondok|kedai/.test(name);
    root.traverse(m => {
      if (!m.isMesh) return;
      const rel = new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld);
      const im = new THREE.InstancedMesh(m.geometry, m.material, n);
      const M = new THREE.Matrix4(), P = new THREE.Matrix4();
      order.forEach((k, i) => {
        placeMatrix(arr[k * 5], arr[k * 5 + 1], arr[k * 5 + 2], arr[k * 5 + 3], arr[k * 5 + 4], P);
        im.setMatrixAt(i, M.multiplyMatrices(P, rel));
      });
      im.instanceMatrix.needsUpdate = true;
      im.castShadow = true;
      im.receiveShadow = !veg;
      im.computeBoundingSphere();
      im.userData = { n, veg };
      filterMaps(m.material);
      grp.add(im);
      st.instanced.push(im);
    });
  }
  applyQuality();
  // aset situs pada koordinatnya
  const hide = env.hide_in_kawasan || {};
  for (const a of st.cat.aset) {
    const p = env.sites[a.slug];
    if (!p || p.noplace) continue;
    loadGLTF(a.file).then(g => {
      const o = g.scene.clone(true);
      fixMaterials(o);
      const hm = hide[a.slug] || [];
      o.traverse(m => { if (m.isMesh && hm.includes((m.material && m.material.name) || '')) m.visible = false; });
      o.position.set(p.x, p.z, -p.y);
      o.rotation.y = p.rot;
      o.userData.slug = a.slug;
      grp.add(o);
      st.assets.set(a.slug, o);
      renderer.shadowMap.needsUpdate = true;
    });
  }
  buildLabels();
  buildMini();
  const sultan = st.cat.aset.find(x => x.slug === 'sultan-abdul-aziz');
  let sg = null;
  if (sultan) { try { sg = await loadGLTF(sultan.file); } catch (e) { sg = null; } }
  st.life = new Life({ scene: grp, env, root: base.scene, sultanGLTF: sg, waterZ: env.water_z, quality: st.quality,
    load: f => loader.loadAsync(BASE + f) });
  for (const L of st.life.shipLabels()) addLabel(L.text, new THREE.Vector3(), L.text.startsWith('Sultan') ? 'tokoh' : 'kapal', null, L.obj, L.dz);
  renderer.shadowMap.needsUpdate = true;
}

function applyQuality() {
  const f = st.quality === 'ringan' ? 0.4 : 1;
  for (const im of st.instanced || []) {
    im.count = Math.max(1, Math.round(im.userData.n * (im.userData.veg ? f : Math.max(f, 0.75))));
    im.castShadow = st.quality === 'penuh' || !im.userData.veg;
  }
  renderer.shadowMap.needsUpdate = true;
}

function addLabel(text, pos, cls, slug, dyn, dz) {
  const el = document.createElement(slug || dyn ? 'button' : 'span');
  el.className = 'lbl ' + cls;
  el.textContent = text;
  if (slug || dyn) el.type = 'button';
  if (slug) el.dataset.slug = slug;
  labelsEl.appendChild(el);
  const L = { el, pos, cls, dyn, dz: dz || 0 };
  if (dyn) el.addEventListener('click', () => startFollow(dyn, text));
  labelList.push(L);
}

function buildLabels() {
  labelsEl.innerHTML = '';
  labelList = [];
  for (const a of st.cat.aset) {
    const p = st.env.sites[a.slug];
    if (!p) continue;
    const top = a.slug === 'masjid-azizi' ? 46 : 14;
    addLabel(a.nama.replace(/ \(.*\)$/, ''), new THREE.Vector3(p.x, p.z + top, -p.y), 'site', a.slug);
  }
  for (const l of st.env.labels) addLabel(l.text, new THREE.Vector3(l.x, l.z, -l.y), l.kind, null);
}

const _v = new THREE.Vector3();
const PRI = { site: 1, tokoh: 2, air: 3, kapal: 4, bangunan: 5, rujukan: 6 };
function updateLabels() {
  if (labelsEl.hidden) return;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  const cand = [];
  for (const L of labelList) {
    if (L.dyn) { L.pos.copy(L.dyn.pos); L.pos.y += L.dz; }
    _v.copy(L.pos).project(camera);
    const d = camera.position.distanceTo(L.pos);
    const far = L.cls === 'site' ? 2600 : (L.cls === 'air' ? 1800 : (L.cls === 'tokoh' ? 260 : 700));
    const ok = _v.z < 1 && _v.x > -1 && _v.x < 1 && _v.y > -1 && _v.y < 0.96 && d < far;
    if (!ok) { L.show = false; continue; }
    L.sx = (_v.x + 1) / 2 * w; L.sy = (1 - _v.y) / 2 * h; L.d = d;
    const sel = !!(L.el.dataset.slug && L.el.dataset.slug === st.sel);
    L.pri = sel ? 0 : PRI[L.cls] || 9;
    cand.push(L);
  }
  cand.sort((a, b) => a.pri - b.pri || a.d - b.d);
  const placed = [];
  for (const L of cand) {
    if (!L.w) { L.el.style.display = ''; L.w = L.el.offsetWidth || 80; L.h = L.el.offsetHeight || 20; }
    const r = [L.sx - L.w / 2 - 2, L.sy - L.h - 12, L.sx + L.w / 2 + 2, L.sy];
    L.show = !placed.some(q => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1]);
    if (L.show) placed.push(r);
  }
  for (const L of labelList) {
    if (!L.show) { if (!L.hid) { L.el.style.display = 'none'; L.hid = true; } continue; }
    if (L.hid) { L.el.style.display = ''; L.hid = false; }
    L.el.style.transform = `translate(${L.sx.toFixed(1)}px,${L.sy.toFixed(1)}px) translate(-50%,-100%)`;
    L.el.classList.toggle('sel', L.pri === 0);
  }
}

labelsEl.addEventListener('click', e => {
  const b = e.target.closest('button[data-slug]');
  if (b) selectSite(b.dataset.slug, true);
});

function selectSite(slug, fly) {
  st.sel = slug;
  const a = st.cat.aset.find(x => x.slug === slug);
  renderInfo(a, true);
  if (fly && st.env.sites[slug]) {
    const p = st.env.sites[slug];
    const t = new THREE.Vector3(p.x, p.z + 6, -p.y);
    const hd = THREE.MathUtils.degToRad(p.heading + 35);
    const dir = new THREE.Vector3(Math.sin(hd), 0.62, -Math.cos(hd)).normalize();
    flyTo(t, t.clone().addScaledVector(dir, slug === 'masjid-azizi' || slug === 'situs-istana-darussalam' ? 150 : 110));
  }
  history.replaceState(null, '', '#kawasan/' + slug);
  updateMini(true);
}

// peta kecil
const MW = 220, MH = 196;
function buildMini() {
  const [x0, x1, y0, y1] = st.env.bounds;
  const sx = MW / (x1 - x0), sy = MH / (y1 - y0);
  st.miniTx = (x, y) => [((x - x0) * sx).toFixed(1), ((y1 - y) * sy).toFixed(1)];
  const path = arr => { let d = ''; for (let i = 0; i < arr.length; i += 2) { const [a, b] = st.miniTx(arr[i], arr[i + 1]); d += (i ? 'L' : 'M') + a + ' ' + b; } return d; };
  let svg = `<svg viewBox="0 0 ${MW} ${MH}" width="${MW}" height="${MH}" role="img" aria-label="Peta kecil kawasan. Klik untuk memindahkan pandangan.">`;
  svg += `<rect width="${MW}" height="${MH}" class="m-bg"/>`;
  for (const r of st.env.mini.roads) svg += `<path d="${path(r)}" class="m-road"/>`;
  for (const r of st.env.mini.rivers) svg += `<path d="${path(r.p)}" class="m-river" stroke-width="${Math.max(1.5, r.w * sx).toFixed(1)}"/>`;
  for (const a of st.cat.aset) {
    const p = st.env.sites[a.slug]; if (!p) continue;
    const [cx, cy] = st.miniTx(p.x, p.y);
    svg += `<circle cx="${cx}" cy="${cy}" r="3.2" class="m-site" data-slug="${esc(a.slug)}"><title>${esc(a.nama)}</title></circle>`;
  }
  svg += '<path id="m-cam" class="m-cam" d="M0 -9 L6 6 L0 3 L-6 6 Z"/></svg>';
  miniEl.innerHTML = svg;
  miniEl.querySelector('svg').addEventListener('click', e => {
    const s = e.target.closest('[data-slug]');
    if (s) return selectSite(s.dataset.slug, true);
    const rc = e.currentTarget.getBoundingClientRect();
    const x = x0 + (e.clientX - rc.left) / rc.width * (x1 - x0);
    const y = y1 - (e.clientY - rc.top) / rc.height * (y1 - y0);
    const t = new THREE.Vector3(x, 0, -y);
    flyTo(t, camera.position.clone().sub(controls.target).add(t));
  });
}
let miniT = 0;
function updateMini(force) {
  if (miniEl.hidden || !st.miniTx) return;
  const now = performance.now();
  if (!force && now - miniT < 120) return;
  miniT = now;
  const t = controls.target;
  const [cx, cy] = st.miniTx(t.x, -t.z);
  const d = camera.position.clone().sub(t);
  const ang = Math.atan2(-d.x, d.z) * 180 / Math.PI;
  const c = miniEl.querySelector('#m-cam');
  if (c) c.setAttribute('transform', `translate(${cx} ${cy}) rotate(${ang.toFixed(1)})`);
  miniEl.querySelectorAll('.m-site').forEach(el => el.classList.toggle('sel', el.dataset.slug === st.sel));
}

const OVERVIEW = { target: new THREE.Vector3(70, 0, -110), pos: new THREE.Vector3(390, 360, 300) };
async function showKawasan(sel) {
  st.mode = 'kawasan'; st.slug = 'kawasan';
  markList();
  studio.visible = false;
  setSpin(false);
  ++st.busy;
  renderInfo(st.cat.kawasan);
  scene.fog = new THREE.FogExp2(HORIZON, 0.00052);
  controls.minDistance = 12;
  controls.maxDistance = 2600;
  controls.maxPolarAngle = 1.42;
  controls.screenSpacePanning = false;
  $('#t-label').hidden = false;
  $('#t-play').hidden = false;
  $('#t-quality').hidden = false;
  $('#compass').hidden = false;
  $('#compass').classList.remove('solo');
  $('#back3d').hidden = true;
  if (!st.kawasan) {
    flyTo(OVERVIEW.target, OVERVIEW.pos, true);
    await buildKawasan();
  } else {
    st.kawasan.visible = true;
    if (!sel) flyTo(OVERVIEW.target, OVERVIEW.pos, true);
  }
  st.home = OVERVIEW;
  labelsEl.hidden = !st.labels;
  miniEl.hidden = false;
  updateMini(true);
  if (sel) selectSite(sel, true);
}

// ------------------------------------------------------------------ kamera
function flyTo(target, pos, instant) {
  if (instant || reduced) {
    controls.target.copy(target); camera.position.copy(pos); controls.update(); st.fly = null; return;
  }
  st.fly = { t0: performance.now(), dur: 1100, a: controls.target.clone(), b: target.clone(), p: camera.position.clone(), q: pos.clone() };
}
function stepFly(now) {
  const f = st.fly; if (!f) return;
  let k = Math.min(1, (now - f.t0) / f.dur);
  k = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
  controls.target.lerpVectors(f.a, f.b, k);
  camera.position.lerpVectors(f.p, f.q, k);
  if (k >= 1) st.fly = null;
}
controls.addEventListener('start', () => { st.fly = null; hint(false); });

let lastShadowAt = new THREE.Vector3(1e9, 0, 0), lastShadowR = 0;
function kawasanShadow() {
  const t = controls.target;
  const d = camera.position.distanceTo(t);
  const r = THREE.MathUtils.clamp(d * 0.75, 60, lite ? 260 : 420);
  if (t.distanceTo(lastShadowAt) > r * 0.18 || Math.abs(r - lastShadowR) > r * 0.25) {
    const c = new THREE.Vector3(t.x, 0, t.z);
    aimSun(c, r);
    lastShadowAt.copy(t); lastShadowR = r;
  }
}

// ------------------------------------------------------------------ UI
function setSpin(on) {
  st.spin = on;
  controls.autoRotate = on;
  controls.autoRotateSpeed = 0.6;
  $('#t-spin').setAttribute('aria-pressed', String(on));
}
$('#t-spin').onclick = () => { st.spinPref = !st.spin; setSpin(!st.spin); };
$('#t-home').onclick = () => {
  stopFollow();
  if (st.mode !== 'kawasan') { location.hash = 'kawasan'; return; }
  st.sel = null; renderInfo(st.cat.kawasan); history.replaceState(null, '', '#kawasan');
  flyTo(OVERVIEW.target, OVERVIEW.pos);
};
$('#t-reset').onclick = () => { stopFollow(); if (st.home) flyTo(st.home.target, st.home.pos); };
function setPlaying(on) {
  st.playing = on;
  const b = $('#t-play');
  b.setAttribute('aria-pressed', String(on));
  b.setAttribute('aria-label', on ? 'Jeda gerak kapal dan warga' : 'Jalankan gerak kapal dan warga');
  b.title = b.getAttribute('aria-label');
  b.querySelector('use').setAttribute('href', on ? '#i-pause' : '#i-play');
}
$('#t-play').onclick = () => setPlaying(!st.playing);
setPlaying(st.playing);
// kompas: U di atas saat pandangan menghadap utara; klik untuk menghadap utara
const compassEl = $('#compass');
compassEl.onclick = () => {
  stopFollow();
  const t = controls.target, d = camera.position.clone().sub(t);
  const hz = Math.hypot(d.x, d.z);
  flyTo(t.clone(), new THREE.Vector3(t.x, camera.position.y, t.z + hz));
};
function updateCompass() {
  if (compassEl.hidden) return;
  const f = controls.target.clone().sub(camera.position);
  const bearing = Math.atan2(f.x, -f.z) * 180 / Math.PI;
  compassEl.querySelector('.rose').style.transform = `rotate(${(-bearing).toFixed(1)}deg)`;
}
// ikuti kapal, Sultan, atau pedati
const _fp = new THREE.Vector3();
function startFollow(obj, name) {
  if (!obj || !obj.pos) return;
  st.follow = obj;
  const p = obj.pos;
  const d = camera.position.clone().sub(controls.target);
  const want = obj.followDist || (obj === (st.life && st.life.sultan) ? 14 : 45);
  d.setLength(want); d.y = Math.max(d.y, want * 0.45);
  flyTo(p.clone(), p.clone().add(d));
  st.followName = name;
  toast('Mengikuti ' + name + '. Seret layar untuk berhenti mengikuti.');
}
function stopFollow() { st.follow = null; }
controls.addEventListener('start', () => stopFollow());
$('#t-label').onclick = () => {
  st.labels = !st.labels;
  $('#t-label').setAttribute('aria-pressed', String(st.labels));
  if (st.mode === 'kawasan') labelsEl.hidden = !st.labels;
};
const qSel = $('#t-quality');
qSel.value = st.quality;
qSel.onchange = () => { st.quality = qSel.value; applyQuality(); };

function renderInfo(a, fromKawasan) {
  if (!a) return;
  const status = a.jenis === 'CB' ? '<span class="badge CB">Cagar Budaya</span>' : a.jenis === 'ODCB' ? '<span class="badge ODCB">ODCB</span>' : `<span class="badge muted">${esc(a.jenis)}</span>`;
  let acts = '';
  if (fromKawasan && !st.env.sites[a.slug]?.noplace) acts += `<a class="pri" href="#${esc(a.slug)}">Buka model ini</a>`;
  else if (fromKawasan) acts += `<a class="pri" href="#${esc(a.slug)}">Buka model ruas jalan</a>`;
  else if (a.slug !== 'kawasan' && st.cat.aset.some(x => x.slug === a.slug) && a.slug !== 'kapal-dagang' && !a.potret) acts += `<a href="#kawasan/${esc(a.slug)}">Lihat di kawasan</a>`;
  if (a.peta) acts += `<a href="/#${esc(a.slug)}">Buka di peta</a>`;
  let life = '';
  if (a.slug === 'kawasan') {
    life = '<div class="life"><p class="lh">Ikuti aktivitas</p><div class="acts">' +
      [['perahu', 'Perahu dagang ke Istana Darussalam'], ['bongkar', 'Bongkar muat di Dermaga Pecinan'], ['sultan', 'Sultan Abdul Aziz di alun-alun'],
        ['lapangan', 'Pelajar membaca di lapangan Masjid Azizi'], ['pasar', 'Pedagang di pertokoan Pecinan'], ['pedati', 'Pedati kerbau di jalan raya'],
        ['kerbau', 'Petani menuntun kerbau']]
        .map(([k, t]) => `<button type="button" data-follow="${k}">${esc(t)}</button>`).join('') + '</div></div>';
  }
  $('#info').innerHTML = `<h2>${esc(a.nama)}</h2><p class="meta">${status} <span>${esc(a.masa)}</span></p>` +
    `<p>${esc(a.ringkasan)}</p>` +
    `<details><summary>Catatan rekonstruksi</summary><p>${esc(a.rekonstruksi)}</p>${a.ukuran ? `<p class="muted">${esc(a.ukuran)}.</p>` : ''}</details>` +
    (acts ? `<div class="acts">${acts}</div>` : '') + life +
    (fromKawasan ? '<button class="ib close" id="info-x" aria-label="Tutup keterangan"><svg class="icon"><use href="#i-x"/></svg></button>' : '<button class="ib close" id="info-min" aria-expanded="true" aria-label="Ringkas keterangan"><svg class="icon"><use href="#i-chev"/></svg></button>');
  $('#info').querySelectorAll('[data-follow]').forEach(b => {
    b.onclick = () => {
      if (!st.life) { toast('Kawasan masih dimuat.'); return; }
      const o = st.life.focus(b.dataset.follow);
      if (!o) return;
      if (b.dataset.follow === 'lapangan' || b.dataset.follow === 'bongkar' || b.dataset.follow === 'pasar') {
        stopFollow();
        const t = o.pos.clone(), d = o.view ? o.view.clone() : camera.position.clone().sub(controls.target).setLength(o.viewDist || 40);
        if (!o.view) d.y = Math.max(d.y, (o.viewDist || 40) * 0.42);
        flyTo(t, t.clone().add(d));
      } else startFollow(o, b.textContent);
    };
  });
  const x = $('#info-x');
  if (x) x.onclick = () => { st.sel = null; renderInfo(st.cat.kawasan); history.replaceState(null, '', '#kawasan'); updateMini(true); };
  const mn = $('#info-min');
  const infoEl = $('#info');
  if (st.infoMin) infoEl.classList.add('min'); else infoEl.classList.remove('min');
  if (mn) {
    mn.setAttribute('aria-expanded', String(!st.infoMin));
    mn.onclick = () => { st.infoMin = !st.infoMin; infoEl.classList.toggle('min', st.infoMin); mn.setAttribute('aria-expanded', String(!st.infoMin)); mn.setAttribute('aria-label', st.infoMin ? 'Tampilkan keterangan lengkap' : 'Ringkas keterangan'); };
  }
}

function buildList() {
  const items = [st.cat.kawasan, ...st.cat.aset];
  $('#list').innerHTML = items.map(a => `<a class="card3" href="#${a.slug === 'kawasan' ? 'kawasan' : esc(a.slug)}" data-slug="${esc(a.slug)}">` +
    `<b>${esc(a.nama)}</b><span>${esc(a.masa)}${a.jenis === 'CB' ? ', cagar budaya' : a.jenis === 'ODCB' ? ', ODCB' : ''}</span></a>`).join('');
}
function markList() {
  document.querySelectorAll('.card3').forEach(c => c.setAttribute('aria-current', String(c.dataset.slug === st.slug)));
  const cur = document.querySelector('.card3[aria-current=true]');
  if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: 'nearest' });
}

let hintT;
function hint(show) {
  const h = $('#hint');
  if (!show) { h.hidden = true; clearTimeout(hintT); return; }
  h.hidden = false;
  hintT = setTimeout(() => { h.hidden = true; }, 9000);
}

function toast(msg) {
  const t = document.createElement('div');
  t.className = 'toast'; t.setAttribute('role', 'status'); t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

// klik pada bangunan di kawasan
const ray = new THREE.Raycaster();
let downAt = null;
canvas.addEventListener('pointerdown', e => { downAt = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', e => {
  if (!downAt || st.mode !== 'kawasan') return;
  if (Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) > 5) return;
  const rc = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2((e.clientX - rc.left) / rc.width * 2 - 1, -(e.clientY - rc.top) / rc.height * 2 + 1), camera);
  const objs = [...st.assets.values()];
  const hit = ray.intersectObjects(objs, true)[0];
  if (!hit) return;
  let o = hit.object;
  while (o && !o.userData.slug) o = o.parent;
  if (o) selectSite(o.userData.slug, false);
});

// tema
const themeBtn = $('#theme');
function themeIcon() { themeBtn.querySelector('use').setAttribute('href', document.documentElement.dataset.theme === 'dark' ? '#i-sun' : '#i-moon'); }
themeBtn.onclick = () => {
  const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem('cb-tema', t); } catch (e) { /* abaikan */ }
  themeIcon();
};
themeIcon();

// panel samping di layar sempit
$('#sidetoggle').onclick = () => {
  const s = $('#side');
  const c = s.classList.toggle('collapsed');
  $('#sidetoggle').setAttribute('aria-expanded', String(!c));
};

// ------------------------------------------------------------------ rute
function route(h) {
  if (h !== undefined) { location.hash = h; return; }
  const raw = decodeURIComponent(location.hash.slice(1));
  if (!raw || raw === 'kawasan') return showKawasan();
  if (raw.startsWith('kawasan/')) return showKawasan(raw.slice(8));
  return showAsset(raw);
}
window.addEventListener('hashchange', () => route());

// ------------------------------------------------------------------ putaran gambar
let lastOff = '';
function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  const info = $('#info');
  const wide = w > 820 && !info.classList.contains('min');
  const ox = wide ? -Math.round(Math.min(info.offsetWidth + 12, w * 0.45) / 2) : 0;
  const key = w + 'x' + h + ':' + ox;
  if (key !== lastOff) {
    lastOff = key;
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(h, 1);
    if (ox) camera.setViewOffset(w, h, ox, 0, w, h); else camera.clearViewOffset();
    camera.updateProjectionMatrix();
  }
}
renderer.shadowMap.autoUpdate = false;
let prev = performance.now();
function frame(now) {
  const dt = Math.min(0.05, (now - prev) / 1000); prev = now;
  resize();
  stepFly(now);
  controls.update(dt);
  const dn = controls.minDistance < 1 ? 0.02 : THREE.MathUtils.clamp(camera.position.distanceTo(controls.target) * 0.008, 0.3, 6);
  if (Math.abs(dn - camera.near) > 0.05) { camera.near = dn; camera.updateProjectionMatrix(); }
  if (st.mode === 'kawasan') {
    const t = controls.target;
    if (st.env) {
      const [x0, x1, y0, y1] = st.env.bounds;
      t.x = THREE.MathUtils.clamp(t.x, x0, x1); t.z = THREE.MathUtils.clamp(t.z, -y1, -y0);
      t.y = THREE.MathUtils.clamp(t.y, 0, 40);
    }
    if (camera.position.y < t.y + 2) camera.position.y = t.y + 2;
    if (st.life) st.life.camPos.copy(camera.position);
    if (st.life && st.playing) st.life.update(dt);
    if (st.follow && !st.fly) {
      _fp.copy(st.follow.pos).sub(controls.target);
      const k = Math.min(1, dt * 3);
      _fp.multiplyScalar(k);
      controls.target.add(_fp); camera.position.add(_fp);
    }
    kawasanShadow();
    updateLabels();
    updateMini();
  }
  updateCompass();
  const s = now * 0.00002;
  waterN.offset.set(s * 1.3, s * 0.7);
  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}

// ------------------------------------------------------------------ mulai
(async () => {
  try {
    [st.cat, st.env] = await Promise.all([getJSON('aset.json'), getJSON('env.json')]);
  } catch (e) {
    $('#info').innerHTML = '<h2>Data model tidak dapat dimuat</h2><p>Muat ulang halaman. Bila masalah berlanjut, periksa koneksi internet.</p>';
    return;
  }
  buildList();
  if (narrow) { $('#side').classList.add('collapsed'); $('#sidetoggle').setAttribute('aria-expanded', 'false'); }
  if (touch) $('#hint').textContent = 'Geser satu jari untuk memutar, cubit untuk memperbesar, geser dua jari untuk menggeser.';
  hint(true);
  requestAnimationFrame(frame);
  route();
})();
window.__cb3d = { st, scene, camera, controls, renderer };
