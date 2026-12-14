"""Spesifikasi dan pembangun tokoh kawasan. Setiap tokoh -> satu berkas GLB berkerangka 21 tulang."""
import sys, os, numpy as np, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(__file__))
import body, anim, export, clips as C, fabrics as F, skin, props as PR, mh
from outfit import Outfit
from qmath import qaxis, qmul, qrot
from PIL import Image

FACE = [('nose/nose-scale-horiz', 0.5), ('nose/nose-flaring', 0.6), ('nose/nose-trans', 0.0), ('mouth/mouth-scale-horiz', 0.4), ('mouth/mouth-lowerlip-volume', 0.5),
        ('chin/chin-width', 0.5), ('chin/chin-prominent', 0.4), ('chin/chin-height', 0.4), ('nose/nose-point-width', 0.5), ('nose/nose-scale-vert', 0.4),
        ('mouth/mouth-cupidsbow', 0.4)]

def face_mods(seed):
    r = np.random.default_rng(seed); out = []
    for base, a in FACE:
        if a == 0: continue
        v = r.uniform(-a, a)
        out.append((base + ('-incr.target' if v > 0 else '-decr.target'), abs(v)))
    return out

def keep_ok(mods):
    ok = []
    for rel, w in mods:
        p = f'{mh.MH}/targets/{rel}'
        if os.path.exists(p): ok.append((rel, w))
    return ok

# warna/pola kain yang dipakai bersama
def tex_kotak(seed):
    combos = [[('#7a1f2b', 3), ('#1a1a22', 2), ('#7a1f2b', 3), ('#d9c27a', 0.6), ('#1a1a22', 4)],
              [('#2f5a3a', 3), ('#e8e2c8', 0.8), ('#2f5a3a', 3), ('#14231a', 2)],
              [('#2a3a6a', 3), ('#d8d2c0', 0.7), ('#2a3a6a', 2), ('#8a2a2a', 0.6), ('#141a2e', 2)],
              [('#5a3a6a', 3), ('#1a1422', 2), ('#5a3a6a', 2), ('#c8b060', 0.5)],
              [('#6a4a2a', 3), ('#2a1a10', 2), ('#a88a5a', 1), ('#2a1a10', 1)]]
    return F.plaid(combos[seed % len(combos)], 512, seed)

def build(spec, out_dir, preview=False):
    r = np.random.default_rng(spec.get('seed', 0))
    bp = dict(spec['body']); bp['mods'] = keep_ok(face_mods(spec.get('seed', 0)))
    b = body.Body(**bp)
    o = Outfit(b)
    tone = spec.get('tone', 'sawo')
    o.face(brow=spec.get('brow', 'eyebrow010'), eye=spec.get('eye', 'brown'))
    fn = spec['outfit']
    fn(o, r)
    stex = skin.toned(spec.get('skin', 'young_asian_male'), *skin.TONES[tone], size=1024)
    o.skin(stex)
    rig = anim.Rig(b.J)
    cl = {k: f(rig) for k, f in spec['clips'].items()}
    cl['Rest'] = C.rest(rig)
    parts = o.parts
    for pf in spec.get('props', []):
        parts += pf(rig, cl, o)
    path = os.path.join(out_dir, spec['id'] + '.glb')
    sp = {'WalkSack': 1.0, 'WalkBasket': 0.95, 'WalkHoe': 1.05, 'WalkLead': 0.85, 'WalkPikul': 1.1, 'WalkUmbrella': 0.72, 'WalkSpear': 0.72}
    sp.update(spec.get('speeds', {}))
    export.export(path, b.J, parts, cl, name=spec['id'], extras={'tokoh': spec['id'], 'peran': spec.get('peran', ''), 'kecepatan': {k: v for k, v in sp.items() if k in cl},
        'sumber': 'Tubuh, kulit, mata, alis, bulu mata, dan rambut dari MakeHuman (CC0). Pakaian, benda, dan animasi dibuat prosedural.'})
    ntri = sum(len(p['idx']) for p in parts) // 3
    return path, ntri, b
