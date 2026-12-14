"""Tubuh MakeHuman -> mesh berkulit 21 tulang (meter, Y atas, wajah +Z, telapak kaki di y=0)."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import mh
from scipy.spatial import cKDTree

S = 0.1  # dm -> m

class Body:
    def __init__(self, gender=1.0, age=0.5, muscle=0.5, weight=0.5, race=None, height=0.5, prop=0.5, mods=(), seed=0,
                 curlL=(0.3, 0.45, 0.35), curlR=(0.3, 0.45, 0.35), thumbL=(0.1, 0.25, 0.2), thumbR=(0.1, 0.25, 0.2)):
        B = mh.base()
        V = mh.macro(gender, age, muscle, weight, race, height, prop)
        if mods: V = mh.apply(V, mods)
        if curlL: V = curl_fingers(V, 'L', curlL, thumbL)
        if curlR: V = curl_fingers(V, 'R', curlR, thumbR)
        self.Vmh = V
        self.bodyf = [i for i, g in enumerate(B['g']) if g == 'body']
        bv = np.unique(np.concatenate([B['f'][i] for i in self.bodyf]))
        self.ground = V[bv, 1].min()
        self.V = (V - np.array([0, self.ground, 0])) * S       # semua verteks (termasuk helper), meter
        P = mh.rig(V)
        self.J = {k: (p - np.array([0, self.ground, 0])) * S for k, p in P.items()}
        W = mh.weights21(len(V))
        self.W = W
        # normal per verteks (tubuh saja, dilas)
        self.N = vnormals(self.V, [B['f'][i] for i in self.bodyf])
        self.bv = bv

    def top4(self, Wrows):
        idx = np.argsort(-Wrows, axis=1)[:, :4]
        w = np.take_along_axis(Wrows, idx, 1); w = np.maximum(w, 0)
        s = w.sum(1, keepdims=True); s[s == 0] = 1; w = w / s
        return idx.astype(np.uint8), w.astype(np.float32)

    def mesh(self, hidden=None, region=None):
        """Mesh tubuh dengan pemisahan UV. hidden: bool per verteks MH (wajah yang seluruh sudutnya tersembunyi dibuang)."""
        B = mh.base()
        key = {}; pos = []; uv = []; src = []; tris = []
        for fi in self.bodyf:
            f = B['f'][fi]; fu = B['fuv'][fi]
            if hidden is not None and all(hidden[v] for v in f): continue
            ids = []
            for v, t in zip(f, fu):
                k = (v, t)
                if k not in key:
                    key[k] = len(src); src.append(v); uv.append(B['vt'][t])
                ids.append(key[k])
            tris.append([ids[0], ids[1], ids[2]])
            if len(ids) == 4: tris.append([ids[0], ids[2], ids[3]])
        src = np.array(src); uv = np.array(uv)
        J, Wt = self.top4(self.W[src])
        return dict(pos=self.V[src], nrm=self.N[src], uv=np.c_[uv[:, 0], 1 - uv[:, 1]], idx=np.array(tris).reshape(-1),
                    joints=J, weights=Wt, src=src)

def vnormals(V, faces):
    N = np.zeros_like(V)
    for f in faces:
        p = V[f]
        if len(f) == 4: n = np.cross(p[2] - p[0], p[3] - p[1])
        else: n = np.cross(p[1] - p[0], p[2] - p[0])
        for v in f: N[v] += n
    l = np.linalg.norm(N, axis=1, keepdims=True); l[l == 0] = 1
    return N / l

def tri_normals(pos, idx):
    N = np.zeros_like(pos); t = idx.reshape(-1, 3)
    n = np.cross(pos[t[:, 1]] - pos[t[:, 0]], pos[t[:, 2]] - pos[t[:, 0]])
    for k in range(3): np.add.at(N, t[:, k], n)
    l = np.linalg.norm(N, axis=1, keepdims=True); l[l == 0] = 1
    return N / l

def load_obj(path):
    v, vt, f, fu = [], [], [], []
    for line in open(path, errors='ignore'):
        if line.startswith('v '): v.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '): vt.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('f '):
            a = [p.split('/') for p in line.split()[1:]]
            f.append([int(p[0]) - 1 for p in a]); fu.append([int(p[1]) - 1 if len(p) > 1 and p[1] else 0 for p in a])
    return np.array(v), np.array(vt) if vt else np.zeros((1, 2)), f, fu

def mhclo(body, path, drop_uv=None):
    """Pasang proxy MakeHuman (mata, alis, bulu mata, rambut) pada tubuh. Kembalikan primitif berkulit tanpa material.
    drop_uv(u, v) -> True untuk membuang wajah (mis. kornea mata yang transparan)."""
    d = os.path.dirname(path); refs = []; obj = None; sc = {}; mat = None
    lines = open(path, errors='ignore').read().split('\n'); mode = None
    for line in lines:
        t = line.split()
        if not t or t[0].startswith('#'): continue
        if t[0] == 'obj_file': obj = os.path.join(d, t[1])
        elif t[0] in ('x_scale', 'y_scale', 'z_scale'): sc[t[0][0]] = (int(t[1]), int(t[2]), float(t[3]))
        elif t[0] == 'material': mat = os.path.join(d, t[1])
        elif t[0] == 'verts': mode = 'v'; continue
        elif t[0] in ('weights', 'delete_verts'): mode = None
        elif mode == 'v' and t[0][0].isdigit():
            if len(t) == 1: refs.append(([int(t[0])] * 3, [1, 0, 0], [0, 0, 0]))
            else: refs.append(([int(x) for x in t[:3]], [float(x) for x in t[3:6]], [float(x) for x in t[6:9]]))
    Vmh = body.Vmh
    s = {}
    for ax, i in (('x', 0), ('y', 1), ('z', 2)):
        if ax in sc: a, b, den = sc[ax]; s[ax] = abs(Vmh[a, i] - Vmh[b, i]) / den
        else: s[ax] = 1.0
    scale = np.array([s['x'], s['y'], s['z']])
    R = np.array([r[0] for r in refs]); Wr = np.array([r[1] for r in refs]); O = np.array([r[2] for r in refs])
    P = (Vmh[R] * Wr[:, :, None]).sum(1) + O * scale
    P = (P - np.array([0, body.ground, 0])) * S
    pv, pvt, pf, pfu = load_obj(obj)
    # bobot dari verteks rujukan
    Wp = (body.W[R] * Wr[:, :, None]).sum(1)
    key = {}; src = []; uv = []; tris = []
    for f, fu in zip(pf, pfu):
        if drop_uv is not None and len(pvt) > 1:
            cu = np.mean([pvt[t] for t in fu], 0)
            if drop_uv(cu[0], cu[1]): continue
        ids = []
        for v, t in zip(f, fu):
            k = (v, t)
            if k not in key: key[k] = len(src); src.append(v); uv.append(pvt[t] if len(pvt) > t else [0, 0])
            ids.append(key[k])
        tris.append(ids[:3])
        if len(ids) == 4: tris.append([ids[0], ids[2], ids[3]])
    src = np.array(src); uv = np.array(uv); idx = np.array(tris).reshape(-1)
    pos = P[src]
    J, Wt = body.top4(Wp[src])
    return dict(pos=pos, nrm=tri_normals(pos, idx), uv=np.c_[uv[:, 0], 1 - uv[:, 1]], idx=idx, joints=J, weights=Wt, mat=mat)

def curl_fingers(Vmh, side='L', amt=(0.3, 0.4, 0.3), thumb=(0.15, 0.25, 0.2), spread=0.0):
    """Tekuk jari tangan pada mesh diam (ruang MH) dengan bobot tulang jari MakeHuman."""
    from qmath import qaxis, qrot, qmul
    sk = mh.skel()['bones']; Wm = mh.mhweights()
    J = lambda n: Vmh[mh.skel()['joints'][n]].mean(0)
    V = Vmh.copy()
    hw = lambda b: J(sk[b]['head']); tw = lambda b: J(sk[b]['tail'])
    for f in range(1, 6):
        names = [f'finger{f}-{k}.{side}' for k in (1, 2, 3)]
        if names[0] not in sk: continue
        d1 = tw(names[0]) - hw(names[0]); d3 = tw(names[2]) - hw(names[2])
        d1n = d1 / np.linalg.norm(d1)
        n = d3 / np.linalg.norm(d3) - d1n; n -= np.dot(n, d1n) * d1n
        if f != 1:
            # normal telapak rata-rata dari jari tengah agar seragam
            m1 = tw(f'finger3-1.{side}') - hw(f'finger3-1.{side}'); m3 = tw(f'finger3-3.{side}') - hw(f'finger3-3.{side}')
            m1 /= np.linalg.norm(m1); n = m3 / np.linalg.norm(m3) - m1; n -= np.dot(n, d1n) * d1n
        n /= np.linalg.norm(n)
        a = amt if f != 1 else thumb
        # transformasi berantai
        Ms = []; prevR = np.array([0, 0, 0, 1.0]); prevT = np.zeros(3)
        for k, b in enumerate(names):
            h = hw(b); d = tw(b) - h; d /= np.linalg.norm(d)
            ax = np.cross(d, n); ax /= np.linalg.norm(ax)
            q = qaxis(ax, a[k])
            # titik engsel setelah transformasi induk
            hp = qrot(prevR, h) + prevT
            R = qmul(q, prevR); T = hp - qrot(R, h)
            Ms.append((R, T)); prevR, prevT = R, T
        for (R, T), b in zip(Ms, names):
            if b not in Wm: continue
            arr = np.array(Wm[b]); idx = arr[:, 0].astype(int); w = arr[:, 1]
            p = V[idx] if False else Vmh[idx]
            moved = np.array([qrot(R, x) for x in p]) + T
            V[idx] += (moved - p) * w[:, None]
    return V
