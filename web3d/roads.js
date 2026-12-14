import { BufferGeometry, Float32BufferAttribute, Vector3 } from 'three';

// Skala kuantisasi tiap mesh berbeda. Gunakan koordinat sesudah dekode glTF.
const CELL = 20;
const CLEARANCE = 0.05;
const cross = (a, b, p) => (b.x - a.x) * (p.z - a.z) - (b.z - a.z) * (p.x - a.x);

function points(mesh) {
  mesh.updateMatrix();
  const p = mesh.geometry.attributes.position;
  return Array.from({ length: p.count }, (_, i) =>
    new Vector3().fromBufferAttribute(p, i).applyMatrix4(mesh.matrix));
}

// Pangkas poligon terhadap sisi segitiga medan di bidang XZ (Sutherland–Hodgman).
function clip(poly, a, b, sign) {
  const result = [];
  let p = poly[poly.length - 1], d = sign * cross(a, b, p);
  for (const q of poly) {
    const e = sign * cross(a, b, q);
    if ((d < 0) !== (e < 0)) {
      const t = d / (d - e);
      result.push({ x: p.x + t * (q.x - p.x), z: p.z + t * (q.z - p.z) });
    }
    if (e >= 0) result.push(q);
    p = q; d = e;
  }
  return result;
}

function cells(a, b, c, visit) {
  const x0 = Math.floor(Math.min(a.x, b.x, c.x) / CELL);
  const x1 = Math.floor(Math.max(a.x, b.x, c.x) / CELL);
  const z0 = Math.floor(Math.min(a.z, b.z, c.z) / CELL);
  const z1 = Math.floor(Math.max(a.z, b.z, c.z) / CELL);
  for (let x = x0; x <= x1; x++) {
    for (let z = z0; z <= z1; z++) visit(x * 65536 + z);
  }
}

function triangle(a, b, c) {
  return { a, b, c, area: cross(a, b, c), last: -1,
    x0: Math.min(a.x, b.x, c.x), x1: Math.max(a.x, b.x, c.x),
    z0: Math.min(a.z, b.z, c.z), z1: Math.max(a.z, b.z, c.z) };
}

function add(grid, t) {
  cells(t.a, t.b, t.c, key => {
    if (!grid.has(key)) grid.set(key, []);
    grid.get(key).push(t);
  });
}

function neighbors(grid, face, id) {
  const result = [];
  cells(face.a, face.b, face.c, key => {
    for (const t of grid.get(key) || []) {
      if (t.last === id || t.x1 <= face.x0 || t.x0 >= face.x1 ||
          t.z1 <= face.z0 || t.z0 >= face.z1) continue;
      t.last = id;
      result.push(t);
    }
  });
  return result;
}

// Di simpang, pertahankan satu permukaan saja. Tiap sisi memotong bagian
// luar yang bisa langsung dipakai. Bagian di dalam ketiga sisi sudah tertutup.
function subtract(poly, { a, b, c, area }) {
  const sign = Math.sign(area);
  const edges = [[a, b], [b, c], [c, a]];
  for (const [p, q] of edges) {
    if (poly.every(v => sign * cross(p, q, v) <= 1e-9)) return [poly];
  }
  const outside = [];
  let inside = poly;
  for (const [p, q] of edges) {
    const piece = clip(inside, p, q, -sign);
    if (piece.length >= 3) outside.push(piece);
    inside = clip(inside, p, q, sign);
    if (inside.length < 3) return [poly];
  }
  return outside;
}

