"""Pakaian prosedural yang dipasang pada tubuh MakeHuman: cangkang dari permukaan tubuh dan tabung kain (sarung)."""
import numpy as np, mh
from scipy.spatial import cKDTree, ConvexHull
from body import tri_normals

def body_topo(b):
    B = mh.base()
    faces = [B['f'][i] for i in b.bodyf]
    return faces

def weights_of(b, vids):
    return b.W[vids]

def laplacian(P, nbr, fixed=None, it=3, lam=0.5):
    P = P.copy()
    for _ in range(it):
        avg = np.array([P[n].mean(0) if len(n) else P[i] for i, n in enumerate(nbr)])
        Q = P + lam * (avg - P)
        if fixed is not None: Q[fixed] = P[fixed]
        P = Q
    return P

def shell(b, pick, offset, smooth=4, cyl_axis=None, push_min=0.006, name='kain'):
    """pick(V, W) -> bool per verteks tubuh terpilih (wajah diambil jika semua sudut terpilih).
    offset: float atau fungsi (pos)->meter. Kembalikan dict geometri + bobot + vids (verteks tubuh tertutup)."""
    faces = body_topo(b)
    V = b.V; N = b.N
    sel = pick(V, b.W)
    F = [f for f in faces if all(sel[v] for v in f)]
    vids = np.unique(np.concatenate(F))
    remap = -np.ones(len(V), int); remap[vids] = np.arange(len(vids))
    tri = []
    for f in F:
        r = [remap[v] for v in f]
        tri.append(r[:3])
        if len(r) == 4: tri.append([r[0], r[2], r[3]])
    tri = np.array(tri)
    P = V[vids].copy(); n = N[vids]
    off = offset(P) if callable(offset) else np.full(len(P), offset)
    P = P + n * off[:, None]
    # tetangga
    nbr = [set() for _ in range(len(P))]
    for t in tri:
        for a in range(3):
            nbr[t[a]].update((t[(a + 1) % 3], t[(a + 2) % 3]))
    nbr = [np.array(sorted(s)) for s in nbr]
    # tepi (lubang): sisi yang hanya dimiliki satu segitiga
    from collections import Counter
    ec = Counter()
    for t in tri:
        for a in range(3): ec[tuple(sorted((t[a], t[(a + 1) % 3])))] += 1
    bnd = np.unique(np.array([e for e, c in ec.items() if c == 1]).reshape(-1)) if ec else np.array([], int)
    if smooth:
        tree = cKDTree(V[b.bv])
        for _ in range(smooth):
            P = laplacian(P, nbr, it=1, lam=0.6)
            d, i = tree.query(P)
            bi = b.bv[i]
            # dorong keluar bila terlalu dekat dengan kulit
            v = P - V[bi]; dn = np.einsum('ij,ij->i', v, N[bi])
            low = dn < push_min
            P[low] += N[bi][low] * (push_min - dn[low])[:, None]
    idx = tri.reshape(-1)
    return dict(pos=P, idx=idx, vids=vids, bnd=bnd, tri=tri, W=b.W[vids])

def covered(b, g, keep_ring=2):
    """verteks tubuh tertutup pakaian (kecuali cincin di dekat tepi agar tidak ada celah)"""
    hid = np.zeros(len(b.V), bool); hid[g['vids']] = True
    ring = set(g['vids'][g['bnd']])
    faces = body_topo(b)
    for _ in range(keep_ring):
        new = set(ring)
        for f in faces:
            if any(v in ring for v in f): new.update(f)
        ring = new
    hid[list(ring)] = False
    return hid

def cyl_uv(P, axis_pt, axis_dir, scale=1.0):
    d = axis_dir / np.linalg.norm(axis_dir)
    ref = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    e1 = ref - d * np.dot(ref, d); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
    q = P - axis_pt
    h = q @ d; a = np.arctan2(q @ e2, q @ e1)
    r = np.sqrt((q @ e1) ** 2 + (q @ e2) ** 2).mean()
    return np.c_[(a / (2 * np.pi) + 0.5) * 2 * np.pi * r * scale, h * scale]

