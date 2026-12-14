// Tokoh rinci (MakeHuman CC0 + pakaian prosedural) yang menggantikan sosok sederhana saat kamera mendekat.
// Setiap tokoh berkerangka 21 tulang dengan klip: Walk, Idle, Sell, SitRead, WalkSack, WalkBasket, WalkHoe,
// WalkLead, WalkPikul, WalkUmbrella, WalkSpear, Drive. Benda bawaan (Prop_*) hanya tampil pada klipnya.
import * as THREE from 'three';
import { clone as skelClone } from 'three/addons/utils/SkeletonUtils.js';

const PROP = { SitRead: 'Prop_kitab', WalkSack: 'Prop_karung', WalkBasket: 'Prop_bakul', WalkHoe: 'Prop_cangkul',
  WalkPikul: 'Prop_pikulan', WalkUmbrella: 'Prop_payung', WalkSpear: 'Prop_tombak' };

export class People {
  constructor({ scene, load, base = 'tokoh/', max = 40, radius = 150, near = 30, shadows = true }) {
    this.scene = scene; this.load = load; this.base = base;
    this.max = max; this.radius = radius; this.near = near; this.shadows = shadows;
    this.lib = new Map();      // kunci "id|lod" -> {gltf, speeds} atau null saat dimuat
    this.free = new Map();     // kunci -> daftar avatar bebas
    this.active = new Set(); this.t = 0; this.scanT = 0;
    this.group = new THREE.Group(); this.group.name = 'tokoh-rinci'; scene.add(this.group);
    this._v = new THREE.Vector3();
  }
  get(id, lod) {
    const k = id + '|' + lod;
    if (!this.lib.has(k)) {
      this.lib.set(k, null);
      this.load(this.base + id + (lod ? '-lod1' : '') + '.glb').then(g => {
        const ex = (g.parser && g.parser.json.asset.extras) || {};
        g.scene.traverse(o => { if (o.isMesh) { o.frustumCulled = false; if (o.material && o.material.map) o.material.map.anisotropy = 4; } });
        this.lib.set(k, { gltf: g, speeds: ex.kecepatan || {} });
      }).catch(() => this.lib.set(k, { failed: true }));
    }
    const v = this.lib.get(k);
    return v && !v.failed ? v : null;
  }
  acquire(id, lod) {
    const k = id + '|' + lod;
    const fl = this.free.get(k);
    if (fl && fl.length) { const a = fl.pop(); a.obj.visible = true; return a; }
    const L = this.get(id, lod);
    if (!L) return null;
    const obj = skelClone(L.gltf.scene);
    const props = {};
    obj.traverse(o => {
      if (o.isMesh) {
        o.castShadow = this.shadows && lod === 0; o.receiveShadow = true;
        const nm = (/^Prop_[a-z]+/.exec(o.name) || (o.parent && /^Prop_[a-z]+/.exec(o.parent.name)) || [null])[0];
        const m = nm;
        if (m) { (props[m] = props[m] || []).push(o); o.visible = false; }
      }
    });
    const mixer = new THREE.AnimationMixer(obj);
    const clips = {};
    for (const c of L.gltf.animations) clips[c.name] = c;
    const a = { key: k, id, lod, obj, mixer, clips, actions: {}, cur: null, props, speeds: L.speeds };
    this.group.add(obj);
    return a;
  }
  release(a) {
    a.obj.visible = false;
    if (a.cur) { a.actions[a.cur].stop(); a.cur = null; }
    if (!this.free.has(a.key)) this.free.set(a.key, []);
    this.free.get(a.key).push(a);
  }
  play(a, name, speed) {
    if (!a.clips[name]) name = a.clips.Walk && /^Walk/.test(name) ? 'Walk' : (a.clips.Idle ? 'Idle' : Object.keys(a.clips)[0]);
    if (a.cur !== name) {
      const act = a.actions[name] || (a.actions[name] = a.mixer.clipAction(a.clips[name]));
      if (a.cur) a.actions[a.cur].fadeOut(0.25);
      act.reset().fadeIn(a.cur ? 0.25 : 0).play();
      if (!a.cur) act.time = Math.random() * a.clips[name].duration;
      for (const [p, ms] of Object.entries(a.props)) { const on = PROP[name] === p; ms.forEach(m => { m.visible = on; }); }
      a.cur = name;
    }
    const v0 = a.speeds[name];
    a.actions[name].timeScale = v0 && speed ? THREE.MathUtils.clamp(speed / v0, 0.6, 1.6) : 1;
  }
  // agents: {pos, yaw, tok, clip(), speed, av, pin}
  update(dt, agents, camPos) {
    this.t += dt; this.scanT -= dt;
    if (this.scanT <= 0) {
      this.scanT = 0.3;
      const R2 = this.radius * this.radius, keep2 = (this.radius * 1.15) ** 2;
      const cand = [];
      for (const g of agents) {
        if (!g.tok) continue;
        const d2 = g.pos.distanceToSquared(camPos);
        g._d2 = d2;
        if (g.pin || d2 < (g.av ? keep2 : R2)) cand.push(g);
        else if (g.av) { this.release(g.av); g.av = null; }
      }
      cand.sort((a, b) => (b.pin ? 1e12 : 0) - (a.pin ? 1e12 : 0) || a._d2 - b._d2);
      cand.forEach((g, i) => {
        const want = i < this.max;
        const lod = g._d2 < this.near * this.near ? 0 : 1;
        if (!want) { if (g.av) { this.release(g.av); g.av = null; } return; }
        if (g.av && g.av.lod !== lod) {
          const n = (lod === 0 && this.get(g.tok, 0)) || lod === 1 ? this.acquire(g.tok, lod) : null;
          if (n) { const t = g.av.cur && g.av.actions[g.av.cur] ? g.av.actions[g.av.cur].time : 0; this.release(g.av); g.av = n; g._t = t; }
        } else if (!g.av) {
          g.av = this.acquire(g.tok, lod) || (lod === 0 ? this.acquire(g.tok, 1) : null);
          if (lod === 0) this.get(g.tok, 0);
        }
      });
    }
    for (const g of agents) {
      const a = g.av; if (!a) continue;
      a.obj.position.copy(g.avPos || g.pos);
      a.obj.rotation.y = g.yaw;
      this.play(a, g.clip(), g.speed);
      if (g._t !== undefined) { a.actions[a.cur].time = g._t; g._t = undefined; }
      a.mixer.update(dt);
    }
  }
}
