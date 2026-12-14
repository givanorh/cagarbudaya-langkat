"""Pemuat MakeHuman (CC0): base mesh, target, rangka, bobot. Satuan keluaran meter, Y ke atas, wajah ke +Z."""
import numpy as np, json, os, gzip, functools
MH = os.environ.get('MH_DATA', '/tmp/mh/makehuman/data')          # data MakeHuman dari GitHub (base.obj, targets, rigs, eyes)
CACHE = os.environ.get('MH_CACHE', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')); os.makedirs(CACHE, exist_ok=True)

@functools.lru_cache(None)
def base():
    v, vt, faces, fuv, groups = [], [], [], [], []
    g = None
    for line in open(f'{MH}/3dobjs/base.obj'):
        if line.startswith('v '): v.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '): vt.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('g '): g = line.split()[1]
        elif line.startswith('f '):
            a = [p.split('/') for p in line.split()[1:]]
            faces.append([int(p[0]) - 1 for p in a]); fuv.append([int(p[1]) - 1 for p in a]); groups.append(g)
    return dict(v=np.array(v), vt=np.array(vt), f=faces, fuv=fuv, g=groups)

def target(rel):
    key = rel.replace('/', '__')
    cp = f'{CACHE}/{key}.npz'
    if os.path.exists(cp):
        d = np.load(cp); return d['i'], d['d']
    p = f'{MH}/targets/{rel}'
    if not os.path.exists(p) and os.path.exists(p + '.gz'): p += '.gz'
    op = gzip.open if p.endswith('.gz') else open
    I, D = [], []
    with op(p, 'rt') as fh:
        for line in fh:
            if not line.strip() or line[0] == '#': continue
            t = line.split(); I.append(int(t[0])); D.append([float(x) for x in t[1:4]])
    I = np.array(I, dtype=np.int32); D = np.array(D, dtype=np.float64).reshape(-1, 3)
    np.savez(cp, i=I, d=D); return I, D

def _tri(x):  # nilai 0..1 -> bobot (min, avg, max)
    mn = max(0.0, 1 - 2 * x); mx = max(0.0, 2 * x - 1); return {'min': mn, 'average': 1 - mn - mx, 'max': mx}

def _age(a):
    if a < 0.5:
        baby = max(0.0, 1 - a * 5.333); young = max(0.0, (a - 0.1875) * 3.2); child = max(0.0, min(1.0, 5.333 * a) - young)
        return {'baby': baby, 'child': child, 'young': young, 'old': 0.0}
    old = max(0.0, a * 2 - 1); return {'baby': 0.0, 'child': 0.0, 'young': 1 - old, 'old': old}

def macro(gender=1.0, age=0.5, muscle=0.5, weight=0.5, race=None, height=0.5, prop=0.5):
    """gender 0 wanita .. 1 pria; age 0..1 (0.5 = 25 th, 1 = 90 th); race dict african/asian/caucasian."""
    race = race or {'asian': 0.6, 'african': 0.2, 'caucasian': 0.2}
    V = base()['v'].copy(); dv = np.zeros_like(V)
    G = {'female': 1 - gender, 'male': gender}; A = _age(age); M = _tri(muscle); W = _tri(weight)
    def add(rel, w):
        if w < 1e-4: return
        i, d = target(rel)
        if len(i): dv[i] += d.reshape(-1, 3) * w
    for g, gw in G.items():
        for a, aw in A.items():
            for m, mw in M.items():
                for w_, ww in W.items():
                    add(f'macrodetails/universal-{g}-{a}-{m}muscle-{w_}weight.target', gw * aw * mw * ww)
            for r, rw in race.items():
                add(f'macrodetails/{r}-{g}-{a}.target', rw * gw * aw)
    H = {'minheight': max(0.0, 1 - 2 * height), 'maxheight': max(0.0, 2 * height - 1)}
    P = {'uncommonproportions': max(0.0, 1 - 2 * prop), 'idealproportions': max(0.0, 2 * prop - 1)}
    for g, gw in G.items():
        for a, aw in A.items():
            for m, mw in M.items():
                for w_, ww in W.items():
                    base_w = gw * aw * mw * ww
                    for h, hw in H.items(): add(f'macrodetails/height/{g}-{a}-{m}muscle-{w_}weight-{h}.target', base_w * hw)
                    for pp, pw in P.items(): add(f'macrodetails/proportions/{g}-{a}-{m}muscle-{w_}weight-{pp}.target', base_w * pw)
    return V + dv

def apply(V, mods):
    V = V.copy()
    for rel, w in mods:
        i, d = target(rel)
        if len(i): V[i] += d.reshape(-1, 3) * w
    return V

@functools.lru_cache(None)
def skel():
    return json.load(open(f'{MH}/rigs/default.mhskel'))

@functools.lru_cache(None)
def mhweights():
    return json.load(open(f'{MH}/rigs/default_weights.mhw'))['weights']

def joint(V, name):
    return V[skel()['joints'][name]].mean(0)

# ---- rangka 21 tulang (nama sama dengan rangka Sultan)
BONES = ['Hips', 'Spine', 'Chest', 'Neck', 'Head',
         'RightShoulder', 'RightUpperArm', 'RightLowerArm', 'RightHand',
         'RightUpperLeg', 'RightLowerLeg', 'RightFoot', 'RightToes',
         'LeftShoulder', 'LeftUpperArm', 'LeftLowerArm', 'LeftHand',
         'LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot', 'LeftToes']
PARENT = {'Hips': None, 'Spine': 'Hips', 'Chest': 'Spine', 'Neck': 'Chest', 'Head': 'Neck'}
for s in ('Right', 'Left'):
    PARENT.update({s + 'Shoulder': 'Chest', s + 'UpperArm': s + 'Shoulder', s + 'LowerArm': s + 'UpperArm', s + 'Hand': s + 'LowerArm',
                   s + 'UpperLeg': 'Hips', s + 'LowerLeg': s + 'UpperLeg', s + 'Foot': s + 'LowerLeg', s + 'Toes': s + 'Foot'})

def bone_map(mhname):
    n = mhname
    side = None
    if n.endswith('.L'): side = 'Left'
    if n.endswith('.R'): side = 'Right'
    b = n.split('.')[0]
    if b in ('root', 'spine05') or b == 'pelvis': return 'Hips'
    if b in ('spine04', 'spine03'): return 'Spine'
    if b in ('spine02', 'spine01', 'breast'): return 'Chest'
    if b.startswith('neck'): return 'Neck'
    if b in ('clavicle', 'shoulder01'): return side + 'Shoulder'
    if b.startswith('upperarm'): return side + 'UpperArm'
    if b.startswith('lowerarm'): return side + 'LowerArm'
    if b in ('wrist',) or b.startswith('finger') or b.startswith('metacarpal'): return side + 'Hand'
    if b.startswith('upperleg'): return side + 'UpperLeg'
    if b.startswith('lowerleg'): return side + 'LowerLeg'
    if b == 'foot': return side + 'Foot'
    if b.startswith('toe'): return side + 'Toes'
    return 'Head'   # kepala, rahang, mata, lidah, otot wajah

def rig(V):
    """Kembalikan posisi kepala tulang (dunia, satuan MH) untuk 21 tulang. MH: kanan karakter = -X? diperiksa di bawah."""
    sk = skel()['bones']
    hj = lambda b: joint(V, sk[b]['head'])
    P = {}
    P['Hips'] = hj('spine05'); P['Spine'] = hj('spine03'); P['Chest'] = hj('spine01')
    P['Neck'] = hj('neck01'); P['Head'] = hj('head')
    for s, m in (('Left', '.L'), ('Right', '.R')):
        P[s + 'Shoulder'] = hj('clavicle' + m); P[s + 'UpperArm'] = hj('upperarm01' + m); P[s + 'LowerArm'] = hj('lowerarm01' + m)
        P[s + 'Hand'] = hj('wrist' + m); P[s + 'UpperLeg'] = hj('upperleg01' + m); P[s + 'LowerLeg'] = hj('lowerleg01' + m)
        P[s + 'Foot'] = hj('foot' + m); P[s + 'Toes'] = np.mean([hj(f'toe{k}-1' + m) for k in range(1, 6)], 0)
    return P

def weights21(nverts):
    """Matriks bobot (nverts x 21) dari bobot MH yang dijumlahkan per tulang tujuan."""
    W = np.zeros((nverts, len(BONES)))
    for mb, lst in mhweights().items():
        j = BONES.index(bone_map(mb))
        a = np.array(lst)
        idx = a[:, 0].astype(int); w = a[:, 1]
        m = idx < nverts
        np.add.at(W, (idx[m], j), w[m])
    return W