def tube(b, y_top, y_bot, rings=26, seg=72, pad=0.035, flare=0.02, taper=0.9, folds=0.006, fold_n=14, tuck=0.0, front_bulge=0.0, outside=None, outside_pad=0.012):
    """Tabung kain dari pinggang ke bawah (sarung, kain, rok baju kurung)."""
    V = b.V; W = b.W
    bv = b.bv
    # verteks tubuh: badan bawah dan kaki saja (bukan tangan/lengan)
    arm = W[bv][:, [mh.BONES.index(k) for k in mh.BONES if 'Arm' in k or 'Hand' in k or 'Shoulder' in k]].sum(1) > 0.05
    cand = bv[~arm]
    Pc = V[cand]
    cx = 0.0; cz = np.median(Pc[(Pc[:, 1] < y_top) & (Pc[:, 1] > y_top - 0.15), 2]) if True else 0.0
    ths = np.linspace(-np.pi, np.pi, seg, endpoint=False)
    def radius_at(y, band=0.02):
        m = np.abs(Pc[:, 1] - y) < band
        Q = Pc[m][:, [0, 2]] - [cx, cz]
        if len(Q) < 6: return None
        h = ConvexHull(Q); H = Q[h.vertices]
        # radius hull pada setiap sudut (perpotongan sinar dengan poligon)
        r = np.zeros(seg)
        for k, t in enumerate(ths):
            d = np.array([np.sin(t), np.cos(t)])  # t=0 menghadap depan (+z)
            best = 0.0
            for i in range(len(H)):
                a, c = H[i], H[(i + 1) % len(H)]
                e = c - a; M = np.array([[d[0], -e[0]], [d[1], -e[1]]])
                if abs(np.linalg.det(M)) < 1e-9: continue
                s, u = np.linalg.solve(M, a)
                if s > 0 and 0 <= u <= 1: best = max(best, s)
            r[k] = best
        return r
    ys = np.linspace(y_top, y_bot, rings)
    # profil: radius maksimum dari pinggang ke panggul, lalu jatuh lurus dengan sedikit mengecil ke bawah
    R = []
    rmax = None
    for j, y in enumerate(ys):
        r = radius_at(y)
        if r is None: r = R[-1] if R else np.full(seg, 0.15)
        f = j / (rings - 1)
        if rmax is None: rmax = r.copy()
        rmax = np.maximum(rmax, r)
        hang = rmax * (1 - (1 - taper) * max(0.0, (f - 0.25) / 0.75))
        R.append(np.maximum(r + pad * (0.4 + 0.6 * min(1, f * 3)), hang + pad) + flare * f)
    R = np.array(R)
    if outside is not None:   # tetap di luar tabung lain (mis. baju di atas sarung)
        for j, y in enumerate(ys):
            k = np.argmin(np.abs(outside['ys'] - y))
            if outside['ys'].min() - 0.01 <= y <= outside['ys'].max() + 0.01:
                R[j] = np.maximum(R[j], outside['R'][k] + outside_pad)
    # lipatan jatuh: gelombang yang makin besar ke bawah
    fl = np.sin(ths[None, :] * fold_n + 0.7 * np.sin(ths[None, :] * 3)) * folds * np.linspace(0.2, 1, rings)[:, None]
    R = R + fl
    if front_bulge:
        R += front_bulge * np.exp(-(ths[None, :] / 0.35) ** 2) * np.exp(-((ys[:, None] - y_top) / 0.06) ** 2)
    pos = np.zeros((rings, seg, 3))
    pos[:, :, 0] = cx + R * np.sin(ths)[None, :]
    pos[:, :, 2] = cz + R * np.cos(ths)[None, :]
    pos[:, :, 1] = ys[:, None]
    # tambahkan satu kolom penutup jahitan agar UV kontinu
    pos = np.concatenate([pos, pos[:, :1]], 1)
    P = pos.reshape(-1, 3)
    cols = seg + 1
    tri = []
    for j in range(rings - 1):
        for i in range(seg):
            a = j * cols + i; c = a + 1; d = a + cols; e = d + 1
            tri += [[a, d, c], [c, d, e]]
    tri = np.array(tri)
    circ = 2 * np.pi * R.mean()
    u = np.tile(np.linspace(0, 1, cols), rings) * circ
    v = np.repeat((y_top - ys), cols)
    uv = np.c_[u, v]
    # bobot: verteks tubuh terdekat (sebidang tinggi), dicampur dengan Hips di bagian atas
    tree = cKDTree(Pc * [1, 3, 1])
    d, i = tree.query(P * [1, 3, 1], k=6)
    Wt = W[cand[i]].mean(1)
    f = np.repeat(np.linspace(0, 1, rings), cols)
    hips = np.zeros_like(Wt); hips[:, mh.BONES.index('Hips')] = 1
    blend = np.clip(1 - f * 1.6, 0, 1) ** 1.2
    Wt = Wt * (1 - blend[:, None]) + hips * blend[:, None]
    # di bawah selangkangan: sisi kiri ikut kaki kiri, sisi kanan ikut kaki kanan (melunakkan peralihan tengah)
    return dict(pos=P, idx=tri.reshape(-1), uv=uv, W=Wt, rings=rings, cols=cols, ys=ys, R=R)

