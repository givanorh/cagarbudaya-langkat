"""Benda bawaan tokoh: kitab, payung kuning, karung, bakul, cangkul, pikulan, tombak."""
import numpy as np, mh, body, fabrics as F
from qmath import qrot, qinv, qmul, qaxis
from PIL import Image
bi = mh.BONES.index

def cyl(r0, r1, h, seg=16, cap=True):
    th = np.linspace(0, 2 * np.pi, seg + 1)
    P = []; U = []
    for y, r in ((0, r0), (h, r1)):
        for k, t in enumerate(th): P.append([r * np.cos(t), y, r * np.sin(t)]); U.append([k / seg, y])
    P = np.array(P); n = seg + 1; tri = []
    for i in range(seg): tri += [[i, i + n, i + 1], [i + 1, i + n, i + n + 1]]
    if cap:
        c0 = len(P); P = np.vstack([P, [[0, 0, 0], [0, h, 0]]]); U += [[0.5, 0], [0.5, 1]]
        for i in range(seg): tri += [[c0, i + 1, i], [c0 + 1, n + i, n + i + 1]]
    return dict(pos=P, idx=np.array(tri).reshape(-1), uv=np.array(U, float))

def box(sx, sy, sz):
    v = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * [sx, sy, sz]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    P = []; U = []; tri = []
    for f in faces:
        b0 = len(P); P += [v[i] for i in f]; U += [[0, 0], [1, 0], [1, 1], [0, 1]]; tri += [[b0, b0 + 1, b0 + 2], [b0, b0 + 2, b0 + 3]]
    return dict(pos=np.array(P), idx=np.array(tri).reshape(-1), uv=np.array(U, float))

def lathe(prof, seg=24):
    """prof: [(r, y)]"""
    th = np.linspace(0, 2 * np.pi, seg + 1); P = []; U = []
    for j, (r, y) in enumerate(prof):
        for k, t in enumerate(th): P.append([r * np.cos(t), y, r * np.sin(t)]); U.append([k / seg * 2 * np.pi * max(r, 0.05), y])
    n = seg + 1; tri = []
    for j in range(len(prof) - 1):
        for i in range(seg):
            a = j * n + i; tri += [[a, a + n, a + 1], [a + 1, a + n, a + n + 1]]
    return dict(pos=np.array(P), idx=np.array(tri).reshape(-1), uv=np.array(U, float))

def xform(g, R=None, t=(0, 0, 0), s=1.0):
    P = g['pos'] * s
    if R is not None: P = np.array([qrot(R, p) for p in P])
    return dict(g, pos=P + np.asarray(t))

def merge(*gs):
    P, I, U = [], [], []; o = 0
    for g in gs: P.append(g['pos']); I.append(g['idx'] + o); U.append(g['uv']); o += len(g['pos'])
    return dict(pos=np.concatenate(P), idx=np.concatenate(I), uv=np.concatenate(U))

def to_rest(rig, pose, bone, g):
    """geometri dalam ruang dunia pose rujukan -> ruang diam tulang (untuk kulit kaku)"""
    R, W = rig.fk(pose)
    Ri = qinv(R[bone])
    P = np.array([qrot(Ri, p - W[bone]) for p in g['pos']]) + rig.J[bone]
    return dict(g, pos=P)

def skinned(g, bone, mat, mesh):
    n = len(g['pos'])
    j = np.tile([[bi(bone), 0, 0, 0]], (n, 1)).astype(np.uint8); w = np.tile([[1, 0, 0, 0]], (n, 1)).astype(np.float32)
    return dict(pos=g['pos'], nrm=body.tri_normals(g['pos'], g['idx']), uv=g['uv'], idx=g['idx'], joints=j, weights=w, mat=mat, mesh=mesh)

# ------------------------------------------------------------------ bentuk benda (koordinat lokal)
def kitab():
    cover = box(0.16, 0.025, 0.22)
    pages = xform(box(0.15, 0.02, 0.21), t=(0.004, 0.0, 0))
    return cover, pages

def payung():
    """payung kuning kerajaan: tiang, kanopi bertingkat, rumbai"""
    pole = cyl(0.016, 0.014, 2.35, 10)
    canopy = lathe([(0.0, 2.55), (0.18, 2.52), (0.55, 2.38), (0.85, 2.22), (0.95, 2.16)], 32)
    fringe = lathe([(0.95, 2.16), (0.96, 1.98)], 48)
    top = lathe([(0.0, 2.68), (0.05, 2.62), (0.06, 2.55), (0.0, 2.54)], 12)
    return pole, merge(canopy, top), fringe

def karung():
    g = lathe([(0.0, -0.22), (0.16, -0.2), (0.2, -0.1), (0.21, 0.05), (0.19, 0.18), (0.08, 0.24), (0.0, 0.25)], 20)
    g['pos'][:, 2] *= 0.65
    return g

def bakul():
    return lathe([(0.0, 0.0), (0.14, 0.0), (0.2, 0.06), (0.24, 0.16), (0.25, 0.2), (0.235, 0.2), (0.22, 0.16), (0.0, 0.17)], 28)

def isi_bakul():
    g = lathe([(0.22, 0.15), (0.16, 0.24), (0.0, 0.27)], 20)
    return g

def cangkul():
    handle = cyl(0.016, 0.016, 1.15, 10)
    blade = box(0.2, 0.012, 0.24)
    return handle, blade

def pikulan():
    pole = cyl(0.022, 0.022, 1.7, 10)
    b1 = lathe([(0.0, 0.0), (0.12, 0.0), (0.2, 0.08), (0.22, 0.2), (0.0, 0.2)], 20)
    return pole, b1

def tombak():
    shaft = cyl(0.014, 0.012, 2.1, 10)
    head = lathe([(0.012, 2.1), (0.03, 2.16), (0.02, 2.3), (0.0, 2.38)], 10)
    tassel = lathe([(0.012, 2.06), (0.05, 2.02), (0.0, 1.98)], 12)
    return shaft, head, tassel

def wood(c='#6b4a2e'): return F.plain(c, 128, 0.25)
