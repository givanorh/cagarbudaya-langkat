// Kehidupan kawasan: kapal berlayar dan bongkar muat, kuli angkut, warga berjalan, pedagang,
// pelajar membaca di lapangan Masjid Azizi, Sultan Abdul Aziz berjalan dengan pembawa payung, pedati.
// Koordinat data: x timur, y utara, z atas (meter). Three.js: (x, z, -y).
import * as THREE from 'three';
import { clone as skelClone } from 'three/addons/utils/SkeletonUtils.js';
import { People } from './people.js';

const V3 = (x, y, z) => new THREE.Vector3(x, z, -y);
let seed = 7;
const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
const pick = a => a[Math.floor(rnd() * a.length)];

// ------------------------------------------------------------------ jalur (polilinear dengan panjang busur)
class Path {
  constructor(flat, stride, wz) {
    this.p = [];
    for (let i = 0; i < flat.length; i += stride) this.p.push(new THREE.Vector3(flat[i], stride === 3 ? flat[i + 2] : wz, -flat[i + 1]));
    this.s = [0];
    for (let i = 1; i < this.p.length; i++) this.s.push(this.s[i - 1] + this.p[i].distanceTo(this.p[i - 1]));
    this.len = this.s[this.s.length - 1];
  }
  at(s, out, dir) {
    s = Math.max(0, Math.min(this.len, s));
    let lo = 0, hi = this.s.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (this.s[m] <= s) lo = m; else hi = m; }
    const a = this.p[lo], b = this.p[hi], L = this.s[hi] - this.s[lo] || 1;
    out.lerpVectors(a, b, (s - this.s[lo]) / L);
    if (dir) dir.subVectors(b, a).normalize();
    return out;
  }
}

// ------------------------------------------------------------------ orang (bagian tubuh sebagai InstancedMesh)
const SKIN = ['#8d5a3b', '#a06a45', '#7a4a2e', '#b07a52'];
const BAJU = ['#f2efe6', '#e8e2c8', '#2f5f8a', '#8a2f2f', '#d9c27a', '#3f6e4a', '#ffffff', '#6a4a8a', '#c8a060', '#2a2a2a'];
const KAIN = ['#7a2430', '#2f4f7a', '#3d5f3a', '#6a4a2a', '#8a6a2a', '#463a5a', '#9a3a2a', '#2a2a3a'];

function partGeo(w, h, d, pivotTop) {
  const g = new THREE.BoxGeometry(w, h, d);
  g.translate(0, pivotTop ? -h / 2 : h / 2, 0);
  return g;
}