def solidify(g, th=0.004):
    """tambah tebal pada tepi terbuka dengan lipatan ke dalam (hem) agar kain tidak tampak setipis kertas"""
    return g

def finalize(b, g, uv=None):
    P = g['pos']; idx = g['idx']
    J, Wt = b.top4(g['W'])
    return dict(pos=P, nrm=tri_normals(P, idx), uv=uv if uv is not None else g.get('uv'), idx=idx, joints=J, weights=Wt)

def loops(tri):
    """daftar lingkar tepi (urutan indeks verteks)"""
    from collections import Counter, defaultdict
    ec = Counter(); dire = {}
    for t in tri:
        for a in range(3):
            e = (t[a], t[(a + 1) % 3]); k = tuple(sorted(e)); ec[k] += 1; dire[k] = e
    nxt = {}
    for k, c in ec.items():
        if c == 1: a, b_ = dire[k]; nxt[a] = b_
    out = []; seen = set()
    for s in list(nxt):
        if s in seen: continue
        L = [s]; seen.add(s); v = nxt.get(s)
        while v is not None and v not in seen:
            L.append(v); seen.add(v); v = nxt.get(v)
        if len(L) > 4: out.append(np.array(L))
    return out

def band(P, W, loop, up, inward, center, height, rows=3, out_bulge=0.0):
    """pita (kerah/manset) dari sebuah lingkar tepi; up/inward/center dalam meter"""
    L = P[loop]
    # haluskan lingkar
    for _ in range(4): L = 0.5 * L + 0.25 * (np.roll(L, 1, 0) + np.roll(L, -1, 0))
    n = len(loop); pos = []; ww = []
    for r in range(rows + 1):
        f = r / rows
        c = center + np.array([0, 0, 0])
        d = L - c; d[:, 1] = 0
        q = L + up * height * f - d * inward * f + d * out_bulge * np.sin(np.pi * f)
        pos.append(q); ww.append(W[loop])
    pos = np.concatenate(pos); ww = np.concatenate(ww)
    tri = []
    for r in range(rows):
        for i in range(n):
            a = r * n + i; b_ = r * n + (i + 1) % n
            tri += [[a, b_, a + n], [b_, b_ + n, a + n]]
    per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([L, L[:1]]), axis=0), axis=1))][:n]
    uv = np.c_[np.tile(per, rows + 1), np.repeat(np.linspace(0, height, rows + 1), n)]
    return dict(pos=pos, idx=np.array(tri).reshape(-1), W=ww, uv=uv)

def merge(*gs):
    P = []; I = []; W = []; U = []; o = 0
    for g in gs:
        P.append(g['pos']); I.append(g['idx'] + o); W.append(g['W']); U.append(g['uv']); o += len(g['pos'])
    return dict(pos=np.concatenate(P), idx=np.concatenate(I), W=np.concatenate(W), uv=np.concatenate(U))
