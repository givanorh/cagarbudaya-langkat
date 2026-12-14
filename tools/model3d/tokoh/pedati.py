"""Pedati beratap (gerobak kerbau) dengan roda berjari-jari; node RodaKiri/RodaKanan dapat diputar."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import fabrics as F, props as PR
from glb import GLB
from body import tri_normals
from qmath import qaxis, qmul, qrot, qarc
from export import img_bytes

def wheel(R=0.7, spokes=12):
    parts = []
    rim = PR.lathe([(R, -0.05), (R + 0.0, 0.05), (R - 0.07, 0.05), (R - 0.07, -0.05), (R, -0.05)], 40)
    rim['pos'] = rim['pos'][:, [1, 0, 2]]   # sumbu roda = X
    parts.append(rim)
    hub = PR.cyl(0.11, 0.11, 0.26, 16); hub['pos'] = qrot_all(hub['pos'], qaxis([0, 0, 1], np.pi / 2)) + [0.13, 0, 0]
    parts.append(hub)
    for k in range(spokes):
        a = 2 * np.pi * k / spokes
        sp = PR.cyl(0.025, 0.02, R - 0.12, 6)
        sp['pos'] = qrot_all(sp['pos'], qaxis([1, 0, 0], a)) 
        parts.append(sp)
    return PR.merge(*parts)

def qrot_all(P, q): return np.array([qrot(q, p) for p in P])

def build(path):
    g = GLB(); wood = F.plain('#6a4a2c', 256, 0.28, dirt=0.15); dark = F.plain('#3e2a18', 256, 0.25)
    atap = F.woven('#9a8456', 256, 20)
    ti = {}
    def tex(im):
        k = id(im)
        if k not in ti:
            d, m = img_bytes(im, 'JPEG'); ti[k] = g.image(d, m)
        return ti[k]
    mW = g.material('Kayu pedati', tex=tex(wood), rough=0.85); mD = g.material('Kayu gelap', tex=tex(dark), rough=0.8)
    mA = g.material('Atap kajang', tex=tex(atap), rough=0.95, double=True)
    def prim(geo, mat):
        idx = geo['idx']; return dict(pos=geo['pos'], nrm=tri_normals(geo['pos'], idx), uv=geo['uv'] * 2, idx=idx, material=mat)
    # badan: lantai, dinding rendah, tiang atap
    body = []
    body.append(PR.xform(PR.box(1.3, 0.07, 2.3), t=(0, 0.95, -0.55)))
    for sx in (-1, 1): body.append(PR.xform(PR.box(0.05, 0.28, 2.3), t=(sx * 0.63, 1.12, -0.55)))
    body.append(PR.xform(PR.box(1.3, 0.28, 0.05), t=(0, 1.12, -1.68)))
    for sx in (-1, 1):
        for z in (0.5, -1.6):
            body.append(PR.xform(PR.cyl(0.03, 0.03, 0.55, 6), t=(sx * 0.6, 0.98, z)))
    frame = []
    for sx in (-1, 1):   # balok bawah memanjang menjadi bom penarik
        d = np.array([-sx * 0.27, 0.4, 2.35]); L = np.linalg.norm(d)
        frame.append(PR.xform(PR.box(0.09, 0.09, 2.5), t=(sx * 0.45, 0.88, -0.55)))
        frame.append(PR.xform(PR.cyl(0.04, 0.035, L, 8), R=qarc([0, 1, 0], d), t=(sx * 0.45, 0.88, 0.7)))
    frame.append(PR.xform(PR.box(0.9, 0.08, 0.08), t=(0, 1.3, 3.05)))       # kuk di atas leher kerbau
    for sx in (-1, 1): frame.append(PR.xform(PR.cyl(0.02, 0.02, 0.36, 6), t=(sx * 0.2, 0.96, 3.05)))   # pasak kuk
    axle = PR.xform(PR.cyl(0.05, 0.05, 1.7, 10), R=qaxis([0, 0, 1], np.pi / 2), t=(0.85, 0.7, -0.55))
    frame.append(axle)
    # atap melengkung (kajang)
    prof = []
    for k in range(13):
        a = np.pi * k / 12
        prof.append((0.68 * np.cos(a), 1.5 + 0.42 * np.sin(a)))
    P = []; U = []; tri = []
    zs = np.linspace(0.55, -1.75, 10)
    for i, z in enumerate(zs):
        for k, (x, y) in enumerate(prof): P.append([x, y, z]); U.append([k / 12 * 2, i / 9 * 3])
    n = len(prof)
    for i in range(len(zs) - 1):
        for k in range(n - 1):
            a = i * n + k; tri += [[a, a + 1, a + n], [a + 1, a + n + 1, a + n]]
    roof = dict(pos=np.array(P), idx=np.array(tri).reshape(-1), uv=np.array(U, float))
    mesh_body = g.skinned_mesh('Pedati', [prim(PR.merge(*body), mW), prim(PR.merge(*frame), mD), prim(roof, mA)])
    wmesh = g.skinned_mesh('Roda', [prim(wheel(), mD)])
    nb = g.node('Badan', mesh=mesh_body)
    wl = g.node('RodaKiri', t=(0.78, 0.7, -0.55), mesh=wmesh)
    wr = g.node('RodaKanan', t=(-0.92, 0.7, -0.55), mesh=wmesh)
    root = g.node('Pedati', children=[nb, wl, wr])
    g.write(path, [root], {'tokoh': 'pedati'})

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'build/pedati.glb')
