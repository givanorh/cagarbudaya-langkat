"""Pustaka pakaian dan aksesori tokoh kawasan Langkat 1893-1927."""
import numpy as np, mh, body
import garments as G, hats as H, fabrics as F
from PIL import Image
bi = mh.BONES.index
import os
SY = os.environ.get('MH_SYS', '/tmp/mhsys')

def headW(n, bone='Head'):
    return np.tile([[bi(bone), 0, 0, 0]], (n, 1)).astype(np.uint8), np.tile([[1, 0, 0, 0]], (n, 1)).astype(np.float32)

def rigid(geo, bone, mat):
    j, w = headW(len(geo['pos']), bone)
    return dict(pos=geo['pos'], nrm=geo.get('nrm', body.tri_normals(geo['pos'], geo['idx'])), uv=geo.get('uv', np.zeros((len(geo['pos']), 2))), idx=geo['idx'], joints=j, weights=w, mat=mat)

class Outfit:
    def __init__(self, b):
        self.b = b; self.parts = []; self.hidden = np.zeros(len(b.V), bool); self.tubes = {}
        J = b.J
        self.waist = J['Spine'][1] - 0.02; self.hipY = J['Hips'][1]; self.knee = J['LeftLowerLeg'][1]; self.ankle = J['LeftFoot'][1]

    def add(self, geo, mat, uvscale=3.0):
        uv = geo.get('uv')
        p = G.finalize(self.b, geo, uv * uvscale if uv is not None else None)
        self.parts.append(dict(p, mat=mat)); return p

    # ---------------------------------------------------------------- baju
    def baju(self, tex, sleeve='long', rok=None, collar='bulat', loose=0.015, color=(1, 1, 1, 1), name='Baju', over=None, smooth=12):
        b = self.b; waist = self.waist; hipY = self.hipY
        J = b.J
        def pick(V, W):
            up = W[:, [bi('Spine'), bi('Chest'), bi('Hips'), bi('LeftShoulder'), bi('RightShoulder'), bi('LeftUpperArm'), bi('RightUpperArm'), bi('LeftLowerArm'), bi('RightLowerArm')]].sum(1)
            no = W[:, [bi('Neck'), bi('Head'), bi('LeftHand'), bi('RightHand')]].sum(1)
            legs = W[:, [bi('LeftUpperLeg'), bi('RightUpperLeg')]].sum(1)
            ok = (up > 0.5) & (no < 0.35) & (V[:, 1] > waist - 0.03) & (legs < 0.3)
            if sleeve in ('short', 'rolled', 'none'):
                lo = W[:, [bi('LeftLowerArm'), bi('RightLowerArm')]].sum(1)
                if sleeve == 'short': ok &= lo < 0.25
                elif sleeve == 'rolled':   # sampai pertengahan lengan bawah
                    for s, sx in (('Left', 1), ('Right', -1)):
                        e = J[s + 'LowerArm']; h = J[s + 'Hand']; d = h - e; L = np.linalg.norm(d)
                        t = ((V - e) @ d) / (L * L)
                        side = (V[:, 0] * sx) > 0.1
                        ok &= ~(side & (t > 0.45))
                else:
                    ok &= W[:, [bi('LeftUpperArm'), bi('RightUpperArm'), bi('LeftLowerArm'), bi('RightLowerArm')]].sum(1) < 0.4
            return ok
        def off(P):
            y = P[:, 1]; flare = np.clip((waist + 0.08 - y) / 0.1, 0, 1)
            return loose + 0.02 * flare
        sh = G.shell(b, pick, off, smooth=smooth, push_min=0.011)
        self.hidden |= G.covered(b, sh)
        sh['uv'] = G.cyl_uv(sh['pos'], np.zeros(3), np.array([0, 1.0, 0]))
        gs = [sh]
        if collar:
            L = G.loops(sh['tri']); L.sort(key=lambda l: -sh['pos'][l, 1].mean())
            if collar == 'tegak':   # kerah tegak (cekak musang / tui-khim)
                gs.append(G.band(sh['pos'], sh['W'], L[0], np.array([0, 1.0, 0]), 0.2, J['Neck'] + [0, 0, 0.012], 0.032, rows=2))
            else:
                gs.append(G.band(sh['pos'], sh['W'], L[0], np.array([0, 1.0, 0]), 0.12, J['Neck'] + [0, 0, 0.01], 0.018, rows=2))
        if rok:
            outside = self.tubes.get(over) if over else None
            r = G.tube(b, waist + 0.02, rok, rings=10 if rok > self.knee else 18, pad=0.03, taper=1.0, folds=0.004, outside=outside, outside_pad=0.012, flare=0.02)
            gs.append(r); self.tubes['rok'] = r
        g = G.merge(*gs)
        self.add(g, dict(name=name, tex=tex, rough=0.9, double=True, color=color))
        return g

    # ---------------------------------------------------------------- kain berbentuk tabung
    def sarung(self, tex, bottom=None, top=None, name='Sarung', pad=0.02, folds=0.006, key='sarung', over=None, hide=True, front_bulge=0.012):
        b = self.b
        top = top if top is not None else self.waist + 0.01
        bottom = bottom if bottom is not None else self.ankle + 0.06
        outside = self.tubes.get(over) if over else None
        t = G.tube(b, top, bottom, pad=pad, taper=0.82, folds=folds, flare=0.0, outside=outside, outside_pad=0.012, front_bulge=front_bulge)
        self.tubes[key] = t
        if hide:
            V = b.V; bv = b.bv
            arm = b.W[bv][:, [bi('LeftHand'), bi('RightHand'), bi('LeftLowerArm'), bi('RightLowerArm')]].sum(1) > 0.1
            m = (V[bv, 1] < top - 0.02) & (V[bv, 1] > bottom + 0.1) & ~arm
            self.hidden[bv[m]] = True
        # simpul/ikatan di depan pinggang (gulungan kain)
        self.add(t, dict(name=name, tex=tex, rough=0.85, double=True), uvscale=3.2)
        return t

    def celana(self, tex, length='ankle', loose=0.014, name='Celana', flare=0.0):
        b = self.b; J = b.J; waist = self.waist
        cut = {'ankle': self.ankle + 0.05, 'calf': (self.knee + self.ankle) / 2, 'knee': self.knee - 0.02, 'short': (self.knee + self.hipY) / 2}[length]
        def pick(V, W):
            low = W[:, [bi('Hips'), bi('LeftUpperLeg'), bi('RightUpperLeg'), bi('LeftLowerLeg'), bi('RightLowerLeg'), bi('Spine')]].sum(1)
            arm = W[:, [bi('LeftHand'), bi('RightHand'), bi('LeftLowerArm'), bi('RightLowerArm'), bi('LeftUpperArm'), bi('RightUpperArm')]].sum(1)
            return (low > 0.5) & (V[:, 1] < waist + 0.02) & (V[:, 1] > cut) & (arm < 0.05) & (W[:, bi('LeftFoot')] + W[:, bi('RightFoot')] < 0.2)
        def off(P):
            y = P[:, 1]
            return loose + flare * np.clip((self.knee - y) / (self.knee - self.ankle), 0, 1)
        sh = G.shell(b, pick, off, smooth=5)
        self.hidden |= G.covered(b, sh)
        # uv: silinder per kaki
        P = sh['pos']; uv = np.zeros((len(P), 2))
        for sx in (1, -1):
            m = P[:, 0] * sx > 0
            c = np.array([sx * 0.1, 0, 0])
            uv[m] = G.cyl_uv(P[m], c, np.array([0, 1.0, 0]))
        sh['uv'] = uv
        self.add(sh, dict(name=name, tex=tex, rough=0.9, double=True))
        return sh

    def kerudung(self, tex, name='Selendang'):
        """kain selendang di atas kepala, menjuntai menutup bahu, dada atas, dan punggung"""
        b = self.b; J = b.J
        B = mh.base(); g = np.array(B['g'])
        ev = np.unique(np.concatenate([B['f'][i] for i in np.where(g == 'helper-l-eye')[0]]))
        eye_y = b.V[ev, 1].mean(); zc = J['Head'][2]; top = H.head_top(b)
        chin = eye_y - 0.11
        def pick(V, W):
            y, z, x = V[:, 1], V[:, 2], V[:, 0]
            hd = W[:, [bi('Head'), bi('Neck')]].sum(1) > 0.5
            face = (z > zc + 0.0) & (y < top - 0.035) & (np.abs(x) < 0.08) & (y > chin - 0.03)
            arms = W[:, [bi('LeftUpperArm'), bi('RightUpperArm'), bi('LeftLowerArm'), bi('RightLowerArm'), bi('LeftHand'), bi('RightHand')]].sum(1) > 0.35
            sh = (W[:, [bi('Chest'), bi('LeftShoulder'), bi('RightShoulder'), bi('Spine')]].sum(1) > 0.4) & (y > J['Chest'][1] - 0.06) & ~arms & ((z < J['Chest'][2] - 0.02) | (y > J['Neck'][1] - 0.06))
            return (hd & ~face & (y > chin - 0.06)) | sh
        hairmax = 0.0
        def off(P):
            y = P[:, 1]
            head = np.clip((y - (J['Neck'][1] + 0.02)) / 0.06, 0, 1)
            return 0.03 + 0.02 * head
        sh = G.shell(b, pick, off, smooth=12, push_min=0.022)
        sh['uv'] = G.cyl_uv(sh['pos'], np.array([0, 0, zc]), np.array([0, 1.0, 0]))
        self.hidden |= G.covered(b, sh, keep_ring=1)
        self.add(sh, dict(name=name, tex=tex, rough=0.9, double=True), uvscale=4)
        return sh

    # ---------------------------------------------------------------- kepala
    def hair(self, style='short02', color=(0.3, 0.27, 0.25, 1), shrink=None):
        b = self.b
        hp = body.mhclo(b, f'{SY}/hair/{style}/{style}.mhclo')
        if shrink is not None:     # rambut dipangkas pendek: dekatkan ke kulit kepala
            from scipy.spatial import cKDTree
            hb = bi('Head'); hv = b.bv[b.W[b.bv, hb] > 0.6]
            tr = cKDTree(b.V[hv]); d, i = tr.query(hp['pos'])
            base = b.V[hv][i]; nn = b.N[hv][i]
            hp['pos'] = base + nn * (0.002 + d[:, None] * shrink)
            hp['nrm'] = body.tri_normals(hp['pos'], hp['idx'])
        tex = Image.open(f'{SY}/hair/{style}/{style}_diffuse.png').convert('RGBA')
        self.parts.append(dict(hp, mat=dict(name='Rambut', tex=tex, alpha='MASK', cutoff=0.45, rough=0.7, double=True, color=color)))
        self.hairpos = hp['pos']
        return hp

    def face(self, brow='eyebrow010', lash='eyelashes02', eye='brown'):
        b = self.b
        eyes = body.mhclo(b, f'{mh.MH}/eyes/high-poly/high-poly.mhclo', drop_uv=lambda u, v: u > 0.82 and v < 0.18)
        et = Image.open(f'{SY}/eyes/materials/{eye}_eye.png').convert('RGB')
        self.parts.append(dict(eyes, mat=dict(name='Mata', tex=et, rough=0.15)))
        br = body.mhclo(b, f'{SY}/eyebrows/{brow}/{brow}.mhclo')
        self.parts.append(dict(br, mat=dict(name='Alis', tex=Image.open(f'{SY}/eyebrows/{brow}/{brow}.png').convert('RGBA'), alpha='MASK', cutoff=0.35, rough=0.8, double=True, color=(0.6, 0.55, 0.5, 1))))
        la = body.mhclo(b, f'{SY}/eyelashes/{lash}/{lash}.mhclo')
        self.parts.append(dict(la, mat=dict(name='Bulu mata', tex=Image.open(f'{SY}/eyelashes/{lash}/{lash}.png').convert('RGBA'), alpha='MASK', cutoff=0.35, rough=0.8, double=True)))

    def songkok(self, tex=None):
        g = H.songkok(self.b, hair=getattr(self, 'hairpos', None))
        self.parts.append(rigid(g, 'Head', dict(name='Songkok', tex=tex or F.velvet(), rough=0.7)))

    def destar(self, tex):
        g = H.destar(self.b)
        self.parts.append(rigid(g, 'Head', dict(name='Destar', tex=tex, rough=0.85, double=True)))

    def caping(self, tex=None):
        g = H.caping(self.b)
        self.parts.append(rigid(g, 'Head', dict(name='Caping', tex=tex or F.woven(), rough=0.9, double=True)))

    def skin(self, tex):
        hid = self.hidden.copy()
        m = self.b.mesh(hidden=hid)
        self.parts.insert(0, dict(m, mat=dict(name='Kulit', tex=tex, rough=0.62)))