class Crowd {
  constructor(scene, max) {
    this.max = max; this.n = 0; this.people = [];
    const mat = c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.85 });
    const mk = (geo, color, castShadow = true) => {
      const m = new THREE.InstancedMesh(geo, mat(color || '#ffffff'), max);
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      m.count = 0; m.castShadow = castShadow; m.frustumCulled = false;
      scene.add(m); return m;
    };
    this.legL = mk(partGeo(0.12, 0.8, 0.12, true), '#ffffff');
    this.legR = mk(partGeo(0.12, 0.8, 0.12, true), '#ffffff');
    this.kain = mk(new THREE.CylinderGeometry(0.2, 0.25, 0.6, 8).translate(0, -0.3, 0), '#ffffff');
    this.torso = mk(partGeo(0.38, 0.56, 0.22, false), '#ffffff');
    this.armL = mk(partGeo(0.09, 0.6, 0.09, true), '#ffffff');
    this.armR = mk(partGeo(0.09, 0.6, 0.09, true), '#ffffff');
    this.head = mk(new THREE.SphereGeometry(0.12, 10, 8), '#ffffff');
    this.hat = mk(new THREE.CylinderGeometry(0.125, 0.125, 0.12, 10).translate(0, 0.06, 0), '#ffffff');
    this.caping = mk(new THREE.ConeGeometry(0.36, 0.2, 12).translate(0, 0.1, 0), '#c9a663');
    this.item = mk(new THREE.BoxGeometry(0.5, 0.28, 0.3), '#cbb68c');
    this.book = mk(new THREE.BoxGeometry(0.22, 0.03, 0.16), '#f4f0e0', false);
    this.parts = [this.legL, this.legR, this.kain, this.torso, this.armL, this.armR, this.head, this.hat, this.caping, this.item, this.book];
    this.M = new THREE.Matrix4(); this.R = new THREE.Matrix4(); this.T = new THREE.Matrix4(); this.Q = new THREE.Quaternion();
    this.zero = new THREE.Matrix4().makeScale(0, 0, 0);
    this.c = new THREE.Color();
  }
  add(opts) {
    if (this.n >= this.max) return null;
    const i = this.n++;
    const p = Object.assign({ i, pos: new THREE.Vector3(), yaw: 0, phase: rnd() * 6.28, mode: 'stand', hat: rnd() < 0.55 ? 'songkok' : (rnd() < 0.5 ? 'caping' : 'none'), carry: null, sitting: false }, opts);
    const setc = (m, col) => { m.setColorAt(i, this.c.set(col)); };
    const skin = pick(SKIN), baju = p.baju || pick(BAJU), kain = p.kain || pick(KAIN);
    setc(this.legL, skin); setc(this.legR, skin); setc(this.armL, baju); setc(this.armR, baju);
    setc(this.torso, baju); setc(this.kain, kain); setc(this.head, skin);
    setc(this.hat, p.hatColor || '#1d1b1b'); setc(this.caping, '#c9a663'); setc(this.item, p.itemColor || '#cbb68c'); setc(this.book, '#efe6c8');
    for (const m of this.parts) { m.count = this.n; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
    this.people.push(p);
    return p;
  }
  pose(p) {
    const { M, R, T, Q } = this;
    if (p.av) { for (const m of this.parts) m.setMatrixAt(p.i, this.zero); return; }
    const walk = p.mode === 'walk' || p.mode === 'carry';
    const sw = walk ? Math.sin(p.phase) * 0.55 : 0;
    const sit = p.mode === 'sit';
    const hip = sit ? 0.18 : 0.86 + (walk ? Math.abs(Math.cos(p.phase)) * 0.03 : 0);
    Q.setFromAxisAngle(THREE.Object3D.DEFAULT_UP, p.yaw);
    R.compose(p.pos, Q, _one);
    const set = (mesh, x, y, z, rx, sx = 1, sy = 1, sz = 1) => {
      T.makeRotationX(rx); T.setPosition(x, y, z);
      if (sx !== 1 || sy !== 1 || sz !== 1) T.multiply(_S.makeScale(sx, sy, sz));
      M.multiplyMatrices(R, T); mesh.setMatrixAt(p.i, M);
    };
    if (sit) {
      set(this.legL, -0.1, hip, 0.02, -1.45); set(this.legR, 0.1, hip, 0.02, -1.45);
      set(this.kain, 0, hip + 0.05, 0.05, -1.35, 1.1, 0.7, 1);
    } else {
      set(this.legL, -0.09, hip, 0, sw); set(this.legR, 0.09, hip, 0, -sw);
      set(this.kain, 0, hip + 0.02, 0, 0, 1, p.longKain ? 1.3 : 0.9, 1);
    }
    set(this.torso, 0, hip, 0, sit ? -0.08 : 0);
    const sh = hip + 0.54;
    if (p.mode === 'carry') {
      set(this.armL, -0.24, sh, 0, Math.PI * 0.92); set(this.armR, 0.24, sh, 0, -sw * 0.6);
      set(this.item, 0, sh + 0.32, -0.02, 0);
    } else if (sit || p.mode === 'read') {
      set(this.armL, -0.22, sh, 0.02, -1.0); set(this.armR, 0.22, sh, 0.02, -1.0);
      set(this.book, 0, sh - 0.28, 0.42, -0.5 + Math.sin(p.phase * 0.3) * 0.05);
      this.item.setMatrixAt(p.i, this.zero);
    } else if (p.mode === 'umbrella') {
      set(this.armL, -0.24, sh, 0, sw * 0.8); set(this.armR, 0.24, sh, 0.05, -2.6);
      this.item.setMatrixAt(p.i, this.zero); this.book.setMatrixAt(p.i, this.zero);
    } else {
      set(this.armL, -0.24, sh, 0, -sw * 0.8); set(this.armR, 0.24, sh, 0, sw * 0.8);
      if (p.basket) set(this.item, 0, sh + 0.4, 0, 0, 0.9, 0.9, 0.9); else this.item.setMatrixAt(p.i, this.zero);
    }
    if (!(sit || p.mode === 'read')) this.book.setMatrixAt(p.i, this.zero);
    set(this.head, 0, sh + 0.16 + (sit ? Math.sin(p.phase * 0.5) * 0.01 : 0), 0, 0);
    if (p.hat === 'songkok') { set(this.hat, 0, sh + 0.23, 0, 0); this.caping.setMatrixAt(p.i, this.zero); }
    else if (p.hat === 'caping') { set(this.caping, 0, sh + 0.24, 0, 0); this.hat.setMatrixAt(p.i, this.zero); }
    else { this.hat.setMatrixAt(p.i, this.zero); this.caping.setMatrixAt(p.i, this.zero); }
  }
  flush() { for (const m of this.parts) m.instanceMatrix.needsUpdate = true; }
}
const _one = new THREE.Vector3(1, 1, 1);
const _S = new THREE.Matrix4();