// Dijalankan sekali saat env-base dimuat. Kedua mesh sejajar dalam induk yang sama.
export function conformRoads(root) {
  const land = root.getObjectByName('Medan'), road = root.getObjectByName('Jalan_laterite');
  if (!land?.geometry?.index || !road?.geometry?.index || land.parent !== road.parent ||
      road.userData.conformed) return;

  const ground = points(land), source = points(road);
  // Dataran pusat dirancang pada y=0. Kuantisasi medan 7,2 km menggeser
  // dataran itu dari kaki bangunan dan pejalan kaki. Pulihkan datum lokal.
  const levels = new Map();
  let base = 0, best = 0;
  for (const p of ground) {
    if (Math.abs(p.x) > 400 || Math.abs(p.z) > 400 || Math.abs(p.y) > 0.2) continue;
    const count = (levels.get(p.y) || 0) + 1;
    levels.set(p.y, count);
    if (count > best) { base = p.y; best = count; }
  }
  for (const p of ground) p.y -= base;

  const grid = new Map(), faces = land.geometry.index.array;
  for (let i = 0; i < faces.length; i += 3) {
    const a = ground[faces[i]], b = ground[faces[i + 1]], c = ground[faces[i + 2]];
    const t = triangle(a, b, c);
    if (Math.abs(t.area) > 1e-9) add(grid, t);
  }

  const xyz = [], uv = [], indices = [], vertices = new Map();
  function vertex(p, h) {
    // Simpul di tepi bersama harus identik, termasuk pada sambungan antarsegmen.
    const x = Math.fround(p.x), z = Math.fround(p.z);
    const key = Math.round(x * 10000) * 1e8 + Math.round(z * 10000);
    const found = vertices.get(key);
    if (found !== undefined) return found;
    const i = xyz.length / 3;
    vertices.set(key, i);
    xyz.push(x, h + CLEARANCE, z);
    uv.push(x / 3, 1 + z / 3);
    return i;
  }
  function emit(poly, tri) {
    const { a, b, c, area } = tri;
    function index(p) {
      const h = a.y + ((b.y - a.y) * cross(c, a, p) + (c.y - a.y) * cross(a, b, p)) / area;
      return vertex(p, h);
    }
    const start = index(poly[0]);
    for (let j = 2; j < poly.length; j++) {
      const p = index(poly[j - 1]), q = index(poly[j]);
      const size = cross(poly[0], poly[j - 1], poly[j]);
      if (Math.abs(size) < 1e-8 || start === p || start === q || p === q) continue;
      if (size < 0) indices.push(start, p, q);
      else indices.push(start, q, p);
    }
  }
  const strips = road.geometry.index.array, covered = new Map();
  for (let i = 0; i < strips.length; i += 3) {
    const p = source[strips[i]], q = source[strips[i + 1]], r = source[strips[i + 2]];
    const face = triangle(p, q, r);
    if (Math.abs(face.area) < 1e-9) continue;
    const nearby = neighbors(grid, face, i);
    if (!nearby.length) continue;
    let parts = [[p, q, r]];
    for (const other of neighbors(covered, face, i)) {
      parts = parts.flatMap(poly => subtract(poly, other));
      if (!parts.length) break;
    }
    add(covered, face);
    const h = nearby[0].a.y;
    if (nearby.every(t => t.a.y === h && t.b.y === h && t.c.y === h)) {
      for (const part of parts) emit(part, nearby[0]);
      continue;
    }
    // Pada lereng, ketiga sudut saja tidak cukup. Potong di setiap lipatan medan.
    for (const part of parts) {
      for (const t of nearby) {
        const { a, b, c, area } = t, sign = Math.sign(area);
        let poly = clip(part, a, b, sign);
        if (poly.length >= 3) poly = clip(poly, b, c, sign);
        if (poly.length >= 3) poly = clip(poly, c, a, sign);
        if (poly.length >= 3) emit(poly, t);
      }
    }
  }
  if (!indices.length) return;

  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(xyz, 3));
  geometry.setAttribute('uv', new Float32BufferAttribute(uv, 2));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  geometry.computeBoundingSphere();
  land.position.y -= base;
  land.updateMatrix();
  road.geometry = geometry;
  road.position.set(0, 0, 0);
  road.quaternion.identity();
  road.scale.setScalar(1);
  road.updateMatrix();
  road.userData.conformed = true;
}
