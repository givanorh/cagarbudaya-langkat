"""Penutup kepala dan rambut sederhana (mesh prosedural, berbobot pada tulang Head)."""
import numpy as np, mh
from scipy.spatial import ConvexHull
from body import tri_normals

def head_ring(b, y, band=0.012, pad=0.004, seg=64, extra=None):
    V = b.V; hb = mh.BONES.index('Head')
    hv = b.bv[(b.W[b.bv, hb] > 0.6)]
    P = V[hv]
    if extra is not None: P = np.vstack([P, extra])
    m = np.abs(P[:, 1] - y) < band
    Q = P[m][:, [0, 2]]; c = Q.mean(0)
    h = ConvexHull(Q); H = Q[h.vertices] - c
    ths = np.linspace(-np.pi, np.pi, seg, endpoint=False)
    r = np.zeros(seg)
    for k, t in enumerate(ths):
        d = np.array([np.sin(t), np.cos(t)]); best = 0
        for i in range(len(H)):
            a, e = H[i], H[(i + 1) % len(H)] - H[i]
            M = np.array([[d[0], -e[0]], [d[1], -e[1]]])
            if abs(np.linalg.det(M)) < 1e-12: continue
            s, u = np.linalg.solve(M, a)
            if s > 0 and 0 <= u <= 1: best = max(best, s)
        r[k] = best + pad
    return c, ths, r

def head_top(b):
    hb = mh.BONES.index('Head'); hv = b.bv[(b.W[b.bv, hb] > 0.6)]
    return b.V[hv, 1].max()

def lathe_profile(c, ths, rbase, prof, y0):
    """prof: daftar (skala radius, tinggi relatif y0). Kembalikan pos, idx, uv"""
    seg = len(ths); rows = len(prof)
    pos = []
    for s, h in prof:
        for k in range(seg + 1):
            t = ths[k % seg]; r = rbase[k % seg] * s
            pos.append([c[0] + r * np.sin(t), y0 + h, c[1] + r * np.cos(t)])
    pos = np.array(pos); cols = seg + 1; tri = []
    for j in range(rows - 1):
        for i in range(seg):
            a = j * cols + i; tri += [[a, a + cols, a + 1], [a + 1, a + cols, a + cols + 1]]
    circ = 2 * np.pi * rbase.mean()
    uv = np.c_[np.tile(np.linspace(0, 1, cols), rows) * circ, np.repeat([p[1] for p in prof], cols)]
    return pos, np.array(tri).reshape(-1), uv

def cap(pos, center, y):
    """tutup datar/kubah pada baris terakhir"""
    return None

def songkok(b, height=0.1, hair=None):
    top = head_top(b)
    y0 = top - 0.082                       # tepi bawah songkok di dahi
    c, ths, r = head_ring(b, y0, pad=0.004, extra=hair)
    r = r * 1.0
    prof = [(1.0, 0), (1.01, height * 0.5), (0.98, height), (0.9, height + 0.004), (0.0, height + 0.008)]
    pos, idx, uv = lathe_profile(c, ths, r, prof, y0)
    # songkok sedikit miring ke belakang tidak diperlukan
    return dict(pos=pos, idx=idx, uv=uv * 4)

def caping(b, radius=0.27, height=0.2):
    top = head_top(b)
    c, ths, r = head_ring(b, top - 0.04, pad=0.008)
    ths2 = ths; seg = len(ths)
    rr = np.full(seg, radius)
    prof = [(1.0, 0.0), (0.97, 0.008), (0.55, height * 0.45), (0.2, height * 0.85), (0.0, height)]
    pos, idx, uv = lathe_profile(c, ths2, rr, prof, top - 0.06)
    # bagian bawah (sisi dalam) agar tidak tembus pandang dari bawah: material dua sisi
    return dict(pos=pos, idx=idx, uv=np.c_[pos[:, 0], pos[:, 2]] * 3)

def destar(b):
    """destar/tengkolok: lilitan kain dengan puncak lipatan di depan"""
    top = head_top(b)
    y0 = top - 0.085
    c, ths, r = head_ring(b, y0, pad=0.012)
    seg = len(ths)
    prof = []
    for j in range(9):
        h = j / 8 * 0.08
        s = 1.0 + 0.04 * np.sin(j * 1.3) - (0.25 * (j / 8) ** 3)
        prof.append((s, h))
    prof.append((0.0, 0.088))
    pos, idx, uv = lathe_profile(c, ths, r, prof, y0)
    # puncak lipatan (tanjak) di depan
    front = np.exp(-((np.arctan2(pos[:, 0] - c[0], pos[:, 2] - c[1])) / 0.45) ** 2)
    h = (pos[:, 1] - y0) / 0.088
    pos[:, 1] += front * np.clip(h, 0, 1) ** 2 * 0.05
    return dict(pos=pos, idx=idx, uv=uv * 5)

def hair_cap(b, thick=0.0035, nape=0.0):
    """rambut pendek: cangkang dari kulit kepala dengan garis rambut halus"""
    from garments import shell
    hb = mh.BONES.index('Head')
    top = head_top(b)
    B = mh.base(); g = np.array(B['g'])
    ev = np.unique(np.concatenate([B['f'][i] for i in np.where(g == 'helper-l-eye')[0]]))
    eye_y = b.V[ev, 1].mean(); zc = b.J['Head'][2]
    ang = np.radians([0, 40, 70, 95, 130, 180])
    hgt = np.array([top - 0.056, top - 0.064, top - 0.082, eye_y + 0.012, eye_y - 0.03 - nape, eye_y - 0.045 - nape])
    def pick(V, W):
        y = V[:, 1]; z = V[:, 2] - zc; x = V[:, 0]
        phi = np.abs(np.arctan2(x, z))
        hl = np.interp(phi, ang, hgt)
        head = W[:, hb] > 0.75
        ear = (np.abs(x) > 0.064) & (z > -0.03) & (z < 0.03) & (y < eye_y + 0.03) & (y > eye_y - 0.06)
        return head & (y > hl) & ~ear
    return shell(b, pick, thick, smooth=2, push_min=0.0025)