// ------------------------------------------------------------------ pedati (gerobak lembu)
function makeCart() {
  const g = new THREE.Group();
  const wood = new THREE.MeshStandardMaterial({ color: '#7a5a3a', roughness: 0.9 });
  const atap = new THREE.MeshStandardMaterial({ color: '#8a7448', roughness: 1, side: THREE.DoubleSide });
  const ox = new THREE.MeshStandardMaterial({ color: '#a08c74', roughness: 0.9 });
  const body = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.5, 2.6), wood); body.position.set(0, 1.0, -0.6); g.add(body);
  const roof = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.95, 2.4, 12, 1, true, -Math.PI / 2, Math.PI), atap);
  roof.rotation.x = Math.PI / 2; roof.rotation.z = Math.PI / 2; roof.position.set(0, 1.35, -0.6); g.add(roof);
  const shaft = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.12, 2.6), wood); shaft.position.set(0, 1.0, 1.6); g.add(shaft);
  const wheels = [];
  for (const sx of [-0.85, 0.85]) {
    const w = new THREE.Mesh(new THREE.CylinderGeometry(0.75, 0.75, 0.1, 16), wood);
    w.rotation.z = Math.PI / 2; w.position.set(sx, 0.75, -0.6); g.add(w); wheels.push(w);
  }
  const oxBody = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.75, 1.7), ox); oxBody.position.set(0, 1.15, 2.6); g.add(oxBody);
  const oxHead = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.45, 0.6), ox); oxHead.position.set(0, 1.35, 3.6); g.add(oxHead);
  const legs = [];
  for (const [lx, lz] of [[-0.25, 2.0], [0.25, 2.0], [-0.25, 3.2], [0.25, 3.2]]) {
    const l = new THREE.Mesh(partGeo(0.14, 0.8, 0.14, true), ox); l.position.set(lx, 0.82, lz); g.add(l); legs.push(l);
  }
  g.traverse(o => { if (o.isMesh) { o.castShadow = true; } });
  return { g, wheels, legs };
}

// ------------------------------------------------------------------ payung kerajaan
function makeUmbrella() {
  const g = new THREE.Group();
  const kuning = new THREE.MeshStandardMaterial({ color: '#f0c419', roughness: 0.6, side: THREE.DoubleSide });
  const canopy = new THREE.Mesh(new THREE.ConeGeometry(0.95, 0.45, 16, 1, true), kuning); canopy.position.y = 2.55; g.add(canopy);
  const fringe = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.95, 0.2, 16, 1, true), kuning); fringe.position.y = 2.25; g.add(fringe);
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 1.6, 6), new THREE.MeshStandardMaterial({ color: '#6a4a2a' }));
  pole.position.y = 1.75; g.add(pole);
  g.traverse(o => { if (o.isMesh) o.castShadow = true; });
  return g;
}

