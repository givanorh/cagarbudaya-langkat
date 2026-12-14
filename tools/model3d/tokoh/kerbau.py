"""Kerbau rawa (Bubalus bubalis) berkerangka dengan klip berjalan dan diam, untuk pedati dan petani."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from skimage import measure
from scipy.ndimage import gaussian_filter
from qmath import qaxis, qmul, qrot, qarc, qinv
import export, fabrics as F
from PIL import Image

def sd_ell(P, c, r): 
    q = (P - c) / r; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / r, axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def sd_cap(P, a, b, ra, rb):
    a = np.asarray(a, float); b = np.asarray(b, float); pa = P - a; ba = b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - (ra + (rb - ra) * h)
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)

LEGS = {  # nama: (pangkal, lutut, pergelangan, kuku)
    'FL': ((0.2, 0.98, 0.62), (0.21, 0.5, 0.66), (0.21, 0.14, 0.64), (0.21, 0.03, 0.69)),
    'FR': ((-0.2, 0.98, 0.62), (-0.21, 0.5, 0.66), (-0.21, 0.14, 0.64), (-0.21, 0.03, 0.69)),
    'HL': ((0.21, 1.0, -0.66), (0.22, 0.5, -0.86), (0.22, 0.15, -0.78), (0.22, 0.03, -0.74)),
    'HR': ((-0.21, 1.0, -0.66), (-0.22, 0.5, -0.86), (-0.22, 0.15, -0.78), (-0.22, 0.03, -0.74)),
}

def sdf(P):
    d = sd_ell(P, np.array([0, 0.98, -0.02]), np.array([0.40, 0.42, 0.92]))
    d = smin(d, sd_ell(P, np.array([0, 1.13, 0.5]), np.array([0.34, 0.26, 0.42])), 0.12)
    d = smin(d, sd_ell(P, np.array([0, 1.06, -0.62]), np.array([0.37, 0.3, 0.4])), 0.12)
    d = smin(d, sd_ell(P, np.array([0, 0.8, 0.05]), np.array([0.38, 0.28, 0.66])), 0.15)
    d = smin(d, sd_cap(P, (0, 1.06, 0.82), (0, 0.98, 1.2), 0.25, 0.2), 0.1)                     # leher
    d = smin(d, sd_ell(P, np.array([0, 0.9, 1.0]), np.array([0.16, 0.2, 0.25])), 0.08)            # gelambir
    d = smin(d, sd_cap(P, (0, 1.02, 1.16), (0, 0.76, 1.4), 0.19, 0.145), 0.08)                     # kepala
    d = smin(d, sd_ell(P, np.array([0, 0.7, 1.44]), np.array([0.155, 0.12, 0.11])), 0.05)         # moncong lebar
    d = smin(d, sd_ell(P, np.array([0, 1.07, 1.2]), np.array([0.19, 0.09, 0.12])), 0.06)          # dahi
    for sx in (1, -1):
        d = smin(d, sd_ell(P, np.array([sx * 0.24, 1.0, 1.14]), np.array([0.1, 0.035, 0.055])), 0.02)   # telinga
    for k, (a, b, c, h) in LEGS.items():
        d = smin(d, sd_cap(P, a, b, 0.13 if k[0] == 'H' else 0.12, 0.075), 0.1)
        d = smin(d, sd_cap(P, b, c, 0.07, 0.055), 0.03)
        d = smin(d, sd_cap(P, c, h, 0.058, 0.07), 0.02)
    d = smin(d, sd_cap(P, (0, 1.12, -1.0), (0, 0.5, -1.12), 0.035, 0.02), 0.04)                    # ekor
    d = smin(d, sd_ell(P, np.array([0, 0.45, -1.13]), np.array([0.05, 0.1, 0.05])), 0.03)
    return d

def mesh(step=0.018):
    lo = np.array([-0.55, -0.02, -1.3]); hi = np.array([0.55, 1.45, 1.75])
    n = np.ceil((hi - lo) / step).astype(int) + 1
    g = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * step for i in range(3)], indexing='ij'), -1)
    D = sdf(g.reshape(-1, 3)).reshape(n)
    v, f, nrm, _ = measure.marching_cubes(D, 0.0, spacing=(step,) * 3)
    v += lo
    return v, f

def decimate(v, f, target=14000):
    import bpy, bmesh
    me = bpy.data.meshes.new('k'); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
    ob = bpy.data.objects.new('k', me); bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = target / len(f)
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me2 = e.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me2); bmesh.ops.triangulate(bm, faces=bm.faces)
    V = np.array([x.co[:] for x in bm.verts]); Fc = np.array([[x.index for x in fc.verts] for fc in bm.faces])
    bm.free(); e.to_mesh_clear()
    return V, Fc

def horns():
    """tanduk melengkung ke belakang-samping (kerbau rawa)"""
    out = []
    for sx in (1, -1):
        t = np.linspace(0, 1, 18)
        base = np.array([sx * 0.12, 1.13, 1.17])
        pts = base + np.stack([sx * (0.36 * t - 0.06 * t ** 3), 0.06 * np.sin(np.pi * t) + 0.12 * t ** 2, -0.08 * t - 0.26 * t ** 2], -1)
        r = 0.06 * (1 - t) ** 0.9 + 0.007
        ring = 10; P = []; U = []
        for i in range(len(t)):
            d = pts[min(i + 1, len(t) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d)
            a = np.cross(d, [0, 1, 0]); a /= np.linalg.norm(a); bvec = np.cross(d, a)
            for k in range(ring):
                th = 2 * np.pi * k / ring
                P.append(pts[i] + r[i] * (np.cos(th) * a + np.sin(th) * bvec)); U.append([k / ring, t[i] * 4])
        P = np.array(P); tri = []
        for i in range(len(t) - 1):
            for k in range(ring):
                a0 = i * ring + k; a1 = i * ring + (k + 1) % ring
                tri += [[a0, a0 + ring, a1], [a1, a0 + ring, a1 + ring]]
        out.append((P, np.array(tri), np.array(U)))
    return out

BONES = ['Root', 'Spine', 'Chest', 'Neck', 'Head', 'Tail1', 'Tail2']
PARENT = {'Root': None, 'Spine': 'Root', 'Chest': 'Spine', 'Neck': 'Chest', 'Head': 'Neck', 'Tail1': 'Root', 'Tail2': 'Tail1'}
J = {'Root': np.array([0, 1.0, -0.6]), 'Spine': np.array([0, 1.03, -0.1]), 'Chest': np.array([0, 1.05, 0.45]),
     'Neck': np.array([0, 1.04, 0.85]), 'Head': np.array([0, 1.0, 1.2]), 'Tail1': np.array([0, 1.1, -1.0]), 'Tail2': np.array([0, 0.8, -1.06])}
for k, (a, b, c, h) in LEGS.items():
    par = 'Chest' if k[0] == 'F' else 'Root'
    for i, (nm, p) in enumerate(((k + '1', a), (k + '2', b), (k + '3', c))):
        BONES.append(nm); PARENT[nm] = par if i == 0 else k + str(i); J[nm] = np.array(p, float)
SEGS = {b: None for b in BONES}

def seg_of(b):
    """ujung segmen tulang"""
    kids = [k for k in BONES if PARENT[k] == b and not (b in ('Chest', 'Root') and k[:2] in LEGS)]
    if b[:2] in LEGS:
        i = int(b[2]); k = b[:2]
        return J[b], (np.array(LEGS[k][i], float))
    if b == 'Head': return J[b], np.array([0, 0.72, 1.46])
    if b == 'Tail2': return J[b], np.array([0, 0.45, -1.12])
    return J[b], J[kids[0]] if kids else J[b]

def weights(V):
    W = np.zeros((len(V), len(BONES)))
    for j, b in enumerate(BONES):
        a, c = seg_of(b)
        ba = c - a; L2 = max(ba @ ba, 1e-9)
        h = np.clip(((V - a) @ ba) / L2, 0, 1)
        d = np.linalg.norm(V - (a + h[:, None] * ba), axis=1)
        sig = 0.09 if b[:2] in LEGS else (0.05 if b.startswith('Tail') else 0.28)
        w = np.exp(-(d / sig) ** 2)
        # kaki hanya memengaruhi verteks di bawah badan dekat kaki itu
        if b[:2] in LEGS:
            x0 = LEGS[b[:2]][0][0]
            w *= (np.sign(V[:, 0]) == np.sign(x0)) | (np.abs(V[:, 0]) > 0.5)
            if b[2] == '1': w *= np.clip((1.0 - V[:, 1]) / 0.25, 0, 1)
        if b.startswith('Tail'): w *= (V[:, 2] < -0.95)
        W[:, j] = w
    W[W.sum(1) == 0, 0] = 1
    idx = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, idx, 1); w /= w.sum(1, keepdims=True)
    return idx.astype(np.uint8), w.astype(np.float32)

def colors(V, N):
    r = np.random.default_rng(4)
    base = np.array([0.3, 0.29, 0.3])
    belly = np.clip((0.8 - V[:, 1]) / 0.3, 0, 1) * (np.abs(V[:, 2]) < 0.9)
    legs = np.clip((0.55 - V[:, 1]) / 0.3, 0, 1)
    c = base + 0.07 * belly[:, None] + np.array([0.14, 0.13, 0.12]) * legs[:, None] ** 1.5
    # chevron putih di leher (ciri kerbau rawa)
    chev = np.exp(-((V[:, 1] - (0.92 - 0.4 * np.abs(V[:, 0]))) / 0.025) ** 2) * (V[:, 2] > 0.95) * (V[:, 2] < 1.15) * (N[:, 2] > 0.2)
    c = c * (1 - chev[:, None]) + np.array([0.55, 0.53, 0.5]) * chev[:, None]
    c *= (0.9 + 0.2 * r.random((len(V), 1)))
    return np.c_[np.clip(c, 0, 1) ** 2.2, np.ones(len(V))]      # COLOR_0 glTF bersifat linear

def skin_tex(n=256):
    """butir kulit kerbau (keriput halus)"""
    r = np.random.default_rng(2)
    a = gaussian_filter(r.normal(0, 1, (n, n)), 1.2, mode='wrap') + 0.5 * gaussian_filter(r.normal(0, 1, (n, n)), 4, mode='wrap')
    a = (a - a.min()) / np.ptp(a)
    v = (0.75 + 0.35 * a) * 255
    return Image.fromarray(np.stack([v, v, v], -1).astype(np.uint8))

def box_uv(V, N):
    ax = np.argmax(np.abs(N), 1)
    U = np.where(ax[:, None] == 0, V[:, [2, 1]], np.where(ax[:, None] == 1, V[:, [0, 2]], V[:, [0, 1]]))
    return U * 2.5

def walk_clip(T=1.25, stride=0.36):
    ts = np.linspace(0, T, 31); tr = {b: [] for b in BONES}; root = []
    off = {'HL': 0.0, 'FL': 0.25, 'HR': 0.5, 'FR': 0.75}
    for t in ts:
        ph = t / T
        q = {b: np.array([0, 0, 0, 1.0]) for b in BONES}
        root.append(np.array([0, 0.012 * np.cos(4 * np.pi * ph), 0]))
        q['Spine'] = qaxis([0, 1, 0], 0.04 * np.sin(2 * np.pi * ph))
        q['Chest'] = qaxis([0, 0, 1], 0.02 * np.sin(2 * np.pi * ph))
        q['Neck'] = qaxis([1, 0, 0], 0.05 * np.sin(4 * np.pi * ph))
        q['Head'] = qaxis([1, 0, 0], -0.05 * np.sin(4 * np.pi * ph + 0.6))
        q['Tail1'] = qaxis([0, 0, 1], 0.15 * np.sin(2 * np.pi * ph)); q['Tail2'] = qaxis([0, 0, 1], 0.25 * np.sin(2 * np.pi * ph - 0.8))
        for k, o in off.items():
            u = (ph + o) % 1.0
            duty = 0.72
            if u < duty: sw = 1 - 2 * u / duty; lift = 0
            else: k2 = (u - duty) / (1 - duty); sw = -1 + 2 * (0.5 - 0.5 * np.cos(np.pi * k2)); lift = np.sin(np.pi * k2)
            hip = -stride * sw                      # negatif = ke depan
            knee = (0.55 if k[0] == 'F' else -0.6) * lift
            q[k + '1'] = qaxis([1, 0, 0], hip); q[k + '2'] = qaxis([1, 0, 0], knee); q[k + '3'] = qaxis([1, 0, 0], -0.6 * lift * (1 if k[0] == 'F' else -1))
        for b in BONES: tr[b].append(q[b])
    tracks = {}
    for b in BONES:
        qs = np.array(tr[b])
        for i in range(1, len(qs)):
            if np.dot(qs[i], qs[i - 1]) < 0: qs[i] = -qs[i]
        tracks[b] = (ts, qs)
    return tracks, (ts, np.array(root))

def idle_clip(T=6.0):
    ts = np.linspace(0, T, 31); tr = {b: [] for b in BONES}; root = []
    for t in ts:
        ph = t / T
        q = {b: np.array([0, 0, 0, 1.0]) for b in BONES}
        root.append(np.array([0, 0.004 * np.sin(2 * np.pi * ph * 3), 0]))
        q['Neck'] = qaxis([1, 0, 0], 0.12 + 0.08 * np.sin(2 * np.pi * ph))
        q['Head'] = qmul(qaxis([0, 1, 0], 0.25 * np.sin(2 * np.pi * ph)), qaxis([1, 0, 0], 0.1))
        q['Tail1'] = qaxis([0, 0, 1], 0.35 * np.sin(2 * np.pi * ph * 3)); q['Tail2'] = qaxis([0, 0, 1], 0.5 * np.sin(2 * np.pi * ph * 3 - 1))
        for b in BONES: tr[b].append(q[b])
    tracks = {b: (ts, np.array(tr[b])) for b in BONES}
    return tracks, (ts, np.array(root))

def build(path):
    v, f = mesh()
    v, f = decimate(v, f, 16000)
    from body import tri_normals
    idx = f.reshape(-1)
    # marching cubes menghasilkan arah lilitan terbalik untuk sdf negatif-di-dalam? periksa normal rata-rata
    N = tri_normals(v, idx)
    if np.mean(np.einsum('ij,ij->i', N, v - v.mean(0))) < 0: f = f[:, ::-1]; idx = f.reshape(-1); N = -N
    jo, we = weights(v)
    col = colors(v, N)
    parts = [dict(pos=v, nrm=N, uv=box_uv(v, N), idx=idx, joints=jo, weights=we, col=col,
                  mat=dict(name='Kulit kerbau', tex=skin_tex(), rough=0.75), mesh='Kerbau')]
    hb = BONES.index('Head')
    for P, T_, U in horns():
        n = len(P)
        parts.append(dict(pos=P, nrm=tri_normals(P, T_.reshape(-1)), uv=U, idx=T_.reshape(-1),
                          joints=np.tile([[hb, 0, 0, 0]], (n, 1)).astype(np.uint8), weights=np.tile([[1, 0, 0, 0]], (n, 1)).astype(np.float32),
                          mat=dict(name='Tanduk', color=(0.12, 0.11, 0.1, 1), rough=0.45), mesh='Kerbau'))
    # mata
    for sx in (1, -1):
        from props import lathe
        e = lathe([(0, -0.025), (0.022, -0.012), (0.026, 0), (0.022, 0.012), (0, 0.025)], 10)
        P = e['pos'] + np.array([sx * 0.165, 0.98, 1.28]); n = len(P)
        parts.append(dict(pos=P, nrm=tri_normals(P, e['idx']), uv=e['uv'], idx=e['idx'], joints=np.tile([[hb, 0, 0, 0]], (n, 1)).astype(np.uint8),
                          weights=np.tile([[1, 0, 0, 0]], (n, 1)).astype(np.float32), mat=dict(name='Mata kerbau', color=(0.01, 0.008, 0.006, 1), rough=0.15), mesh='Kerbau'))
    clips = {'Walk': walk_clip(), 'Idle': idle_clip()}
    export.export(path, J, parts, clips, name='Kerbau', bones=BONES, parent=PARENT,
                  extras={'tokoh': 'kerbau', 'sumber': 'Model prosedural (SDF) untuk kawasan Langkat Era Sultan Abdul Aziz'})
    return len(idx) // 3

if __name__ == '__main__':
    print(build(sys.argv[1] if len(sys.argv) > 1 else 'build/kerbau.glb'))