// ------------------------------------------------------------------ dunia hidup
export class Life {
  constructor({ scene, env, root, sultanGLTF, waterZ, load, quality }) {
    this.scene = scene; this.env = env; this.root = root; this.t = 0;
    this.camPos = new THREE.Vector3(0, 1e6, 0);
    const lite = quality === 'ringan';
    this.people = load ? new People({ scene, load, max: lite ? 16 : 40, radius: lite ? 90 : 150, near: lite ? 18 : 30, shadows: !lite }) : null;
    this.agents = [];
    this.load = load;
    this.group = new THREE.Group(); this.group.name = 'kehidupan'; scene.add(this.group);
    this.crowd = new Crowd(this.group, 420);
    this.ships = []; this.walkers = []; this.carts = []; this.trackers = {};
    const wz = waterZ;
    // ---- kapal
    const nodes = {};
    root.traverse(o => { if (/^Kapal_\d\d$/.test(o.name)) nodes[o.name] = o; });
    const sackGeo = new THREE.SphereGeometry(0.32, 8, 6); sackGeo.scale(1, 0.75, 1);
    const sackMat = new THREE.MeshStandardMaterial({ color: '#cbb68c', roughness: 0.95 });
    for (const r of env.routes || []) {
      const node = nodes[r.node];
      if (!node) continue;
      const path = new Path(r.pts, 2, wz);
      const sh = { node, path, r, s: 0, dir: 1, state: 'move', wait: 4, speed: r.speed, stopIdx: -1, label: r.label, kind: r.kind,
        pos: new THREE.Vector3(), yaw: 0, docks: [] };
      sh.yaw0 = null;
      for (const st of r.stops || []) {
        const dock = V3(st.dock[0], st.dock[1], 0.3), stack = V3(st.stack[0], st.stack[1], 0.05);
        const sacks = new THREE.InstancedMesh(sackGeo, sackMat, 40); sacks.count = 6; sacks.castShadow = true;
        const M = new THREE.Matrix4();
        for (let k = 0; k < 40; k++) {
          const row = Math.floor(k / 8), col = k % 8;
          M.makeTranslation(stack.x + (col % 4) * 0.62 - 0.9, stack.y + 0.25 + row * 0.42, stack.z + Math.floor(col / 4) * 0.62);
          sacks.setMatrixAt(k, M);
        }
        sacks.instanceMatrix.needsUpdate = true;
        this.group.add(sacks);
        const porters = [];
        for (let k = 0; k < st.porters; k++) {
          const p = this.crowd.add({ mode: 'stand', hat: 'caping', baju: pick(['#e8e2c8', '#f2efe6', '#c8a060']), pos: stack.clone().add(new THREE.Vector3(k * 0.8 - 0.8, 0, 1.5)) });
          if (p) { p.task = { k, leg: 'idle', t: rnd() * 3 }; porters.push(p); this.agent(p, 'kuli', { carry: 'WalkSack', stand: 'Idle', walk: 'Walk' }); }
        }
        sh.docks.push({ st, dock, stack, sacks, porters, count: 6 });
      }
      // mulai pada posisi acak di lintasan
      sh.s = rnd() * path.len * 0.8;
      this.ships.push(sh);
      this.trackers['kapal:' + r.node] = sh;
    }
    // ---- warga berjalan
    const walkPaths = (env.life.walk || []).map(w => new Path(w, 3));
    const nWalk = Math.min(170, walkPaths.length * 2);
    for (let k = 0; k < nWalk; k++) {
      const path = walkPaths[k % walkPaths.length];
      if (path.len < 20) continue;
      const u = rnd();
      const role = u < 0.28 ? ['warga-pria-1', 'Walk'] : u < 0.46 ? ['warga-pria-2', 'Walk'] : u < 0.62 ? ['warga-wanita-1', 'Walk'] : u < 0.74 ? ['warga-wanita-1', 'WalkBasket']
        : u < 0.82 ? ['santri', 'Walk'] : u < 0.92 ? ['petani', 'WalkHoe'] : ['pedagang-tionghoa', 'WalkPikul'];
      const p = this.crowd.add({ mode: 'walk', longKain: rnd() < 0.4, basket: role[1] === 'WalkBasket', hat: role[0] === 'petani' || role[0] === 'pedagang-tionghoa' ? 'caping' : undefined });
      if (!p) break;
      p.path = path; p.s = rnd() * path.len; p.dir = rnd() < 0.5 ? 1 : -1; p.speed = 0.95 + rnd() * 0.35; p.side = (rnd() < 0.5 ? -1 : 1) * (1.2 + rnd());
      if (p.basket) p.hat = 'none';
      this.walkers.push(p);
      this.agent(p, role[0], { walk: role[1], stand: 'Idle' });
    }
    // ---- pedagang dan pembeli di depan toko
    for (const m of env.life.market || []) {
      const u = rnd();
      const p = this.crowd.add({ mode: 'stand', basket: false, longKain: rnd() < 0.5 });
      if (!p) break;
      p.pos.set(m[0], 0.05, -m[1]); p.yaw = m[2] + Math.PI / 2; p.idle = true;
      if (u < 0.75) {
        // pedagang berdiri di tepi kaki lima menghadap jalan; pembeli tetap di jalan menghadap toko
        p.pos.x += Math.sin(p.yaw) * 1.9; p.pos.z += Math.cos(p.yaw) * 1.9; p.yaw += Math.PI;
        this.agent(p, u < 0.42 ? 'pedagang-melayu' : 'pedagang-tionghoa', { stand: 'Sell' });
      } else this.agent(p, u < 0.88 ? 'warga-wanita-1' : 'warga-pria-1', { stand: 'Idle' });
    }
    // ---- pelajar membaca di lapangan Masjid Azizi
    const L = env.life.lawn;
    if (L && L.length >= 8) {
      const c = [0, 1, 2, 3].map(k => new THREE.Vector3(L[k * 2], 0.06, -L[k * 2 + 1]));
      const lerpQ = (u, v) => new THREE.Vector3().copy(c[0]).lerp(c[1], u).lerp(new THREE.Vector3().copy(c[3]).lerp(c[2], u), v);
      for (let k = 0; k < 26; k++) {
        const u = 0.08 + rnd() * 0.84, v = 0.1 + rnd() * 0.8;
        if (Math.abs(u - 0.82) < 0.05 || Math.abs(v - 0.5) < 0.06) continue;
        const p = this.crowd.add({ mode: rnd() < 0.8 ? 'sit' : 'read', hat: 'songkok', baju: pick(['#ffffff', '#f2efe6', '#e8e2c8']), longKain: true });
        if (!p) break;
        p.pos.copy(lerpQ(u, v)); p.yaw = rnd() * 6.28; p.idle = true;
        this.agent(p, 'santri', { sit: 'SitRead', read: 'SitRead', walk: 'Walk' });
        if (k === 0) this.trackers.lapangan = { pos: p.pos.clone() };
      }
    }
    // ---- Sultan Abdul Aziz dan pembawa payung
    if (sultanGLTF && env.life.sultan) {
      const sp = new Path(env.life.sultan.concat(env.life.sultan.slice(0, 3)), 3);
      const sultan = skelClone(sultanGLTF.scene);
      sultan.traverse(o => { if (o.isMesh) { o.castShadow = true; o.frustumCulled = false; } });
      this.group.add(sultan);
      const mixer = new THREE.AnimationMixer(sultan);
      const clip = sultanGLTF.animations.find(a => a.name === 'Walk') || sultanGLTF.animations[0];
      if (clip) mixer.clipAction(clip).play();
      const bearer = this.crowd.add({ mode: 'umbrella', hat: 'songkok', baju: '#f0c419', kain: '#3a2a6a' });
      const guard = this.crowd.add({ mode: 'walk', hat: 'songkok', baju: '#2a2a2a', kain: '#f0c419' });
      if (bearer) { this.agent(bearer, 'pembawa-payung', { umbrella: 'WalkUmbrella' }); bearer.speed = 0.72; }
      if (guard) { this.agent(guard, 'pengawal', { walk: 'WalkSpear' }); guard.speed = 0.72; }
      const umb = makeUmbrella(); this.group.add(umb);
      this.sultan = { obj: sultan, mixer, path: sp, s: 0, bearer, guard, umb, pos: new THREE.Vector3(), label: 'Sultan Abdul Aziz' };
      this.trackers.sultan = this.sultan;
    }
    // ---- pedati kerbau di jalan raya
    this.beasts = [];
    const cartFiles = load ? Promise.all([load('tokoh/pedati.glb'), load('tokoh/kerbau.glb')]).catch(() => null) : Promise.resolve(null);
    for (const cflat of (env.life.carts || []).slice(0, 4)) {
      const path = new Path(cflat, 3);
      if (path.len < 80) continue;
      const g = new THREE.Group(); this.group.add(g);
      const driver = this.crowd.add({ mode: 'sit', hat: 'caping' });
      const c = { g, wheels: [], legs: [], path, s: rnd() * path.len, dir: rnd() < 0.5 ? 1 : -1, speed: 1.0, driver, pos: new THREE.Vector3(), label: 'Pedati kerbau' };
      if (driver) { driver.avPos = new THREE.Vector3(); this.agent(driver, 'petani', { sit: 'Drive' }); }
      this.carts.push(c);
      cartFiles.then(res => {
        if (!res) { const k = makeCart(); g.add(k.g); c.wheels = k.wheels; c.legs = k.legs; return; }
        const [pg, kg] = res;
        const ped = pg.scene.clone(true); ped.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
        g.add(ped);
        ped.traverse(o => { if (o.name === 'RodaKiri' || o.name === 'RodaKanan') c.wheels.push(o); });
        c.beast = this.makeBeast(kg, g, new THREE.Vector3(0, 0, 2.05));
      });
    }
    if (this.carts[0]) this.trackers.pedati = this.carts[0];
    // ---- petani menuntun kerbau tanpa gerobak
    this.leads = [];
    const longPaths = walkPaths.filter(w => w.len > 120).sort((a, b) => b.len - a.len).slice(0, 3);
    for (const path of longPaths) {
      const p = this.crowd.add({ mode: 'walk', hat: 'caping' });
      if (!p) break;
      p.path = path; p.s = 20 + rnd() * (path.len - 40); p.dir = rnd() < 0.5 ? 1 : -1; p.speed = 0.85; p.side = 1.6;
      this.agent(p, 'petani', { walk: 'WalkLead' });
      this.walkers.push(p);
      const L = { p, beast: null, pos: new THREE.Vector3(), rope: null };
      this.leads.push(L);
      cartFiles.then(res => {
        if (!res) return;
        L.beast = this.makeBeast(res[1], this.group, null);
        const geo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]);
        L.rope = new THREE.Line(geo, new THREE.LineBasicMaterial({ color: '#5a4630' })); L.rope.frustumCulled = false; this.group.add(L.rope);
      });
    }
    if (this.leads[0]) this.trackers.kerbau = this.leads[0].p;
    this.crowd.people.forEach(p => this.crowd.pose(p));
    this.crowd.flush();
  }

  agent(p, tok, clips) {
    if (!p) return;
    p.tok = tok; p.clips = clips;
    p.clip = () => p.clips[p.mode] || p.clips.walk || p.clips.stand || 'Idle';
    this.agents.push(p);
  }

  makeBeast(kg, parent, offset) {
    const o = skelClone(kg.scene);
    o.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; } });
    if (offset) o.position.copy(offset);
    parent.add(o);
    const mixer = new THREE.AnimationMixer(o);
    const walk = kg.animations.find(a => a.name === 'Walk'), idle = kg.animations.find(a => a.name === 'Idle');
    const aw = mixer.clipAction(walk); aw.play(); aw.time = Math.random();
    let head = null; o.traverse(b => { if (b.isBone && b.name === 'Head') head = b; });
    return { o, mixer, aw, ai: idle ? mixer.clipAction(idle) : null, head };
  }

  shipLabels() {
    const out = this.ships.filter(s => s.label).map(s => ({ text: s.label, obj: s, dz: 9 }));
    if (this.sultan) out.push({ text: 'Sultan Abdul Aziz', obj: this.sultan, dz: 3.2 });
    return out;
  }

  update(dt) {
    this.t += dt;
    const tmp = new THREE.Vector3(), dir = new THREE.Vector3();
    // ---- kapal
    for (const sh of this.ships) {
      const P = sh.path;
      if (sh.state === 'wait') {
        sh.wait -= dt;
        if (sh.wait <= 0) sh.state = 'move';
      } else {
        // perlambat dekat titik henti dan ujung
        let target = sh.dir > 0 ? P.len : 0, stopHere = null;
        for (const d of sh.docks) {
          const ss = d.st.s;
          if (sh.dir > 0 ? (ss > sh.s + 0.5 && ss < target) : (ss < sh.s - 0.5 && ss > target)) { target = ss; stopHere = d; }
        }
        const dist = Math.abs(target - sh.s);
        const v = sh.speed * Math.min(1, 0.25 + dist / 25);
        const step = Math.min(dist, v * dt);
        sh.s += step * sh.dir;
        if (dist - step < 0.05) {
          if (stopHere && sh.lastStop !== stopHere) { sh.state = 'wait'; sh.wait = stopHere.st.wait; sh.lastStop = stopHere; }
          else if (target === 0 || target === P.len) { sh.dir *= -1; sh.state = 'wait'; sh.wait = 6; sh.lastStop = null; }
        }
      }
      P.at(sh.s, sh.pos, dir);
      let yaw = Math.atan2(-dir.z, dir.x);   // sudut dari +x ke arah gerak (bidang x/-z)
      if (sh.dir < 0) yaw += Math.PI;
      if (sh.yaw0 === null) sh.yaw0 = yaw;
      let dy = yaw - sh.yaw0; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
      sh.yaw0 += dy * Math.min(1, dt * 0.8);
      sh.node.position.set(sh.pos.x, P.p[0].y + Math.sin(this.t * 1.3 + sh.s) * 0.04, sh.pos.z);
      sh.node.quaternion.setFromEuler(new THREE.Euler(Math.sin(this.t * 0.9 + sh.s * 0.3) * 0.015, sh.yaw0, 0, 'YXZ'));
    }
    // ---- kuli angkut
    for (const sh of this.ships) for (const d of sh.docks) {
      const docked = sh.state === 'wait' && sh.lastStop === d;
      for (const p of d.porters) {
        const T = p.task;
        const home = tmp.copy(d.stack).add(new THREE.Vector3(T.k * 0.9 - 0.9, 0, 1.4));
        if (!docked) {
          if (T.leg !== 'idle') { T.leg = 'back'; }
          if (T.leg === 'back' || T.leg === 'go') { if (this.walkTo(p, home, 1.3, dt)) T.leg = 'idle'; }
          else { p.mode = 'stand'; }
          continue;
        }
        if (T.leg === 'idle' || T.leg === 'back') { T.leg = 'go'; }
        if (T.leg === 'go') { if (this.walkTo(p, d.dock.clone().add(new THREE.Vector3(T.k * 0.7 - 0.7, 0, 0)), 1.4, dt)) { T.leg = 'load'; T.t = 1.2; } }
        else if (T.leg === 'load') { p.mode = 'stand'; T.t -= dt; if (T.t <= 0) T.leg = 'carry'; }
        else if (T.leg === 'carry') { p.mode = 'carry'; if (this.walkTo(p, d.stack.clone().add(new THREE.Vector3(T.k * 0.5, 0, 0.9)), 1.1, dt, true)) { T.leg = 'drop'; T.t = 0.8; d.count = Math.min(40, d.count + 1); d.sacks.count = d.count; } }
        else if (T.leg === 'drop') { p.mode = 'stand'; T.t -= dt; if (T.t <= 0) T.leg = 'go'; }
      }
      if (!docked && d.count > 6) { d.drain = (d.drain || 0) + dt; if (d.drain > 6) { d.drain = 0; d.count--; d.sacks.count = d.count; } }
    }
    // ---- warga
    for (const p of this.walkers) {
      p.s += p.dir * p.speed * dt;
      if (p.s > p.path.len) { p.s = p.path.len; p.dir = -1; }
      if (p.s < 0) { p.s = 0; p.dir = 1; }
      p.path.at(p.s, p.pos, dir);
      if (p.dir < 0) dir.negate();
      p.pos.x += -dir.z * p.side; p.pos.z += dir.x * p.side;
      p.pos.y += 0.06;
      p.yaw = Math.atan2(dir.x, dir.z);
      p.phase += dt * p.speed * 5.2;
    }
    // ---- Sultan
    const S = this.sultan;
    if (S) {
      const v = 0.72;
      S.s = (S.s + v * dt) % (S.path.len - 0.01);
      S.path.at(S.s, S.pos, dir);
      S.obj.position.set(S.pos.x, S.pos.y + 0.06, S.pos.z);
      S.obj.rotation.y = Math.atan2(dir.x, dir.z);
      S.mixer.update(dt);
      const back = tmp.copy(dir).multiplyScalar(-0.85);
      if (S.bearer) {
        S.bearer.pos.copy(S.pos).add(back).add(new THREE.Vector3(dir.z * 0.35, 0.06, -dir.x * 0.35));
        S.bearer.yaw = S.obj.rotation.y; S.bearer.phase += dt * 4.2;
        S.umb.position.set(S.pos.x - dir.x * 0.42, S.pos.y, S.pos.z - dir.z * 0.42);
      }
      if (S.guard) {
        S.guard.pos.copy(S.pos).addScaledVector(dir, -2.4).add(new THREE.Vector3(-dir.z * 0.5, 0.06, dir.x * 0.5));
        S.guard.yaw = S.obj.rotation.y; S.guard.phase += dt * 4.2;
      }
    }
    // ---- pedati
    for (const c of this.carts) {
      c.s += c.dir * c.speed * dt;
      if (c.s > c.path.len) { c.s = c.path.len; c.dir = -1; }
      if (c.s < 0) { c.s = 0; c.dir = 1; }
      c.path.at(c.s, c.pos, dir);
      if (c.dir < 0) dir.negate();
      c.pos.x += -dir.z * 2.0; c.pos.z += dir.x * 2.0;
      c.g.position.set(c.pos.x, c.pos.y + 0.05, c.pos.z);
      c.g.rotation.y = Math.atan2(dir.x, dir.z);
      for (const w of c.wheels) w.rotation.x += c.speed * dt / 0.7;
      c.legs.forEach((l, k) => { l.rotation.x = Math.sin(this.t * 4 + k * Math.PI / 2) * 0.35; });
      if (c.beast) { c.beast.aw.timeScale = c.speed / 0.95; c.beast.mixer.update(dt); }
      if (c.driver) {
        const fw = tmp.copy(dir).multiplyScalar(0.62);
        c.driver.pos.copy(c.pos).add(fw); c.driver.pos.y += 0.9; c.driver.yaw = c.g.rotation.y;
        c.driver.avPos.copy(c.pos).add(fw); c.driver.avPos.y += 0.53;
      }
    }
    // ---- petani menuntun kerbau
    for (const L of this.leads) {
      const p = L.p;
      if (!L.beast) continue;
      const sb = THREE.MathUtils.clamp(p.s - p.dir * 2.7, 0, p.path.len);
      p.path.at(sb, L.pos, dir);
      if (p.dir < 0) dir.negate();
      L.pos.x += -dir.z * (p.side - 0.9); L.pos.z += dir.x * (p.side - 0.9); L.pos.y += 0.04;
      const b = L.beast;
      b.o.position.copy(L.pos); b.o.rotation.y = Math.atan2(dir.x, dir.z);
      b.aw.timeScale = p.speed / 0.95; b.mixer.update(dt);
      if (L.rope && b.head) {
        const arr = L.rope.geometry.attributes.position;
        const hand = tmp.copy(p.pos).add(new THREE.Vector3(0, 0.95, 0));
        if (p.av) { p.av.obj.traverse(o => { if (o.isBone && o.name === 'RightHand') o.getWorldPosition(hand); }); }
        const nose = new THREE.Vector3(0, -0.25, 0.3); b.head.localToWorld(nose);
        arr.setXYZ(0, hand.x, hand.y, hand.z); arr.setXYZ(1, nose.x, nose.y, nose.z); arr.needsUpdate = true;
      }
    }
    // ---- tokoh rinci di dekat kamera
    if (this.people) {
      this.people.update(dt, this.agents, this.camPos);
      if (S && S.umb) S.umb.visible = !(S.bearer && S.bearer.av);
    }
    // ---- pose orang diam
    for (const p of this.crowd.people) {
      if (p.idle) p.phase += dt * 0.8;
      this.crowd.pose(p);
    }
    this.crowd.flush();
  }

  walkTo(p, target, speed, dt, carry) {
    const d = new THREE.Vector3(target.x - p.pos.x, 0, target.z - p.pos.z);
    const L = d.length();
    p.mode = carry ? 'carry' : 'walk';
    if (L < 0.15) return true;
    d.multiplyScalar(1 / L);
    const step = Math.min(L, speed * dt);
    p.pos.x += d.x * step; p.pos.z += d.z * step; p.pos.y = target.y;
    p.yaw = Math.atan2(d.x, d.z);
    p.phase += dt * speed * 5.2;
    return false;
  }

  focus(key) {
    if (key === 'perahu') return this.ships.find(s => s.kind === 'perahu' && s.docks.length);
    if (key === 'sultan') return this.sultan;
    if (key === 'lapangan') return this.trackers.lapangan && { pos: this.trackers.lapangan.pos, viewDist: 16 };
    if (key === 'bongkar') { const s = this.ships.find(s => s.kind === 'tongkang' && s.docks.length); return s ? { pos: s.docks[0].dock, viewDist: 22 } : null; }
    if (key === 'pasar') {
      const m = this.agents.find(a => a.tok && a.tok.startsWith('pedagang') && a.idle);
      if (!m) return null;
      // pandang dari jalan di depan toko, setinggi orang dewasa
      const f = new THREE.Vector3(Math.sin(m.yaw), 0, Math.cos(m.yaw));
      const side = new THREE.Vector3(f.z, 0, -f.x);
      return { pos: m.pos.clone().add(new THREE.Vector3(0, 1.1, 0)), view: f.multiplyScalar(8.5).add(side.multiplyScalar(3.5)).add(new THREE.Vector3(0, 2.2, 0)) };
    }
    if (key === 'pedati') { const c = this.carts[0]; if (c) c.followDist = 16; return c; }
    if (key === 'kerbau') { const l = this.leads[0]; if (l) l.p.followDist = 11; return l && l.p; }
    return null;
  }
}
